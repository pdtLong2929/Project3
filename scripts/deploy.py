#!/usr/bin/env python3
"""Sinh cấu hình từ inventory + template Jinja2 rồi đẩy xuống ba router (qua netauto).

  python3 deploy.py --dry-run   chỉ in cấu hình, không kết nối router
  python3 deploy.py             đẩy cấu hình xuống router (KHÔNG lưu)

Cấu hình chỉ được lưu bằng: verify.py --save (khi kết quả PASS).
Nếu router trả về dòng bắt đầu bằng % thì in [FAIL] và thoát với mã 1.
"""
import argparse
import sys

from jinja2 import Environment, FileSystemLoader, StrictUndefined

import common

TEMPLATE_NAME = "router.frr.j2"


def render(inv, router):
    env = Environment(
        loader=FileSystemLoader(str(common.TEMPLATE_DIR)),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=False,
    )
    return env.get_template(TEMPLATE_NAME).render(r=router, ospf=inv["ospf"])


def to_config_lines(config_text):
    """Chuyển văn bản cấu hình thành danh sách lệnh (bỏ dòng trống và '!')."""
    lines = []
    for raw in config_text.splitlines():
        line = raw.strip()
        if line and not line.startswith("!"):
            lines.append(line)
    return lines


def main():
    parser = argparse.ArgumentParser(description="Đẩy cấu hình xuống ba router (không lưu).")
    parser.add_argument("--dry-run", action="store_true", help="chỉ in cấu hình, không đẩy")
    parser.add_argument("--inventory", default=None, help="đường dẫn inventory.yaml")
    args = parser.parse_args()

    inv = common.load_inventory(args.inventory)
    failed = False

    for name, router in inv["routers"].items():
        config = render(inv, router)

        if args.dry_run:
            print(f"===== {router['hostname']} ({name}, {router['host']}) =====")
            print(config)
            continue

        try:
            session = common.connect(router)
            try:
                # send_config_set tự vào configure terminal; không có lệnh write nên không lưu
                output = session.send_config_set(to_config_lines(config))
            finally:
                session.disconnect()
        except Exception as exc:  # lỗi kết nối, xác thực, timeout
            print(f"[FAIL] {router['hostname']}: không kết nối được ({exc})")
            failed = True
            continue

        errors = common.error_lines(output)
        if errors:
            for line in errors:
                print(f"[FAIL] {router['hostname']}: {line}")
            failed = True
        else:
            print(f"[OK] {router['hostname']}: đã áp dụng cấu hình (chưa lưu)")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
