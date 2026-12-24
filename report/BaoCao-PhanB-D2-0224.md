# Báo cáo Đồ án 3 (nhóm K = 0224): Phần B và thử nghiệm D2

Người thực hiện: Thành viên 2 (MSSV 24120094). Nhóm K = 0224, X = 2, Y = 24.

Tài liệu này gồm hai phần để ghép vào báo cáo PDF chung: **Phần B** (cấu hình tự động, kèm phần sao lưu của `backup.py`) và **thử nghiệm D2** (tái triển khai R1).

---

# Phần B: Cấu hình tự động

## B.1. Cách làm

Quy trình thay đổi cấu hình của nhóm là: sao lưu (`backup.py`) → áp dụng (`deploy.py`) → kiểm tra (`verify.py`) → chỉ lưu khi PASS (`verify.py --save`). Phần B gồm ba thành phần: dữ liệu (inventory), mẫu cấu hình (template) và script áp dụng (`deploy.py`).

**Inventory (`scripts/inventory.yaml`).** Chứa toàn bộ dữ liệu riêng của từng router, nên các script không ghi cứng địa chỉ nào. Mỗi router (r1, r2, r3) có:

| Khóa | Ý nghĩa | Ví dụ với R1 |
|---|---|---|
| `host` | địa chỉ mgmt mà `netauto` SSH vào | 172.20.24.11 |
| `hostname` | tên router, khớp `hostname:` trong `compose.yaml` | R1-0224 |
| `loopback` | địa chỉ loopback (/32), cũng là router ID OSPF | 10.102.24.1 |
| `lan` | mạng LAN: tên, subnet, địa chỉ router, máy trạm | lan1, 10.102.124.0/26, .1, h1 |
| `links` | các link tới router khác: mạng, địa chỉ hai đầu, tên router láng giềng | l12 (10.2.24.0/29), l13 (10.2.24.8/29) |

Mật khẩu **không** nằm trong inventory: `devices.py` của bộ lab đọc từ biến môi trường `NET_PASS`.

**Template Jinja2 (`scripts/templates/router.frr.j2`).** Sinh cấu hình cho mỗi router từ inventory:

- `interface lo` với địa chỉ loopback `/32`.
- `router ospf`: router ID bằng địa chỉ loopback; khai báo `network ... area 0` cho các link, LAN và loopback. OSPF **không** chạy trên mạng mgmt vì template không khai báo mạng này.
- Template không đặt `hostname`: tên router đã được đặt bởi khóa `hostname:` trong `compose.yaml`, và `verify.py` đối chiếu tên đó với inventory.

**Script `scripts/deploy.py`.**

- `--dry-run`: chỉ render template và in cấu hình của ba router, không kết nối router.
- Chạy thật: kết nối SSH tới từng router (Netmiko, dùng `devices.py`), đẩy cấu hình bằng `send_config_set`. Script **không** gọi `write memory`, nên cấu hình chưa được lưu; chỉ `verify.py --save` mới lưu và chỉ khi kết quả PASS.
- Bắt lỗi: nếu output của router có dòng bắt đầu bằng `%`, script in `[FAIL]` kèm dòng lỗi và kết thúc với mã thoát 1. Nếu mọi router áp dụng thành công thì in `[OK]` và mã thoát 0.
- Chạy lại không lỗi: các lệnh đều đặt lại giá trị (địa chỉ loopback, router ID, khai báo `network`), nên chạy `deploy.py` hai lần liền cho cùng kết quả.

**Script `scripts/backup.py`.** Chạy `show running-config` trên từng router và lưu vào `scripts/backups/<hostname>-<thời gian>.cfg`. Thời gian trong tên file là giờ UTC của container. Script chạy trước mỗi lần thay đổi cấu hình.

## B.2. Bằng chứng

### B.2.1. `deploy.py --dry-run`

Lệnh: `docker compose exec netauto python3 /lab/deploy.py --dry-run`

```
===== R1-0224 (r1, 172.20.24.11) =====
interface lo
 ip address 10.102.24.1/32
!
router ospf
 ospf router-id 10.102.24.1
 network 10.2.24.0/29 area 0
 network 10.2.24.8/29 area 0
 network 10.102.124.0/26 area 0
 network 10.102.24.1/32 area 0
!
===== R2-0224 (r2, 172.20.24.12) =====
interface lo
 ip address 10.102.24.2/32
!
router ospf
 ospf router-id 10.102.24.2
 network 10.2.24.0/29 area 0
 network 10.2.24.16/29 area 0
 network 10.102.124.64/26 area 0
 network 10.102.24.2/32 area 0
!
===== R3-0224 (r3, 172.20.24.13) =====
interface lo
 ip address 10.102.24.3/32
!
router ospf
 ospf router-id 10.102.24.3
 network 10.2.24.8/29 area 0
 network 10.2.24.16/29 area 0
 network 10.102.124.128/26 area 0
 network 10.102.24.3/32 area 0
!
```

