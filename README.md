# Đồ án 3: Tự động hóa mạng trên nền container (CSC11004)

Nhóm **K = 0224** (X = 2, Y = 24)

| Thành viên | MSSV |
|---|---|
| Thành viên 1 | 24120087 |
| Thành viên 2 | 24120094 |
| Thành viên 3 | 24120043 |

Mạng gồm 3 router FRRouting nối tam giác chạy OSPF, 3 máy trạm (h1, h2, srv3) và máy điều khiển `netauto`, dựng bằng Docker Compose. Các script Python cấu hình, kiểm tra, sao lưu và khôi phục mạng.

> **Ghi chú cho nhóm (xóa khi nộp):** các lệnh chạy script bên dưới giả định `compose.yaml` gắn thư mục `scripts/` vào container `netauto` tại `/work/scripts` và truyền `NET_PASS` qua biến môi trường. Nếu `compose.yaml` thực tế khác, sửa đường dẫn ở mục 3 đến 6 cho khớp.

## Yêu cầu môi trường

- Docker Engine 28 trở lên và Docker Compose v2 (kiểm tra: `docker version`, `docker compose version`).
- Chạy mọi lệnh trên laptop, trong thư mục dự án.
- Các script Python (`deploy.py`, `backup.py`, `verify.py`) chạy **bên trong container `netauto`**, vì chỉ `netauto` nối được vào mạng mgmt để SSH vào router.

## Bảng địa chỉ (K = 0224)

| Mạng Docker | Subnet | Các địa chỉ |
|---|---|---|
| mgmt | 172.20.24.0/24 | netauto .10, R1 .11, R2 .12, R3 .13, gateway .254 |
| l12 (R1-R2) | 10.2.24.0/29 | R1 .1, R2 .2, gateway .6 |
| l13 (R1-R3) | 10.2.24.8/29 | R1 .9, R3 .10, gateway .14 |
| l23 (R2-R3) | 10.2.24.16/29 | R2 .17, R3 .18, gateway .22 |
| lan1 (R1) | 10.102.124.0/26 | R1 .1, h1 .10, gateway .62 |
| lan2 (R2) | 10.102.124.64/26 | R2 .65, h2 .74, gateway .126 |
| lan3 (R3) | 10.102.124.128/26 | R3 .129, srv3 .138, gateway .190 |

| Router | Hostname | Loopback |
|---|---|---|
| R1 | R1-0224 | 10.102.24.1/32 |
| R2 | R2-0224 | 10.102.24.2/32 |
| R3 | R3-0224 | 10.102.24.3/32 |

## Cấu trúc thư mục

```
compose.yaml          mô hình 7 container, 7 mạng (project da3-0224)
router/               image router FRR (từ bộ netauto-lab)
netauto/              image máy điều khiển (từ bộ netauto-lab)
web/index.html        trang web của srv3 ("Nhóm 0224")
scripts/
  inventory.yaml      dữ liệu riêng của từng router
  templates/          template Jinja2 sinh cấu hình FRR
  common.py           hàm dùng chung
  deploy.py           sinh và đẩy cấu hình (không lưu)
  verify.py           kiểm tra, --save để lưu khi PASS
  backup.py           sao lưu running-config
  backups/            các file <hostname>-<thời gian>.cfg
```

## Các bước chạy từ đầu

### 0. Chuẩn bị mật khẩu

Mật khẩu router không ghi trong file nào của dự án. Tạo file `.env` (đã nằm trong `.gitignore`) từ mẫu:

```
cp .env.example .env
```

Mở `.env`, điền giá trị `NET_PASS` do nhóm thống nhất (xem bộ lab). Không commit file `.env`.

### 1. Dựng mô hình (Phần A)

```
docker compose down
docker compose up -d --build
docker compose ps
```

Kiểm tra:

```
docker network ls
docker compose exec h1 ip route
docker compose exec r1 ip route
```

Kết quả mong đợi: 7 container chạy, 7 mạng của project `da3-0224`; h1 có default route qua `10.102.124.1`; r1 **không** có default route.

### 2. Sao lưu cấu hình hiện tại (Phần C)

Chạy trước mỗi lần thay đổi cấu hình:

```
docker compose exec netauto python3 /work/scripts/backup.py
```

