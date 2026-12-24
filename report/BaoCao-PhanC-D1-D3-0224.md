# Báo cáo Đồ án 3 (nhóm K = 0224): Phần C, thử nghiệm D1, D3 và so sánh Phần D

Người thực hiện: Thành viên 3 (MSSV 24120043). Nhóm K = 0224, X = 2, Y = 24.

Tài liệu này bổ sung các phần để ghép vào báo cáo PDF chung cùng Phần B và D2 của Thành viên 2 (`report/BaoCao-PhanB-D2-0224.md`):
- **Phần C**: Kiểm tra tự động (`verify.py`), sao lưu (`backup.py`), kiểm tra đầu-cuối và ca kiểm tra cố ý sai.
- **Thử nghiệm D1**: Đứt link L13 (`docker network disconnect`).
- **Thử nghiệm D3**: Control plane của R2 bị treo (`docker pause` / `docker unpause`).
- **Bảng tổng hợp kết quả Phần D** (D1, D2, D3) và **so sánh cơ chế phát hiện giữa D1 và D3**.

---

# Phần C: Kiểm tra và sao lưu

## C.1. Cách làm

**Script `scripts/verify.py`.** Đọc toàn bộ dữ liệu từ `scripts/inventory.yaml` (không ghi cứng địa chỉ IP), dùng lại `common.py` để kết nối SSH vào ba router qua mạng mgmt và kiểm tra trên từng router:

1. **Hostname**: trích dòng `hostname <tên>` từ `show running-config`, so khớp với `router.hostname` trong inventory (`R1-0224`, `R2-0224`, `R3-0224`).
2. **OSPF neighbors `Full`**: trích các Router ID ở trạng thái `Full` từ `show ip ospf neighbor` và so **đúng tập Router ID** của các router có chung link theo inventory (không chỉ đếm số lượng neighbor). Nếu thiếu hoặc dư Router ID đều báo `[FAIL]` kèm chi tiết.
3. **OSPF routes**: trích các prefix đang được cài từ OSPF (`O>*`) trong `show ip route ospf`, kiểm tra có đủ route tới **loopback (`/32`)** và **mạng LAN (`/26`)** của hai router còn lại.

Các đặc điểm khác của `verify.py`:
- Mỗi mục in một dòng `[PASS]` hoặc `[FAIL]`.
- OSPF cần đến khoảng 40 giây để hội tụ, nên script thử lại nhiều lần (`--attempts 10 --interval 6` mặc định).
- Cuối cùng in `RESULT: PASS` (mã thoát `0`) hoặc `RESULT: FAIL` (mã thoát `1`).
- Với cờ `--save`, script chạy `write memory` trên cả ba router **chỉ khi** toàn bộ các mục đều đạt `RESULT: PASS`. Nếu kiểm tra chưa đạt, script không lưu cấu hình.

**Script `scripts/backup.py`.** Chạy `show running-config` trên từng router và lưu vào `scripts/backups/<hostname>-<yyyymmdd>-<hhmmss>.cfg` trước mỗi lần thay đổi cấu hình.

## C.2. Bằng chứng

### C.2.1. `verify.py --save` (kết quả `RESULT: PASS`)

Lệnh: `docker compose exec netauto python3 /lab/verify.py --save` (chi tiết tại `evidence/C1-verify-save.txt`):