### B.2.2. `backup.py` (chạy trước khi thay đổi cấu hình)

Lệnh: `docker compose exec netauto python3 /lab/backup.py`

```
[OK] R1-0224: lab/backups/R1-0224-20261221-151226.cfg
[OK] R2-0224: lab/backups/R2-0224-20261221-151226.cfg
[OK] R3-0224: lab/backups/R3-0224-20261221-151226.cfg
```

Thư mục `/lab` trong container là thư mục `scripts/` trên laptop (volume `./scripts:/lab`), nên các file nằm ở `scripts/backups/` trên laptop.

Danh sách file sao lưu trong `scripts/backups/` (lệnh `dir scripts/backups`), gồm ba lần chạy `backup.py`, mỗi lần một file cho mỗi router:

```
Mode                 LastWriteTime         Length Name
----                 -------------         ------ ----
-a---l        12/21/2026  10:12 PM            192 R1-0224-20261221-151226.cfg
-a---l        12/23/2026   8:29 PM            180 R1-0224-20261223-010723.cfg
-a---l        12/23/2026   9:42 PM            192 R1-0224-20261223-144253.cfg
-a---l        12/21/2026  10:12 PM            192 R2-0224-20261221-151226.cfg
-a---l        12/23/2026   8:29 PM            180 R2-0224-20261223-010723.cfg
-a---l        12/23/2026   9:42 PM            192 R2-0224-20261223-144253.cfg
-a---l        12/21/2026  10:12 PM            192 R3-0224-20261221-151226.cfg
-a---l        12/23/2026   8:29 PM            180 R3-0224-20261223-010723.cfg
-a---l        12/23/2026   9:43 PM            192 R3-0224-20261223-144253.cfg
```

Tên file có dạng `<hostname>-<yyyymmdd>-<hhmmss>.cfg` với hostname đúng mã nhóm (R1-0224, R2-0224, R3-0224). Giờ trong tên file là giờ UTC của container, còn cột `LastWriteTime` là giờ của laptop (UTC+7).

### B.2.3. `deploy.py` (chạy thật, hai lần liền)

Lệnh: `docker compose exec netauto python3 /lab/deploy.py` (chạy hai lần)

```
[OK] R1-0224: đã áp dụng cấu hình (chưa lưu)
[OK] R2-0224: đã áp dụng cấu hình (chưa lưu)
[OK] R3-0224: đã áp dụng cấu hình (chưa lưu)
```

Lần chạy thứ hai cho cùng kết quả, không lỗi.

### B.2.4. `show running-config` của ba router

Lệnh: `docker compose exec r1 vtysh -c "show running-config"` (tương tự với r2, r3)

R1:
```
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R1-0224
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.102.24.1/32
exit
!
router ospf
 ospf router-id 10.102.24.1
 network 10.2.24.0/29 area 0
 network 10.2.24.8/29 area 0
 network 10.102.24.1/32 area 0
 network 10.102.124.0/26 area 0
exit
!
end
```

R2:
```
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R2-0224
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.102.24.2/32
exit
!
router ospf
 ospf router-id 10.102.24.2
 network 10.2.24.0/29 area 0
 network 10.2.24.16/29 area 0
 network 10.102.24.2/32 area 0
 network 10.102.124.64/26 area 0
exit
!
end
```

R3:
```
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R3-0224
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.102.24.3/32
exit
!
router ospf
 ospf router-id 10.102.24.3
 network 10.2.24.8/29 area 0
 network 10.2.24.16/29 area 0
 network 10.102.24.3/32 area 0
 network 10.102.124.128/26 area 0
exit
!
end
```

### B.2.5. Kết quả OSPF sau khi deploy

Trên R1, sau khoảng 40 giây:

```
Neighbor ID     Pri State           Up Time         Dead Time Address         Interface
10.102.24.2       1 Full/DR         7m35s             34.203s 10.2.24.2       eth1:10.2.24.1
10.102.24.3       1 Full/DR         7m32s             37.057s 10.2.24.10      eth2:10.2.24.9
```

R1 có hai neighbor ở trạng thái Full, đúng với router ID của R2 (10.102.24.2) và R3 (10.102.24.3). Bảng route OSPF của R1 có đủ loopback và LAN của R2, R3 (ví dụ `10.102.124.64/26` qua `10.2.24.2` và `10.102.124.128/26` qua `10.2.24.10`).

### B.2.6. Ca lỗi `%` của `deploy.py`

Để kiểm tra khả năng phát hiện lỗi, tạm thêm một lệnh sai (`bogus command`) vào template rồi chạy `deploy.py`:

```
[FAIL] R1-0224: % Unknown command: bogus command
[FAIL] R2-0224: % Unknown command: bogus command
[FAIL] R3-0224: % Unknown command: bogus command
```

Kiểm tra mã thoát bằng `echo $LASTEXITCODE` trên PowerShell cho kết quả **1**. Sau đó lệnh sai được xóa khỏi template và `deploy.py` chạy lại bình thường.

