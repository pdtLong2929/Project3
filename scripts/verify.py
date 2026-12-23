#!/usr/bin/env python3
"""Kiểm tra trạng thái hoạt động của ba router sau khi deploy cấu hình OSPF.

Kiểm tra trên từng router:
  1. Hostname khớp với inventory.yaml.
  2. Các neighbor OSPF ở trạng thái Full khớp đúng Router ID của các router có chung link.
  3. Có route OSPF (O>*) tới loopback (/32) và mạng LAN của hai router còn lại.

OSPF cần khoảng 40 giây để hội tụ nên script thử lại nhiều lần, cuối cùng in
RESULT: PASS hoặc RESULT: FAIL và trả mã thoát 0 hoặc 1.
Với --save, script chỉ lưu cấu hình (write memory) trên ba router khi RESULT: PASS.
"""
import argparse
import re
import sys
import time

import common

HOSTNAME_RE = re.compile(r"^hostname\s+(\S+)\s*$", re.MULTILINE)
NEIGHBOR_RE = re.compile(r"^(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(\S+)")
OSPF_ROUTE_RE = re.compile(r"^O>\*\s+(\d+\.\d+\.\d+\.\d+/\d+)\b")


def parse_hostname(running_cfg):
    """Lấy giá trị hostname từ output 'show running-config'."""
    match = HOSTNAME_RE.search(running_cfg)
    return match.group(1) if match else None


def parse_full_neighbors(neighbor_output):
    """Trả về tập Router ID của các OSPF neighbor đang ở trạng thái Full."""
    full_ids = set()
    for raw in neighbor_output.splitlines():
        line = raw.strip()
        match = NEIGHBOR_RE.match(line)
        if not match:
            continue
        router_id, state = match.group(1), match.group(2)
        if state.split("/")[0].lower() == "full":
            full_ids.add(router_id)
    return full_ids


def parse_ospf_routes(route_output):
    """Trả về tập các prefix đang được cài từ OSPF (O>*) trong 'show ip route ospf'."""
    prefixes = set()
    for raw in route_output.splitlines():
        line = raw.strip()
        match = OSPF_ROUTE_RE.match(line)
        if match:
            prefixes.add(match.group(1))
    return prefixes


def expected_neighbor_ids(inv, router):
    """Tập Router ID (loopback) của các router có chung link theo inventory."""
    routers = inv["routers"]
    ids = set()
    for link in router["links"]:
        neighbor_key = link["neighbor"]
        if neighbor_key not in routers:
            raise ValueError(f"neighbor '{neighbor_key}' không tồn tại trong inventory")
        ids.add(routers[neighbor_key]["loopback"])
    return ids