```
[WAIT] Lần thử 1/10: còn 15 mục chưa đạt, thử lại sau 6s...
[WAIT] Lần thử 2/10: còn 15 mục chưa đạt, thử lại sau 6s...
[WAIT] Lần thử 3/10: còn 15 mục chưa đạt, thử lại sau 6s...
[WAIT] Lần thử 4/10: còn 13 mục chưa đạt, thử lại sau 6s...
[PASS] R1-0224 hostname: R1-0224
[PASS] R1-0224 OSPF neighbors Full: 10.102.24.2, 10.102.24.3
[PASS] R1-0224 OSPF route tới loopback R2-0224 (10.102.24.2/32)
[PASS] R1-0224 OSPF route tới LAN R2-0224 (10.102.124.64/26)
[PASS] R1-0224 OSPF route tới loopback R3-0224 (10.102.24.3/32)
[PASS] R1-0224 OSPF route tới LAN R3-0224 (10.102.124.128/26)
[PASS] R2-0224 hostname: R2-0224
[PASS] R2-0224 OSPF neighbors Full: 10.102.24.1, 10.102.24.3
[PASS] R2-0224 OSPF route tới loopback R1-0224 (10.102.24.1/32)
[PASS] R2-0224 OSPF route tới LAN R1-0224 (10.102.124.0/26)
[PASS] R2-0224 OSPF route tới loopback R3-0224 (10.102.24.3/32)
[PASS] R2-0224 OSPF route tới LAN R3-0224 (10.102.124.128/26)
[PASS] R3-0224 hostname: R3-0224
[PASS] R3-0224 OSPF neighbors Full: 10.102.24.1, 10.102.24.2
[PASS] R3-0224 OSPF route tới loopback R1-0224 (10.102.24.1/32)
[PASS] R3-0224 OSPF route tới LAN R1-0224 (10.102.124.0/26)
[PASS] R3-0224 OSPF route tới loopback R2-0224 (10.102.24.2/32)
[PASS] R3-0224 OSPF route tới LAN R2-0224 (10.102.124.64/26)
[PASS] R1-0224 save: đã lưu cấu hình (write memory)
[PASS] R2-0224 save: đã lưu cấu hình (write memory)
[PASS] R3-0224 save: đã lưu cấu hình (write memory)
RESULT: PASS
$ echo $?
0
```

Cấu hình đã được lưu thành công vào `/etc/frr/frr.conf` trên cả ba router sau khi cả 18 mục kiểm tra đều `[PASS]`.

### C.2.2. Ca kiểm tra cố ý sai

Tạm sửa sai `lan.network` của `r3` trong `scripts/inventory.yaml` từ `10.102.124.128/26` thành `10.102.124.192/26`, sau đó chạy `verify.py --save` (chi tiết tại `evidence/C2-negative-test.txt`):

```
[WAIT] Lần thử 1/2: còn 2 mục chưa đạt, thử lại sau 2s...
[PASS] R1-0224 hostname: R1-0224
[PASS] R1-0224 OSPF neighbors Full: 10.102.24.2, 10.102.24.3
[PASS] R1-0224 OSPF route tới loopback R2-0224 (10.102.24.2/32)
[PASS] R1-0224 OSPF route tới LAN R2-0224 (10.102.124.64/26)
[PASS] R1-0224 OSPF route tới loopback R3-0224 (10.102.24.3/32)
[FAIL] R1-0224 OSPF route tới LAN R3-0224 (10.102.124.192/26): không thấy
[PASS] R2-0224 hostname: R2-0224
[PASS] R2-0224 OSPF neighbors Full: 10.102.24.1, 10.102.24.3
[PASS] R2-0224 OSPF route tới loopback R1-0224 (10.102.24.1/32)
[PASS] R2-0224 OSPF route tới LAN R1-0224 (10.102.124.0/26)
[PASS] R2-0224 OSPF route tới loopback R3-0224 (10.102.24.3/32)
[FAIL] R2-0224 OSPF route tới LAN R3-0224 (10.102.124.192/26): không thấy
[PASS] R3-0224 hostname: R3-0224
[PASS] R3-0224 OSPF neighbors Full: 10.102.24.1, 10.102.24.2
[PASS] R3-0224 OSPF route tới loopback R1-0224 (10.102.24.1/32)
[PASS] R3-0224 OSPF route tới LAN R1-0224 (10.102.124.0/26)
[PASS] R3-0224 OSPF route tới loopback R2-0224 (10.102.24.2/32)
[PASS] R3-0224 OSPF route tới LAN R2-0224 (10.102.124.64/26)
[INFO] Không lưu cấu hình vì kiểm tra chưa đạt.
RESULT: FAIL
$ echo $?
1
```

Script báo `[FAIL]` đúng 2 mục liên quan đến LAN của `R3-0224` trên `R1-0224` và `R2-0224`, **không** lưu cấu hình và trả mã thoát **1**. Sau đó sửa lại `inventory.yaml` về `10.102.124.128/26` và chạy lại `verify.py` cho `RESULT: PASS` (mã thoát `0`).

