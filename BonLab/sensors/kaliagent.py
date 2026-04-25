# ============================================================
#  kaliagent.py — Sensor chạy trên VM1_c&c botnet (Kali C&C)
#  Gửi bash history về Honeypot (VM2_Honeypot) qua TCP:9999
#
#  ⚠️  YÊU CẦU: Bật flush real-time trên Kali C&C trước khi chạy:
#      echo 'export PROMPT_COMMAND="history -a"' >> ~/.bashrc
#      source ~/.bashrc
# ============================================================

import time
import socket
import os

COLLECTOR_IP = "192.168.1.29"       # IP máy Honeypot (VM2_Honeypot)
PORT         = 9999
VM_NAME      = "VM1_c&c botnet"     # Tên VM thực tế trong VirtualBox
HISTORY_FILE = os.path.expanduser("~/.bash_history")
RETRY_DELAY  = 5    # giây chờ giữa các lần retry
MAX_RETRIES  = 3    # số lần thử lại tối đa


def send_to_collector(cmd: str, retries: int = MAX_RETRIES) -> bool:
    """Gửi một lệnh lên Collector, retry tối đa `retries` lần nếu lỗi.
    FIX: Dùng try/finally để đảm bảo socket luôn được đóng dù có exception.
    """
    payload = f"{VM_NAME}|{cmd}".encode("utf-8")

    for attempt in range(1, retries + 1):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        try:
            s.connect((COLLECTOR_IP, PORT))
            s.sendall(payload)
            return True
        except Exception as e:
            print(f"[!] Attempt {attempt}/{retries} failed for cmd '{cmd[:50]}': {e}")
            if attempt < retries:
                time.sleep(RETRY_DELAY)
        finally:
            # FIX: Luôn đóng socket dù thành công hay exception
            s.close()

    return False


def monitor():
    """
    Theo dõi ~/.bash_history và gửi lệnh mới lên Collector.

    FIX: bash chỉ ghi history khi session kết thúc.
    Cần bật real-time flush trên Kali C&C:
        export PROMPT_COMMAND="history -a"
    """
    print(f"[*] {VM_NAME} Agent is running. Monitoring {HISTORY_FILE} ...")

    # FIX: Dùng 'with' thay vì open().close() tránh resource leak
    if not os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "a"):
            pass    # Tạo file rỗng nếu chưa tồn tại

    last_size = os.path.getsize(HISTORY_FILE)

    while True:
        try:
            curr_size = os.path.getsize(HISTORY_FILE)

            if curr_size < last_size:
                # File bị xóa/reset (ví dụ: history -c) → reset pointer về đầu
                print("[~] History file reset detected, repositioning to start.")
                last_size = 0

            if curr_size > last_size:
                with open(HISTORY_FILE, "r", encoding="utf-8", errors="replace") as f:
                    f.seek(last_size)
                    new_commands = f.readlines()

                for cmd in new_commands:
                    cmd = cmd.strip()
                    if not cmd:
                        continue
                    ok = send_to_collector(cmd)
                    if ok:
                        print(f"[+] Sent: {cmd[:80]}")
                    else:
                        print(f"[~] Failed to send (max retries): {cmd[:80]}")

                last_size = curr_size

        except Exception as e:
            print(f"[!] Monitor error: {e}")

        time.sleep(1)


if __name__ == "__main__":
    monitor()