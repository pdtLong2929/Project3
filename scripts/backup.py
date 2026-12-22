#!/usr/bin/env python3
"""Sao lưu show running-config của từng router vào scripts/backups/<hostname>-<thời gian>.cfg.

Chạy trước mỗi lần thay đổi cấu hình.
"""
import argparse
import sys
from datetime import datetime

import common

BACKUP_DIR = common.SCRIPT_DIR / "backups"


def main():
    parser = argparse.ArgumentParser(description="Sao lưu running-config của ba router.")
    parser.add_argument("--inventory", default=None, help="đường dẫn inventory.yaml")
    args = parser.parse_args()

    inv = common.load_inventory(args.inventory)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    failed = False

    for name, router in inv["routers"].items():
        try:
            session = common.connect(router)
            try:
                output = session.send_command("show running-config")
            finally:
                session.disconnect()
        except Exception as exc:
            print(f"[FAIL] {router['hostname']}: không kết nối được ({exc})")
            failed = True
            continue

        errors = common.error_lines(output)
        if errors or not output.strip():
            print(f"[FAIL] {router['hostname']}: {errors[0] if errors else 'output rỗng'}")
            failed = True
            continue

        path = BACKUP_DIR / f"{router['hostname']}-{stamp}.cfg"
        path.write_text(output + "\n", encoding="utf-8")
        print(f"[OK] {router['hostname']}: {path.relative_to(common.SCRIPT_DIR.parent)}")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