Kết quả: các file `scripts/backups/<hostname>-<thời gian>.cfg` cho từng router (ví dụ `R1-0224-20261219-214820.cfg`).

### 3. Xem cấu hình sẽ áp dụng (Phần B)

```
docker compose exec netauto python3 /work/scripts/deploy.py --dry-run
```

Chỉ in cấu hình, không kết nối router.

### 4. Áp dụng cấu hình (Phần B)

```
docker compose exec netauto python3 /work/scripts/deploy.py
```

Mỗi router in `[OK]`. Nếu router trả về dòng bắt đầu bằng `%` thì script in `[FAIL]` kèm dòng lỗi và thoát với mã khác 0. Script **không lưu** cấu hình. Chạy lại lần nữa vẫn không lỗi.

### 5. Kiểm tra và lưu (Phần C)

```
docker compose exec netauto python3 /work/scripts/verify.py
```

Mỗi mục in `[PASS]` hoặc `[FAIL]`; OSPF cần khoảng 40 giây để hội tụ nên script thử lại nhiều lần. Cuối cùng in `RESULT: PASS` hoặc `RESULT: FAIL` (mã thoát 0 hoặc 1).

Khi có `RESULT: PASS`, lưu cấu hình:

```
docker compose exec netauto python3 /work/scripts/verify.py --save
```

### 6. Kiểm tra đầu-cuối từ máy trạm (Phần C)

```
docker compose exec h1 ping -c 3 10.102.124.74
docker compose exec h1 wget -qO- http://10.102.124.138
docker compose exec h1 traceroute -n 10.102.124.138
```

Kết quả mong đợi: ping thông; trang web có dòng "Nhóm 0224"; traceroute đi qua R1, rồi tới R3 (đường trực tiếp l13) hoặc qua R2 tùy chi phí OSPF.

### 7. Ca kiểm tra cố ý sai (Phần C)

1. Sửa sai một giá trị trong `scripts/inventory.yaml` (ví dụ LAN của r3).
2. Chạy `verify.py` và xem mã thoát:

```
docker compose exec netauto python3 /work/scripts/verify.py
echo $?
```

3. `verify.py` phải báo `[FAIL]` đúng mục liên quan và thoát mã 1.
4. Sửa lại inventory về giá trị đúng.

### 8. Sự cố và khôi phục (Phần D)

Ghi mốc thời gian trên laptop ngay trước lệnh gây sự cố: `date +%T`. Đưa mạng về trạng thái `RESULT: PASS` trước mỗi thử nghiệm.

**D1: Đứt link L13.** Ping liên tục h1 → srv3 ở một cửa sổ khác:

```
docker compose exec h1 ping 10.102.124.138
date +%T
docker network disconnect da3-0224_l13 da3-0224-r1-1
```

Theo dõi `show ip ospf neighbor` trên R1, chạy `traceroute` trước và sau, rồi chạy `verify.py`.

**D2: Tái triển khai R1.**

```
date +%T
docker compose up -d --force-recreate --no-deps r1
docker compose exec r1 vtysh -c "show running-config"
docker compose exec netauto python3 /work/scripts/deploy.py
docker compose exec netauto python3 /work/scripts/verify.py --save
```

Cấu hình FRR nằm trong container, không có volume, nên R1 mất cấu hình (không còn `router ospf`) cho tới khi chạy `deploy.py`.

**D3: Control plane của R2 bị treo.** Ping liên tục h1 → h2 (đi qua R2):

```
docker compose exec h1 ping 10.102.124.74
date +%T
docker pause da3-0224-r2-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"
docker unpause da3-0224-r2-1
```

Với mỗi thử nghiệm, ghi riêng: thời gian phát hiện, thời gian mất kết nối (số gói ping mất, tính từ các `icmp_seq` bị thiếu), thời gian khôi phục bằng tự động hóa. Kết quả nằm trong báo cáo.

### 9. Dọn dẹp

```
docker compose down
```

## Lưu ý

- Mật khẩu chỉ nằm trong `.env` trên máy mỗi người; không commit, không đưa vào file nộp.
- Tên project, hostname và địa chỉ đều theo mã nhóm K = 0224; không đổi.
- Trước khi nộp: xóa `__pycache__/`, `.env`, `.git` khỏi thư mục nén, và kiểm tra các file `.cfg` trong `scripts/backups/` không chứa mật khẩu.