## B.3. Kết luận Phần B

Cấu hình của ba router được sinh hoàn toàn từ inventory và template, không ghi cứng địa chỉ trong script. `deploy.py` hỗ trợ `--dry-run`, đẩy cấu hình mà không lưu, phát hiện dòng lỗi `%` bằng `[FAIL]` và mã thoát khác 0, và chạy lại nhiều lần không lỗi. `backup.py` tạo file sao lưu đúng tên `<hostname>-<thời gian>.cfg`.

---

# Thử nghiệm D2: Tái triển khai R1 từ inventory và template

## D2.1. Cách làm

Điều kiện đầu: mạng đang ở trạng thái `RESULT: PASS` (đã `deploy.py` và `verify.py --save`).

Mốc thời gian ghi bằng `Get-Date` trên laptop (tương đương `date +%T` trên Linux và macOS). Các lệnh chạy lần lượt:

```powershell
$t0 = Get-Date
docker compose up -d --force-recreate --no-deps r1
docker compose exec r1 vtysh -c "show running-config"
docker compose exec netauto python3 /lab/deploy.py
docker compose exec netauto python3 /lab/verify.py --save
$t1 = Get-Date
```

Lệnh `docker compose up -d --force-recreate --no-deps r1` tạo lại riêng container R1, giữ nguyên địa chỉ IP, hostname và các mạng của nó.

## D2.2. Bằng chứng

### Cấu hình R1 ngay sau khi tạo lại, trước khi deploy

```
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R1-0224
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
end
```

R1 **không còn** `interface lo` và `router ospf`: cấu hình do `deploy.py` áp dụng đã mất.

### `deploy.py` (khôi phục)

```
[OK] R1-0224: đã áp dụng cấu hình (chưa lưu)
[OK] R2-0224: đã áp dụng cấu hình (chưa lưu)
[OK] R3-0224: đã áp dụng cấu hình (chưa lưu)
```

### `verify.py --save`

```
[WAIT] Lần thử 1/10: còn 6 mục chưa đạt, thử lại sau 6s...
[WAIT] Lần thử 2/10: còn 5 mục chưa đạt, thử lại sau 6s...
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
```

Hai dòng `[WAIT]` cho thấy `verify.py` thử lại trong lúc OSPF của R1 hội tụ lại.

## D2.3. Kết quả đo

| Đại lượng | Giá trị |
|---|---|
| Mốc bắt đầu (ngay trước `force-recreate`) | 01:09:42 |
| Mốc kết thúc (có `RESULT: PASS`) | 01:10:11 |
| **Thời gian khôi phục bằng tự động hóa** | **khoảng 29,6 giây** |

Thời gian tính từ lệnh đầu tiên của quy trình (`docker compose up -d --force-recreate --no-deps r1`) đến khi có `RESULT: PASS`. Mốc thời gian đo bằng `Get-Date` trên laptop; số đo gồm độ trễ thao tác nhỏ giữa các lệnh vì các lệnh được chạy lần lượt. (Một lần chạy thử trước đó, có thời gian gõ lệnh bằng tay, cho khoảng 118 giây; con số 29,6 giây là lần đo chính thức.)

## D2.4. Giải thích

Cấu hình FRR do `deploy.py` áp dụng được lưu **bên trong container R1** và container không có volume cho cấu hình. Vì vậy khi `docker compose up -d --force-recreate --no-deps r1` tạo lại container, R1 khởi động lại từ image với cấu hình cơ bản: nó còn hostname (do `compose.yaml`) nhưng mất `interface lo` và `router ospf`. R1 do đó không còn chạy OSPF với R2 và R3.

Ngược lại, toàn bộ thông tin cần thiết để dựng lại cấu hình đều nằm ngoài container: dữ liệu ở `inventory.yaml`, cách sinh cấu hình ở template Jinja2 và `deploy.py`. Chỉ cần chạy lại `deploy.py` là R1 nhận lại đúng cấu hình ban đầu mà không phải cấu hình tay. `verify.py` sau đó chờ OSPF hội tụ lại (thử lại nhiều lần), xác nhận hostname, neighbor Full và route OSPF của cả ba router, và chỉ khi `RESULT: PASS` mới lưu cấu hình bằng `--save`.

Thử nghiệm cũng cho thấy `deploy.py` an toàn khi chạy lại trên R2 và R3, vốn vẫn đang có cấu hình: kết quả vẫn `[OK]` và mạng không bị ảnh hưởng.

---

## Ghi chú khi ghép vào báo cáo chung (xóa khi nộp)

- Chèn ảnh chụp màn hình nếu cần; output trong file đã là output thật (hostname có "0224").
- Nếu chạy lại D2 và có số đo mới, thay bảng ở D2.3.
- Mục B.2.2: nếu chạy thêm `backup.py` trước lúc nộp, cập nhật lại danh sách bằng `dir scripts/backups`.
