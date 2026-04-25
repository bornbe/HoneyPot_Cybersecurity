import os
import json
from datetime import datetime

class BonLogger:
    def __init__(self, log_dir="../logs/", max_size_mb=50):
        self.log_dir = log_dir
        self.max_size_bytes = max_size_mb * 1024 * 1024  # Chuyển MB → bytes
        # Tự động tạo thư mục logs nếu chưa tạo
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

    def _get_filepath(self, vm_name):
        """Trả về đường dẫn file log hiện tại của VM"""
        return os.path.join(self.log_dir, f"{vm_name}.json")

    def _rotate_if_needed(self, filepath):
        """Đổi tên file log cũ nếu vượt quá max_size_mb"""
        if os.path.exists(filepath) and os.path.getsize(filepath) >= self.max_size_bytes:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            rotated = filepath.replace(".json", f"_{timestamp}.json")
            os.rename(filepath, rotated)
            print(f"[~] Log rotated: {os.path.basename(rotated)}")

    def write_log(self, vm_name, data):
        """Ghi một event vào file log của VM tương ứng"""
        filepath = self._get_filepath(vm_name)
        self._rotate_if_needed(filepath)

        log_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_vm": vm_name,
            "event_details": data
        }

        # Append mỗi log entry trên 1 dòng (NDJSON format)
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")