def verify_once(inv):
    """Chạy một lượt kiểm tra trên toàn bộ router. Trả về (all_ok, lines)."""
    routers = inv["routers"]
    all_ok = True
    lines = []

    for name, router in routers.items():
        expected_host = router["hostname"]
        expected_nbrs = expected_neighbor_ids(inv, router)

        try:
            session = common.connect(router)
            try:
                running_cfg = session.send_command("show running-config")
                nbr_out = session.send_command("show ip ospf neighbor")
                route_out = session.send_command("show ip route ospf")
            finally:
                session.disconnect()
        except Exception as exc:
            all_ok = False
            lines.append(f"[FAIL] {expected_host}: không kết nối được ({exc})")
            continue

        # 1. Kiểm tra hostname
        actual_host = parse_hostname(running_cfg)
        if actual_host == expected_host:
            lines.append(f"[PASS] {expected_host} hostname: {actual_host}")
        else:
            all_ok = False
            lines.append(
                f"[FAIL] {expected_host} hostname: mong đợi {expected_host}, thực tế {actual_host}"
            )

        # 2. Kiểm tra OSPF neighbor ở trạng thái Full (so đúng tập Router ID)
        actual_nbrs = parse_full_neighbors(nbr_out)
        if actual_nbrs == expected_nbrs:
            lines.append(
                f"[PASS] {expected_host} OSPF neighbors Full: {', '.join(sorted(actual_nbrs))}"
            )
        else:
            all_ok = False
            missing = sorted(expected_nbrs - actual_nbrs)
            extra = sorted(actual_nbrs - expected_nbrs)
            detail = []
            if missing:
                detail.append(f"thiếu {', '.join(missing)}")
            if extra:
                detail.append(f"dư {', '.join(extra)}")
            lines.append(
                f"[FAIL] {expected_host} OSPF neighbors Full: "
                f"mong đợi {sorted(expected_nbrs)}, thực tế {sorted(actual_nbrs)} "
                f"({'; '.join(detail)})"
            )

        # 3. Kiểm tra route OSPF tới loopback và LAN của hai router còn lại
        actual_routes = parse_ospf_routes(route_out)
        for other_name, other in routers.items():
            if other_name == name:
                continue

            lo_prefix = f"{other['loopback']}/32"
            if lo_prefix in actual_routes:
                lines.append(
                    f"[PASS] {expected_host} OSPF route tới loopback {other['hostname']} ({lo_prefix})"
                )
            else:
                all_ok = False
                lines.append(
                    f"[FAIL] {expected_host} OSPF route tới loopback {other['hostname']} ({lo_prefix}): không thấy"
                )

            lan_prefix = other["lan"]["network"]
            if lan_prefix in actual_routes:
                lines.append(
                    f"[PASS] {expected_host} OSPF route tới LAN {other['hostname']} ({lan_prefix})"
                )
            else:
                all_ok = False
                lines.append(
                    f"[FAIL] {expected_host} OSPF route tới LAN {other['hostname']} ({lan_prefix}): không thấy"
                )

    return all_ok, lines


def save_configs(inv):
    """Lưu cấu hình đang chạy (write memory) trên tất cả router. Trả về True nếu thành công."""
    ok = True
    for name, router in inv["routers"].items():
        hostname = router["hostname"]
        try:
            session = common.connect(router)
            try:
                output = session.send_command("write memory")
            finally:
                session.disconnect()
        except Exception as exc:
            print(f"[FAIL] {hostname} save: không kết nối được ({exc})")
            ok = False
            continue

        errors = common.error_lines(output)
        if errors:
            for err in errors:
                print(f"[FAIL] {hostname} save: {err}")
            ok = False
        else:
            print(f"[PASS] {hostname} save: đã lưu cấu hình (write memory)")
    return ok


def main():
    parser = argparse.ArgumentParser(
        description="Kiểm tra hostname, OSPF Full neighbor và route OSPF trên ba router."
    )
    parser.add_argument("--save", action="store_true", help="lưu cấu hình trên ba router khi PASS")
    parser.add_argument("--inventory", default=None, help="đường dẫn inventory.yaml")
    parser.add_argument("--attempts", type=int, default=10, help="số lần thử tối đa (mặc định: 10)")
    parser.add_argument("--interval", type=int, default=6, help="giây chờ giữa các lần thử (mặc định: 6)")
    args = parser.parse_args()

    inv = common.load_inventory(args.inventory)

    all_ok = False
    last_lines = []
    for attempt in range(1, args.attempts + 1):
        all_ok, last_lines = verify_once(inv)
        if all_ok:
            break
        if attempt < args.attempts:
            fail_count = sum(1 for ln in last_lines if ln.startswith("[FAIL]"))
            print(
                f"[WAIT] Lần thử {attempt}/{args.attempts}: còn {fail_count} mục chưa đạt, "
                f"thử lại sau {args.interval}s...",
                flush=True,
            )
            time.sleep(args.interval)

    for line in last_lines:
        print(line)

    if all_ok and args.save:
        if not save_configs(inv):
            print("RESULT: FAIL")
            sys.exit(1)
    elif not all_ok and args.save:
        print("[INFO] Không lưu cấu hình vì kiểm tra chưa đạt.")

    print("RESULT: PASS" if all_ok else "RESULT: FAIL")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