### C.2.3. Danh sách file sao lưu (`backup.py`)

Chi tiết tại `evidence/C4-backups.txt`:

```
$ docker compose exec netauto python3 /lab/backup.py
[OK] R1-0224: lab/backups/R1-0224-20261223-010723.cfg
[OK] R2-0224: lab/backups/R2-0224-20261223-010723.cfg
[OK] R3-0224: lab/backups/R3-0224-20261223-010723.cfg

$ ls -la scripts/backups/
R1-0224-20261221-151226.cfg
R1-0224-20261223-010723.cfg
R2-0224-20261221-151226.cfg
R2-0224-20261223-010723.cfg
R3-0224-20261221-151226.cfg
R3-0224-20261223-010723.cfg
```

Tên file đúng định dạng `<hostname>-<thời gian>.cfg` và không chứa mật khẩu.

### C.2.4. Kiểm tra đầu-cuối từ máy trạm `h1`

Chi tiết tại `evidence/C3-end-to-end.txt`:

```
$ docker compose exec h1 ping -c 3 10.102.124.74
PING 10.102.124.74 (10.102.124.74): 56 data bytes
64 bytes from 10.102.124.74: seq=0 ttl=62 time=0.155 ms
64 bytes from 10.102.124.74: seq=1 ttl=62 time=0.315 ms
64 bytes from 10.102.124.74: seq=2 ttl=62 time=0.315 ms

--- 10.102.124.74 ping statistics ---
3 packets transmitted, 3 packets received, 0% packet loss
round-trip min/avg/max = 0.155/0.261/0.315 ms

$ docker compose exec h1 wget -qO- http://10.102.124.138
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>Đồ án 3 - Nhóm 0224</title>
</head>
<body>
  <h1>Nhóm 0224</h1>
  <p>Đồ án 3: Tự động hóa mạng trên nền container (CSC11004)</p>
</body>
</html>

$ docker compose exec h1 traceroute -n 10.102.124.138
traceroute to 10.102.124.138 (10.102.124.138), 30 hops max, 46 byte packets
 1  10.102.124.1  0.004 ms  0.001 ms  0.000 ms
 2  10.2.24.10  0.001 ms  0.001 ms  0.001 ms
 3  10.102.124.138  0.000 ms  0.001 ms  0.001 ms
```

**Giải thích đường đi trong `traceroute` (h1 → srv3):**
1. **Hop 1 (`10.102.124.1`)**: gateway LAN1 trên `R1-0224` (default gateway của `h1`).
2. **Hop 2 (`10.2.24.10`)**: địa chỉ của `R3-0224` trên link trực tiếp `l13` (`10.2.24.8/29`). OSPF chọn đường trực tiếp `R1 → R3` vì chi phí nhỏ hơn đường vòng qua `R2` (`R1 → R2 → R3`).
3. **Hop 3 (`10.102.124.138`)**: đích `srv3` nằm trong LAN3 do `R3-0224` kết nối trực tiếp.

*(Trong `ping h1 → h2`, `ttl=62` nghĩa là gói tin giảm 2 TTL so với giá trị gốc 64, tức đi qua đúng 2 router `R1 → R2`.)*

---

# Phần D: Thử nghiệm sự cố và khôi phục (D1, D3)

*(Thử nghiệm D2 đã được Thành viên 2 thực hiện và trình bày trong `report/BaoCao-PhanB-D2-0224.md`.)*

## D1. Đứt link L13

### D1.1. Cách làm

Điều kiện đầu: mạng ở trạng thái `RESULT: PASS`. Chi tiết toàn bộ output tại `evidence/D1-link-cut.txt`.
1. Chạy `traceroute -n 10.102.124.138` từ `h1` và xem `show ip ospf neighbor` trên `R1`.
2. Ping liên tục `h1 → srv3` (`ping -c 20 10.102.124.138`, chu kỳ 1 giây).
3. Ghi mốc `date +%T` và chạy `docker network disconnect da3-0224_l13 da3-0224-r1-1`.
4. Theo dõi `show ip ospf neighbor` trên `R1` cho tới khi `10.102.24.3` biến mất.
5. Chạy lại `traceroute -n 10.102.124.138` từ `h1` và chạy `verify.py --attempts 1`.

