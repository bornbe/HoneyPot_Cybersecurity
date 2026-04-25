import socket
import threading
import yaml
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.logger import BonLogger
from core.parser import BonParser


def recv_all(conn, timeout=5):
    """Nhận toàn bộ dữ liệu từ socket — tránh mất data khi message lớn hơn 1 chunk"""
    conn.settimeout(timeout)
    chunks = []
    try:
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
    except socket.timeout:
        pass  # Hết dữ liệu, kết thúc vòng nhận
    return b"".join(chunks).decode('utf-8', errors='replace')


def handle_agent_connection(conn, addr, logger, parser):
    """Xử lý dữ liệu từ từng Agent gửi về"""
    try:
        raw_data = recv_all(conn)
        if not raw_data:
            print(f"[-] Empty data from {addr[0]}, skipping.")
            return

        if "|" in raw_data:
            vm_name, message = raw_data.split("|", 1)
            vm_name = vm_name.strip()
            message = message.strip()

            # Parse → log
            parsed_result = parser.parse_data(vm_name, message)
            logger.write_log(vm_name, parsed_result)

            print(f"[+] [{vm_name}] Event logged from {addr[0]}")
        else:
            print(f"[!] Malformed data from {addr[0]}: missing '|' separator")
    except Exception as e:
        print(f"[-] Error processing data from {addr}: {e}")
    finally:
        conn.close()


def main():
    # 1. Đọc cấu hình từ etc/config.yaml
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../etc/config.yaml'))
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # 2. Khởi tạo Logger và Parser
    log_cfg = config['logging']
    logger  = BonLogger(
        log_dir    = log_cfg['directory'],
        max_size_mb= log_cfg.get('max_size_mb', 50)
    )
    parser = BonParser()

    # 3. Thiết lập TCP Server
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    host = config['collector']['host']
    port = config['collector']['port']

    try:
        server.bind((host, port))
        server.listen(20)
        print(f"[*] BON-COLLECTOR listening on {host}:{port} ...")
    except Exception as e:
        print(f"[!] Could not start server: {e}")
        return

    while True:
        try:
            conn, addr = server.accept()
            thread = threading.Thread(
                target=handle_agent_connection,
                args=(conn, addr, logger, parser),
                daemon=True   # Thread tự tắt khi main process tắt
            )
            thread.start()
        except KeyboardInterrupt:
            print("\n[*] BON-COLLECTOR stopped.")
            break
        except Exception as e:
            print(f"[-] Accept error: {e}")


if __name__ == "__main__":
    main()