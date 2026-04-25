import re

class BonParser:
    @staticmethod
    def parse_data(vm_name, raw_data):
        """Phân tích dữ liệu dựa trên nguồn gửi về"""
        name_lower = vm_name.lower()  # So sánh case-insensitive
        if "win" in name_lower:       # Bắt được: VM3_USER(win), VM_WinSV2016
            return BonParser._parse_windows_event(raw_data)
        elif "kali" in name_lower or "botnet" in name_lower or "c&c" in name_lower:
            return BonParser._parse_kali_cmd(raw_data)
        return {"type": "unknown", "raw": raw_data}

    @staticmethod
    def _parse_windows_event(data):
        # Trích xuất các trường quan trọng từ Message của Sysmon
        event_id = re.search(r"EventID: (\d+)", data)
        image = re.search(r"Image: (.*)", data)
        dest_ip = re.search(r"DestinationIp: (.*)", data)
        
        parsed = {
            "event_id": event_id.group(1) if event_id else "unknown",
            "process": image.group(1).strip() if image else "N/A",
            "connection": dest_ip.group(1).strip() if dest_ip else "none",
            "full_msg": data[:200] + "..." # Lưu một phần msg gốc
        }
        return parsed

    @staticmethod
    def _parse_kali_cmd(data):
        return {"type": "attacker_cmd", "command": data.strip()}