### D1.2. Bằng chứng

**`traceroute` trước khi đứt link (`17:24:39`):**
```
 1  10.102.124.1  0.007 ms  0.003 ms  0.002 ms
 2  10.2.24.10  0.002 ms  0.001 ms  0.002 ms
 3  10.102.124.138  0.003 ms  0.002 ms  0.002 ms
```

**Gây sự cố và thời gian phát hiện trên R1:**
```
T_FAULT_DATE=17:24:43
$ docker network disconnect da3-0224_l13 da3-0224-r1-1
DISCONNECT_DONE_DATE=17:24:43 (+165ms)

[DETECTED at 17:24:43, +175ms] 10.102.24.3 vanished from R1 OSPF neighbor:
Neighbor ID     Pri State           Up Time         Dead Time Address         Interface
10.102.24.2       1 Full/DR         41.417s           33.582s 10.2.24.2       eth0:10.2.24.1
```

**Ping liên tục `h1 → srv3` (trích đoạn quanh lúc chuyển đường):**
```
64 bytes from 10.102.124.138: seq=0 ttl=62 time=0.074 ms
64 bytes from 10.102.124.138: seq=1 ttl=62 time=0.265 ms
64 bytes from 10.102.124.138: seq=2 ttl=62 time=0.251 ms
64 bytes from 10.102.124.138: seq=3 ttl=61 time=0.316 ms
...
64 bytes from 10.102.124.138: seq=19 ttl=61 time=0.264 ms

20 packets transmitted, 20 packets received, 0% packet loss
```
Chú ý `ttl` giảm từ **62** (`seq=0..2`, đi qua 2 router `R1 → R3`) xuống **61** (`seq=3..19`, đi qua 3 router `R1 → R2 → R3`) ngay sau khi đứt link mà **không mất gói nào**.

**`traceroute` sau khi đứt link (`17:24:59`):**
```
 1  10.102.124.1  0.007 ms  0.003 ms  0.003 ms
 2  10.2.24.2  0.005 ms  0.003 ms  0.002 ms
 3  10.2.24.18  0.002 ms  0.003 ms  0.001 ms
 4  10.102.124.138  0.000 ms  0.001 ms  0.000 ms
```
Đường đi đã đổi sang đường dự phòng: `h1 → R1 (10.102.124.1) → R2 (10.2.24.2) → R3 (10.2.24.18) → srv3 (10.102.124.138)`.

**`verify.py --attempts 1` sau khi đứt link:**
```
[PASS] R1-0224 hostname: R1-0224
[FAIL] R1-0224 OSPF neighbors Full: mong đợi ['10.102.24.2', '10.102.24.3'], thực tế ['10.102.24.2'] (thiếu 10.102.24.3)
... (tất cả 17 mục còn lại đều [PASS])
RESULT: FAIL
EXIT_CODE=1
```

**Vì sao dịch vụ vẫn chạy dù `verify.py` báo `FAIL`?**
- `verify.py` báo `[FAIL]` **duy nhất** ở mục neighbor `Full` của `R1-0224` (thiếu `10.102.24.3`) vì cấu trúc tam giác đã mất cạnh trực tiếp `l13`.
- Mọi mục kiểm tra **route OSPF** vẫn `[PASS]` vì khi interface `eth1` trên `R1` biến mất, OSPF lập tức rút link `l13`, chạy lại SPF và cài đặt route dự phòng tới `LAN3` (`10.102.124.128/26`) qua `R2` (`10.2.24.2`, `metric 30`). Do đó lưu lượng `h1 → srv3` vẫn thông suốt qua đường `R1 → R2 → R3`.

