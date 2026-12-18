# Chuyển Zalo Tool (tự gửi tin Zalo) sang máy khác

Gói `zalo-tool-<ngày giờ>.zip` gồm đủ để chạy ngay ở máy mới:
mã nguồn, thư viện, file `.env` (mật khẩu đăng nhập trang tool), phiên đăng nhập các nick Zalo, lịch sử đã gửi (để không nhắn trùng khách), cấu hình tự gửi, danh sách khách (`data/khach/`) và ảnh kèm tin (`data/hinh-anh/`).

> **Gói có mật khẩu, phiên Zalo và số điện thoại khách.** Chỉ chép bằng USB hoặc ổ riêng. Không đưa lên GitHub, không gửi qua nhóm chat. Chuyển xong thì xoá file zip.

> **Không bao giờ để tool chạy ở hai máy cùng lúc.** Mỗi nick Zalo chỉ giữ được một kết nối, hai máy sẽ đá nhau ra. Lịch sử gửi cũng không đồng bộ giữa hai máy, nên khách sẽ bị nhắn hai lần.

## 1. Máy mới: cài Node.js
Tải bản LTS tại https://nodejs.org (cần phiên bản 22.13 trở lên), cài như bình thường.

## 2. Máy cũ: tắt hẳn tool rồi đóng gói
1. Đóng cửa sổ `zalo-tool` và cửa sổ web (`start.cmd`, `python app.py`) nếu đang mở.
2. Tắt chế độ tự bật cùng Windows (mở PowerShell):
   ```powershell
   Disable-ScheduledTask -TaskName "Zalo Tool tu bat"
   ```
3. Để `python app.py` ở máy cũ không tự bật lại tool:
   ```powershell
   setx ZALO_TOOL_AUTOSTART 0
   ```
4. Kiểm tra tool đã tắt: lệnh dưới **không in ra gì** là được. Nếu còn, khởi động lại máy rồi kiểm tra lại.
   ```powershell
   Get-NetTCPConnection -LocalPort 3005 -State Listen -ErrorAction SilentlyContinue
   ```
5. Đóng gói, ra file trong `Desktop\dong-goi-zalo-tool\`:
   ```powershell
   cd "C:\Users\Admin\Desktop\web zalo mini app\zalo-tool"; node scripts/dong-goi.js
   ```

## 3. Máy mới: giải nén và chạy
1. Chép file zip sang, giải nén vào một thư mục cố định, ví dụ `C:\zalo-tool`. Không để trong OneDrive hoặc thư mục đồng bộ.
2. Bấm đúp `start-tool.cmd`. Cửa sổ này phải mở suốt; nếu tool lỗi, nó tự bật lại sau 10 giây.
3. Mở trình duyệt vào `http://localhost:3005`, đăng nhập bằng `APP_USER` / `APP_PASSWORD` trong file `.env`.
4. Kiểm tra:
   - Tab **Tài khoản**: các nick hiện "online". Nick nào báo hết phiên thì bấm quét QR, dùng điện thoại của nick đó quét lại. Zalo có thể đòi đăng nhập lại vì máy mới.
   - Tab **Kịch bản gửi tin**: không có ảnh nào báo thiếu.
   - Xem tình trạng tự gửi:
     ```powershell
     cd C:\zalo-tool; node scripts/autopilot.js status
     ```

## 4. Cho máy mới chạy 24/24
- Tắt chế độ ngủ: Cài đặt → Hệ thống → Nguồn → Ngủ: **Không bao giờ**.
- Tự bật tool khi mở máy: bấm `Win + R`, gõ `shell:startup`, Enter, rồi tạo lối tắt (shortcut) tới `C:\zalo-tool\start-tool.cmd` trong thư mục vừa mở.

## 5. Ghi chú
- Đường dẫn danh sách khách và ảnh trong `data/autopilot.json` đã đổi sang dạng tương đối (`khach/...`, `hinh-anh`). Tool tự hiểu chúng nằm trong `data/`. Từ nay, danh sách khách mới bỏ vào `data/khach/` rồi thêm `"khach/<tên file>.csv"` vào `audience_extra`.
- Muốn quay lại máy cũ: làm ngược lại (tắt máy mới, chạy `node scripts/dong-goi.js` ở máy mới, chép về).
- `AGENT_API_BASE` / `AGENT_TOKEN` trong `.env` là kết nối báo cáo về website. Không cần sửa.
- Mã nguồn tool nằm trong kho GitHub của website (thư mục `zalo-tool/`). Phần dữ liệu `data/`, `.env` và `node_modules/` không lên GitHub, nên muốn chuyển máy thì phải dùng gói zip này.
