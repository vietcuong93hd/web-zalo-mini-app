# Zalo Tool (nội bộ)

Tool nội bộ chạy nick Zalo cá nhân của anh Cường: gửi tin chào khách theo kịch bản đã duyệt (autopilot), hộp thư trả lời khách.

> Dùng thư viện không chính thức [`zca-js`](https://github.com/RFS-ADRENO/zca-js) (API Zalo Web). Tự động hoá nick cá nhân trái điều khoản Zalo — nick có thể bị hạn chế/khoá nếu gửi dồn dập. Giữ giới hạn tin/ngày thấp và chỉ nhắn người đã đồng ý nhận tin (Nghị định 91/2020).

## Chạy

```bash
npm install
cp .env.example .env   # đặt APP_PASSWORD
npm start              # http://localhost:3000 (đăng nhập: APP_USER / APP_PASSWORD)
```

Yêu cầu Node.js ≥ 22.13 (dùng SQLite có sẵn của Node). Dữ liệu nằm trong `data/` (DB + khoá mã hoá session) — **backup thư mục này**, mất `data/secret.key` thì phải quét QR lại toàn bộ nick.

## Tính năng

- **Tài khoản:** thêm nick bằng quét QR, session lưu mã hoá AES-256-GCM, tự kết nối lại khi khởi động, trạng thái realtime (online / hết phiên / đang mở Zalo Web nơi khác).
  - Lưu ý: mỗi nick chỉ giữ được 1 kết nối Zalo Web. Mở `chat.zalo.me` bằng nick đó ở nơi khác sẽ đá tool ra.
- **Kịch bản gửi tin (autopilot):** đường gửi tin chủ động duy nhất. Lấy khách từ danh sách Odoo, ghép tin đa dạng + 1 ảnh theo ngành, giãn tin, trần tin/ngày, khung giờ. Xem và sửa câu chữ, ảnh, tỉ lệ ngành ngay trên tab này. Cấu hình ở `data/autopilot.json`.
  - Nhiều nick: nick chính đặt bằng `DIRECT_ACCOUNT_ID` trong `.env` (bắt buộc khi có từ 2 nick online). Nick phụ khai trong `extra_senders` của autopilot.json: lộ trình làm ấm `ramp` (số tin/ngày theo ngày bắt đầu), giờ gửi, giãn tin, ngày nghỉ, lời chào riêng. Nick phụ bị chặn hoặc 2 lỗi/ngày thì tự dừng hẳn, bật lại bằng `node scripts/autopilot.js resume <id>`. Kiểm thử không gửi tin: `node scripts/test-autopilot-senders.js`.
- **Gửi lẻ** (`POST /api/direct/send`, `scripts/send-one.js`): 1 khách/lệnh, chặn gửi trùng 7 ngày, người lạ thì kèm lời mời kết bạn.
- **Hộp thư:** khách trả lời hiện ở đây và báo về Telegram; trả lời ngay trên tool.
- **Danh bạ:** đồng bộ bạn bè + nhãn, bật/tắt cho phép nhận tin từng người. Khách nhắn `STOP` / `hủy` / `từ chối` tự vào danh sách không nhận tin.
- **Nhật ký:** mọi tin gửi/nhận và lỗi.

## Cấu trúc

```
src/server.js     Express API + Basic auth + SSE
src/accounts.js   Đăng nhập QR, session, listener tin đến, đồng bộ danh bạ
src/autopilot.js  Chọn khách, ghép tin + ảnh, lịch gửi, tổng kết ngày
src/direct.js     Gửi 1 khách (giới hạn/ngày, chặn trùng, kết bạn kèm lời nhắn)
src/inbox.js      Hộp thư
src/db.js         Schema SQLite
src/crypto.js     Mã hoá session
public/           Dashboard (HTML/JS thuần)
```

## Triển khai lên server

Chạy sau reverse proxy có HTTPS (Caddy/Nginx) vì Basic auth gửi mật khẩu mỗi request. Dùng `pm2` hoặc systemd để tự khởi động lại.