*(Ghi chú khôi phục: sau khi đứt `l13`, `R1` học route OSPF `10.2.24.8/29 via 10.2.24.2`, nên Docker không cho gắn trực tiếp lại IP `10.2.24.9/29` khi chưa xóa route này. Nhóm tái tạo `r1`, chạy `deploy.py` và `verify.py --save` để đưa mạng về `RESULT: PASS` trước khi làm D3.)*

---

## D3. Control plane của R2 bị treo (`docker pause` / `unpause`)

### D3.1. Cách làm

Điều kiện đầu: mạng ở trạng thái `RESULT: PASS`. Chi tiết toàn bộ output có gắn timestamp tại `evidence/D3-pause-r2.txt`.
1. Chạy ping liên tục `h1 → h2` (`ping -c 70 10.102.124.74`, đi qua `R2`).
2. Ghi mốc thời gian và chạy `docker pause da3-0224-r2-1`.
3. Theo dõi `show ip ospf neighbor` trên `R1` mỗi giây cho tới khi `10.102.24.2` biến mất.
4. Chờ thêm 6 giây để quan sát mất kết nối rõ ràng, sau đó chạy `docker unpause da3-0224-r2-1`.
5. Tiếp tục theo dõi `R1` cho tới khi `10.102.24.2` trở lại trạng thái `Full` và `ping` thông lại.

### D3.2. Bằng chứng

```
T_PAUSE=17:27:51
$ docker pause da3-0224-r2-1

[17:27:52, +1.1s] still present: 10.102.24.2  1 Full/DR  Up Time 37.053s  Dead Time 32.945s
[17:28:03, +12.5s] still present: 10.102.24.2  1 Full/DR  Up Time 48.436s  Dead Time 21.562s
[17:28:16, +25.2s] still present: 10.102.24.2  1 Full/DR  Up Time 1m01s    Dead Time 8.759s
[DETECTED at 17:28:25, +34.39s] 10.102.24.2 vanished from R1 OSPF neighbor

T_UNPAUSE=17:28:31 (+40.7s after pause)
$ docker unpause da3-0224-r2-1

[17:28:32, +1.1s after unpause] R2 state: not listed
[17:28:38, +6.0s after unpause] R2 state: not listed
[RECOVERED Full at 17:28:41, +9.90s after unpause]
10.102.24.2  1 Full/DR  Up Time 0.035s  Dead Time 39.964s  eth0:10.2.24.1
```

**Kết quả ping `h1 → h2` (trích đoạn tại các mốc chuyển trạng thái):**
```
[17:27:50 | pre]         64 bytes from 10.102.124.74: seq=3  ttl=62 time=0.262 ms
[17:27:51 | pause+0.7s]  64 bytes from 10.102.124.74: seq=4  ttl=62 time=0.191 ms
...  (tiếp tục thông đều suốt 33.7 giây dù R2 đang bị pause!)
[17:28:24 | pause+33.7s] 64 bytes from 10.102.124.74: seq=37 ttl=62 time=0.239 ms
     --- mất 26 gói: seq=38..63 (~26 giây) ---
[17:28:51 | unpause+20.0s] 64 bytes from 10.102.124.74: seq=64 ttl=62 time=0.201 ms
...
[17:28:56 | unpause+25.0s] 64 bytes from 10.102.124.74: seq=69 ttl=62 time=0.266 ms

70 packets transmitted, 44 received, 37% packet loss
round-trip min/avg/max = 0.046/0.290/0.591 ms
```

### D3.3. Số liệu đo được

- **Thời gian phát hiện trên R1**: **34,39 giây** (phụ thuộc phần còn lại của OSPF Dead Timer 40s tại thời điểm pause).
- **Ping `h1 → h2` còn thông sau khi pause**: **~33,7 giây** (`seq=4` đến `seq=37`, không mất gói nào trong suốt thời gian `R2` còn trong bảng neighbor của `R1`).
- **Thời gian mất kết nối (số gói ping mất)**: **26 gói** (`seq=38..63`, xấp xỉ **26 giây**, `37% packet loss` trên tổng 70 gói).
- **Thời gian OSPF `Full` trở lại sau unpause**: **9,90 giây** (`17:28:31 → 17:28:41`).
- **Thời gian ping `h1 → h2` thông lại sau unpause**: **~20,0 giây** (`17:28:31 → 17:28:51`, từ lúc unpause đến `seq=64`).

