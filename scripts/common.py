"""Hàm dùng chung cho deploy.py, backup.py (và verify.py nếu muốn dùng lại).

Cách kết nối dùng lại devices.py của bộ lab: device_type cisco_ios, tài khoản netadmin,
mật khẩu lấy từ biến môi trường NET_PASS.
"""
from pathlib import Path

import yaml

import devices

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INVENTORY = SCRIPT_DIR / "inventory.yaml"
TEMPLATE_DIR = SCRIPT_DIR / "templates"


def load_inventory(path=None):
    """Đọc inventory.yaml và kiểm tra các khóa bắt buộc."""
    path = Path(path) if path else DEFAULT_INVENTORY
    with open(path, encoding="utf-8") as f:
        inv = yaml.safe_load(f)
    for key in ("group", "ospf", "routers"):
        if key not in inv:
            raise ValueError(f"inventory thiếu khóa '{key}'")
    for name, r in inv["routers"].items():
        for key in ("host", "hostname", "loopback", "lan", "links"):
            if key not in r:
                raise ValueError(f"router {name} thiếu khóa '{key}'")
    return inv


def connect(router):
    """Mở phiên SSH tới router qua mạng mgmt bằng Netmiko (thông số từ devices.py)."""
    from netmiko import ConnectHandler  # import muộn để --dry-run chạy không cần netmiko

    return ConnectHandler(**devices.connection(router))


def error_lines(output):
    """Các dòng lỗi của FRR: bắt đầu bằng ký tự %."""
    return [ln.strip() for ln in output.splitlines() if ln.strip().startswith("%")]
