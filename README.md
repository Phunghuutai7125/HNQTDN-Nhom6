<img src="docs/logo/dnu_logo.png" alt="Logo Trường Đại học Đại Nam" width="72">

# Business Internship

**Nền tảng ERP thực hành cho học phần Hội nhập và QT phần mềm DN**

Dự án của Khoa Công nghệ thông tin, Trường Đại học Đại Nam, xây dựng trên **Odoo 20 Community**. Sinh viên có thể chạy hệ thống trên máy cá nhân, thực hành các quy trình nghiệp vụ và phát triển module Odoo.

[Khoa Công nghệ thông tin](https://dainam.edu.vn/vi/khoa/khoa-cong-nghe-thong-tin) · [Trường Đại học Đại Nam](https://dainam.edu.vn) · [AIoTLab](https://www.facebook.com/DNUAIoTLab)

## Bắt đầu trên Ubuntu WSL 2

Trên Windows, cài [Ubuntu của Canonical từ Microsoft Store](https://apps.microsoft.com/detail/9pdxgncfsczv). Kiểm tra bằng `wsl -l -v` trong PowerShell. Dòng Ubuntu cần hiển thị `VERSION 2`. [Hướng dẫn WSL của Microsoft](https://learn.microsoft.com/windows/wsl/install)

Trong cửa sổ Ubuntu, cài Git nếu máy chưa có.

```bash
sudo apt update
sudo apt install -y git
```

Clone nhánh mặc định và chạy nền tảng.

```bash
mkdir -p ~/ttdn
cd ~/ttdn
git clone https://github.com/FIT-DNU/Business-Internship.git
cd Business-Internship
./start.sh
```

Lần đầu, [`start.sh`](start.sh) cài các gói hệ thống còn thiếu, tạo môi trường Python 3.12, chuẩn bị PostgreSQL và cài các module học phần trên cơ sở dữ liệu `ttdn_odoo20`. Nhập mật khẩu Ubuntu nếu `sudo` yêu cầu.

Khi thấy `HTTP service running`, mở [trang đăng nhập Odoo](http://localhost:8069/web/login). Tài khoản ban đầu của cơ sở dữ liệu mới là `admin` / `admin`. Đổi mật khẩu sau lần đăng nhập đầu tiên.

## Quản lý Odoo trong Ubuntu

Chạy các lệnh sau từ thư mục repo. Nếu đã clone trước khi có bộ script này, chạy `git pull --ff-only` để lấy bản mới.

| Lệnh | Công dụng |
| --- | --- |
| [`./start.sh`](start.sh) | Cài các thành phần còn thiếu khi cần và chạy Odoo trong Terminal. |
| [`./status.sh`](status.sh) | Xem Odoo đang chạy, đang khởi tạo hay đã dừng. |
| [`./stop.sh`](stop.sh) | Dừng phiên Odoo của repo này. Có thể chạy từ một Terminal Ubuntu khác. |
| [`./restart.sh`](restart.sh) | Dừng phiên hiện tại rồi khởi động lại Odoo trong Terminal. |

Dùng `Ctrl+C` trong Terminal đang chạy Odoo hoặc `./stop.sh` trước khi đóng cửa sổ. Nếu đã đóng cửa sổ mà Odoo vẫn chạy, mở lại Ubuntu, vào thư mục repo và chạy `./stop.sh`. PostgreSQL và dữ liệu thực hành vẫn sẵn sàng cho lần chạy sau.

## Module thực hành

Các module của đề tài NHOM6-PHT đã được port sang Odoo 20. Khi cài mới, dùng database mới; không kết nối database Odoo 15 hoặc database Odoo 20 đang có dữ liệu văn bản cũ.

| Module | Nội dung |
| --- | --- |
| [Nhân sự](addons/nhan_su) | Quản lý hồ sơ nhân viên, đơn vị, chức vụ, lịch sử công tác và chứng chỉ. |
| [Quản lý khách hàng](addons/quan_ly_khach_hang) | Quản lý khách hàng, cơ hội, hợp đồng, giao dịch và chăm sóc khách hàng. |
| [Quản lý kinh doanh](addons/quan_ly_kinh_doanh) | Quản lý pipeline cơ hội, báo giá và đơn hàng theo quy trình CRM/Sales. |
| [Quản lý văn bản](addons/quan_ly_van_ban) | Theo dõi văn bản đến, văn bản đi, danh mục và lịch sử xử lý. |
| [Liên thông khách hàng - văn bản](addons/quan_ly_khach_hang_quan_ly_van_ban) | Tự động lập văn bản từ hợp đồng và phản hồi khách hàng. |
| [DNU AI Base](addons/dnu_ai_base) | Kết nối Gemini dùng chung, kiểm tra đầu vào và xử lý lỗi API. |
| [Trợ lý AI nhân sự](addons/nhan_su_ai) | Hỏi đáp dữ liệu nhân sự bằng tiếng Việt và OCR ảnh. |
| [DNU Professional Backend UI](addons/dnu_ui_polish) | Hoàn thiện giao diện quản trị Odoo cho các ứng dụng DNU. |
| [Auto Backup](addons/auto_backup) | Cấu hình lịch sao lưu cơ sở dữ liệu vào máy cục bộ hoặc qua SFTP. |
| [MuK Backend Theme](addons/muk_web_theme) | Giao diện quản trị và thanh điều hướng cho Odoo Community. |

## Cập nhật bản đã cài

Chạy các lệnh sau trong thư mục repo để nạp lại định nghĩa giao diện của hai module nghiệp vụ trên cơ sở dữ liệu hiện có.

```bash
git pull --ff-only
./stop.sh
./venv/bin/python odoo-bin.py -c odoo-wsl.conf \
  -u dnu_ai_base,nhan_su,nhan_su_ai,quan_ly_khach_hang,quan_ly_kinh_doanh,quan_ly_van_ban,dnu_ui_polish \
  --no-http --stop-after-init
./start.sh
```

Nếu chỉ sửa một module trong đồ án, truyền tên module đó cho `-u`. Tệp `odoo-wsl.conf` là cấu hình cục bộ do script tạo.

  Để bật các tính năng AI, đặt biến môi trường `GEMINI_API_KEY` trước khi chạy Odoo hoặc tạo System Parameter `dnu_ai_base.gemini_api_key` trong **Settings → Technical → Parameters → System Parameters**. Có thể đặt model bằng `dnu_ai_base.gemini_model`. Không lưu API key trong mã nguồn. Khi người dùng chạy phân tích, nội dung phản hồi, ghi chú tương tác hoặc tệp văn bản được gửi tới Google Gemini; không gửi văn bản mật hoặc dữ liệu không được phép chia sẻ. Hỏi dữ liệu khách hàng bằng tiếng Việt chỉ gửi câu hỏi tới Gemini; kết quả khách hàng được truy vấn trong Odoo theo quyền người dùng và không gửi ngược lên Gemini. Mọi phân tích AI là gợi ý để người dùng xem xét, không tự động đổi trạng thái hay chuyển xử lý.

  Để tạo database thực hành mới có sẵn dữ liệu mẫu, đặt `db_name` trong `odoo-wsl.conf` sang tên database mới rồi chạy `ODOO_WITH_DEMO=1 ./start.sh` lần đầu. Chỉ có tác dụng khi các module được cài lần đầu trên database đó; không tự chèn dữ liệu mẫu vào database đã cài module.

  Dữ liệu demo QLVB hiện gồm danh mục và văn bản đến. Demo văn bản đi chưa được bật vì tệp mẫu tham chiếu các mã nhân viên không có trong module `nhan_su`.

  Để bật thông báo Telegram khi xác nhận hợp đồng, tạo hai System Parameters trong **Settings → Technical → Parameters → System Parameters**:

- `quan_ly_khach_hang.telegram_bot_token`
- `quan_ly_khach_hang.telegram_chat_id`

Không lưu token trong mã nguồn. Nếu không cấu hình, hợp đồng và nhiệm vụ vẫn được tạo; Odoo ghi cảnh báo rằng thông báo Telegram chưa được cấu hình.

Để chạy trên database riêng trong WSL, đặt tên database khi tạo cấu hình lần đầu:

```bash
ODOO_DATABASE=ttdn_nhom6_odoo20 ./start.sh
```

Nếu `odoo-wsl.conf` đã tồn tại, sửa `db_name` trong tệp đó sang `ttdn_nhom6_odoo20` trước khi chạy `./start.sh`; script không ghi đè cấu hình hiện có.

## Xử lý lỗi thường gặp

| Triệu chứng | Cách kiểm tra |
| --- | --- |
| Cổng `8069` đang được dùng | Thử `./status.sh` và `./stop.sh` trong thư mục repo đang chạy Odoo. Nếu cổng thuộc ứng dụng khác, đổi `http_port` trong `odoo-wsl.conf` rồi dùng cổng mới trên trình duyệt. |
| Odoo báo lỗi kết nối PostgreSQL | Trong Ubuntu, chạy `pg_isready`. Nếu dịch vụ chưa chạy, dùng `sudo systemctl start postgresql`. |
| Ubuntu báo chưa chạy systemd | Kiểm tra distro đang dùng WSL 2 và làm theo [hướng dẫn bật systemd](https://learn.microsoft.com/windows/wsl/systemd). |

<details>
<summary>Dùng PostgreSQL trong Docker</summary>

Phương án này dùng [Docker Compose](docker-compose.yml) cho PostgreSQL 16 và chạy Odoo từ mã nguồn. Chuẩn bị Docker Compose v2, Python 3.12 và các thư viện hệ thống theo [tài liệu cài đặt Odoo 20](https://www.odoo.com/documentation/20.0/administration/on_premise/source.html).

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d --wait
cp -n odoo.conf.template odoo.conf

python odoo-bin.py -c odoo.conf -d ttdn_odoo20 \
  -i nhan_su,dnu_ai_base,nhan_su_ai,quan_ly_khach_hang,quan_ly_kinh_doanh,quan_ly_van_ban,dnu_ui_polish,auto_backup,muk_web_theme \
  --without-demo --stop-after-init
python odoo-bin.py -c odoo.conf -d ttdn_odoo20
```

Compose mở PostgreSQL tại `127.0.0.1:5431`. Nếu dùng chức năng sao lưu, hãy cài `pg_dump` cùng phiên bản chính với PostgreSQL.

</details>

## Bài tập lớn sinh viên

- [Khóa 15](docs/projects/K15/README.md)
- [Khóa 16](docs/projects/K16/README.md)
- [Khóa 17](docs/projects/K17/README.md)

## Giấy phép và ghi công

Xem [LICENSE](LICENSE) và [COPYRIGHT](COPYRIGHT) của mã nguồn. Giao diện MuK và các module phụ thuộc được lấy từ [MuK IT 20.0](https://github.com/muk-it/odoo-modules/tree/974a74e57b678c82d976fa1addc96a7aa5203e54).

© 2024 AIoTLab, Khoa Công nghệ thông tin, Trường Đại học Đại Nam.