### D3.4. Giải thích vì sao R2 vẫn chuyển tiếp gói tin khi FRR đã dừng

`docker pause` dùng cơ chế **Linux cgroups freezer** để đóng băng các tiến trình user-space bên trong container `R2` (bao gồm `ospfd` và `zebra` của FRR). Do đó **control plane** của `R2` ngừng hoàn toàn — không gửi được gói OSPF Hello hay cập nhật bảng định tuyến mới.

Tuy nhiên, việc **chuyển tiếp gói tin (data plane)** do **Linux kernel** của host (trong network namespace của `R2`) thực hiện dựa trên bảng định tuyến FIB và trạng thái `ip_forward=1` đã được cài sẵn trong kernel. Vì `docker pause` không xóa bảng định tuyến kernel hay ngắt interface mạng của `R2`, nên `R2` **vẫn tiếp tục forward gói tin `h1 ↔ h2` bình thường** cho tới khi OSPF Dead Timer trên `R1` hết hạn (~34s) và `R1` tự rút route tới `LAN2` (`10.102.124.64/26`).

---

## Tổng hợp kết quả Phần D

| Thử nghiệm | Thời gian phát hiện | Thời gian mất kết nối (ping mất) | Thời gian khôi phục bằng tự động hóa / sau unpause |
|---|---|---|---|
| **D1** Đứt link `l13` | **~0,18 giây** (`+175ms`) | **0 gói** (0% loss; `ttl` đổi `62 → 61`) | Không cần deploy lại (OSPF tự chuyển sang `R1 → R2 → R3`) |
| **D2** Tái triển khai `R1` *(từ báo cáo TV2)* | Phát hiện ngay khi `show running-config` mất `router ospf` | — *(không đo ping liên tục)* | **~29,6 giây** (`01:09:42 → 01:10:11` tới `RESULT: PASS`) |
| **D3** Pause control plane `R2` | **34,39 giây** (OSPF Dead Timer) | **26 gói** (`seq=38..63`, ~26 giây) | OSPF `Full`: **9,90 giây**; Ping thông lại: **~20,0 giây** sau unpause |

## So sánh cơ chế phát hiện và số liệu giữa D1 và D3

| Tiêu chí | D1 (Đứt link `l13`) | D3 (`docker pause` R2) |
|---|---|---|
| **Tình trạng link vật lý / veth** | Interface `eth1` trên `R1` bị gỡ bỏ ngay lập tức | Interface và link vẫn **UP** bình thường |
| **Cơ chế phát hiện trên R1** | **Sự kiện kernel (netlink link-down)** báo ngay cho `zebra`/`ospfd` | **Hết hạn OSPF Dead Timer** (mặc định 40 giây, không nhận được Hello) |
| **Thời gian phát hiện** | **~0,18 giây** (gần như tức thời) | **34,39 giây** (phụ thuộc Dead Timer còn lại) |
| **Số gói ping mất** | **0 gói** (chuyển đường sang `R2` tức thời) | **26 gói** (xảy ra sau khi `R1` hết Dead Timer và rút route) |
| **Hành vi chuyển tiếp** | Chuyển sang đường dự phòng `R1 → R2 → R3` | `R2` vẫn forward gói tin suốt ~33,7s dù FRR bị treo, rồi mới mất kết nối khi `R1` rút route |

**Nguyên nhân cốt lõi:** Trong D1, sự cố nằm ở **tầng liên kết (link down)** nên kernel phát hiện ngay và kích hoạt FRR tính lại SPF trong vài trăm mili-giây. Ngược lại, trong D3, link vẫn UP nên `R1` không có tín hiệu tầng thấp nào báo sự cố — `R1` chỉ có thể dựa vào việc không nhận được gói OSPF Hello trong khoảng Dead Timer (40s) để kết luận `R2` đã ngừng hoạt động. Điều này minh họa rõ sự tách biệt giữa **data plane** (Linux kernel forwarding) và **control plane** (FRR/OSPF) trong thiết kế mạng hiện đại.
