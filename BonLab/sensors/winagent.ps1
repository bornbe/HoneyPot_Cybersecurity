# winagent.ps1 — Sensor chạy trên VM3_USER(win)
# Gửi Sysmon event về Honeypot (VM2_Honeypot) qua TCP:9999

$HoneypotIP = "192.168.1.29"
$Port = 9999
$VMName = "VM3_USER(win)"

Write-Host "[*] Bon-Sensor is active. Watching Sysmon..." -ForegroundColor Green

$lastEventTime = Get-Date

# Danh sách EventID cần theo dõi
$WatchedEventIDs = @(1, 3, 11, 12, 13, 14) 

#Sử dụng New-Object thay vì [::new] để chạy được trên Windows 7
$failedEvents = New-Object System.Collections.Queue

# Hàm gửi payload lên Honeypot
function Send-ToCollector {
    param([string]$Payload)
    try {
        # Sử dụng New-Object cho TcpClient để tương thích ngược
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect($HoneypotIP, $Port)
        $stream = $client.GetStream()
        $writer = New-Object System.IO.StreamWriter($stream)
        $writer.AutoFlush = $true
        $writer.WriteLine($Payload)

        $writer.Close()
        $stream.Close()
        $client.Close()
        return $true
    }
    catch {
        Write-Host "[!] Send failed: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# Vòng lặp chính
while ($true) {
    try {
        # Retry các event gửi thất bại
        $retryCount = $failedEvents.Count
        for ($i = 0; $i -lt $retryCount; $i++) {
            $retryPayload = $failedEvents.Dequeue()
            if (-not (Send-ToCollector $retryPayload)) {
                $failedEvents.Enqueue($retryPayload)
            }
            else {
                Write-Host "[~] Retry succeeded for queued event." -ForegroundColor Yellow
            }
        }

        # Lấy log từ Sysmon
        $Events = Get-WinEvent -LogName "Microsoft-Windows-Sysmon/Operational" -ErrorAction SilentlyContinue |
                  Where-Object { $_.TimeCreated -gt $lastEventTime -and $WatchedEventIDs -contains $_.Id } |
                  Sort-Object TimeCreated

        if ($Events) {
            foreach ($SysmonEvent in $Events) {
                # Làm sạch dữ liệu để tránh lỗi gói tin JSON
                $cleanMsg = ($SysmonEvent.Message -replace "`r`n|`n|`r", " ").Trim()
                $payload  = "$VMName|EventID:$($SysmonEvent.Id) $cleanMsg"

                $ok = Send-ToCollector $payload

                if ($ok) {
                    Write-Host "[+] Sent EventID $($SysmonEvent.Id) at $($SysmonEvent.TimeCreated)" -ForegroundColor Cyan
                    $lastEventTime = $SysmonEvent.TimeCreated
                }
                else {
                    $failedEvents.Enqueue($payload)
                    Write-Host "[!] Queued EventID $($SysmonEvent.Id) for retry. Queue: $($failedEvents.Count)" -ForegroundColor DarkYellow
                }
            }
        }
    }
    catch {
        Write-Host "[!] Error reading Sysmon log: $($_.Exception.Message)" -ForegroundColor Red
    }
    Start-Sleep -Seconds 2
}