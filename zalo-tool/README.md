# Zalo Tool (nội bộ)

Quản lý nhiều tài khoản Zalo cá nhân và chạy kịch bản gửi tin tự động cho **bạn bè / khách đã có quan hệ**.

> Dùng thư viện không chính thức [`zca-js`](https://github.com/RFS-ADRENO/zca-js) (API Zalo Web). Tự động hoá nick cá nhân trái điều khoản Zalo — nick có thể bị hạn chế/khoá nếu gửi dồn dập. Giữ giới hạn tin/ngày thấp và chỉ nhắn người đã đồng ý nhận tin (Nghị định 91/2020).

## Chạy

```bash
npm install
cp .env.example .env   # đặt APP_PASSWORD
npm start              # http://localhost:3000 (đăng nhập: APP_USER / APP_PASSWORD)
```

Yêu cầu Node.js ≥ 22.13 (dùng SQLite có sẵn của Node). Dữ liệu nằm trong `data/` (DB + khoá mã hoá session) — **backup thư mục này**, mất `data/secret.key` thì phải quét QR lại toàn bộ nick.

## Tính năng

- **Tài khoản:** thêm nick bằng quét QR, session lưu mã hoá AES-256-GCM, tự kết nối lại khi khởi động server, giới hạn tin/ngày theo nick, trạng thái realtime (online / hết phiên / đang mở Zalo Web nơi khác).
  - Lưu ý: mỗi nick chỉ giữ được 1 kết nối Zalo Web. Mở `chat.zalo.me` bằng nick đó ở nơi khác sẽ đá tool ra.
- **Danh bạ:** đồng bộ bạn bè + nhãn (label) từ Zalo, tìm kiếm, bật/tắt cho phép nhận tin từng người.
- **Kịch bản gửi tin:**
  - Nhiều bước (tin đầu + follow-up sau X giờ).
  - Biến `{ten}`, `{ten_day_du}`, `{ten_zalo}` và spin `{a|b|c}`.
  - Lọc người nhận theo nhãn / giới tính.
  - Delay ngẫu nhiên giữa 2 tin của cùng một nick, chỉ gửi trong khung giờ cho phép, hẹn giờ bắt đầu.
  - Tự dừng follow-up khi khách trả lời.
  - Khách nhắn `STOP` / `hủy` / `từ chối` sẽ bị đưa vào danh sách không nhận tin.
- **Kết bạn theo SĐT:**
  - Tải lên Excel/CSV hoặc dán danh sách; tool tự nhận cột SĐT / Tên và chuẩn hoá số (kể cả số bị Excel làm mất số 0).
  - Chiến dịch kết bạn chia đều danh sách cho nhiều nick, kèm lời nhắn có `{ten}` và spin.
  - Có delay ngẫu nhiên, khung giờ chạy và giới hạn lượt/ngày theo nick (mặc định 20).
  - Bỏ qua số đã là bạn, đánh dấu số không dùng Zalo.
  - Khi khách đồng ý, họ được thêm vào Danh bạ với nhãn `DS: <tên danh sách>` để nhắm trong Kịch bản gửi tin.
- **Nhật ký:** mọi tin gửi/nhận và lỗi.

## Cấu trúc

```
src/server.js     Express API + Basic auth + SSE
src/accounts.js   Đăng nhập QR, session, listener tin đến, đồng bộ danh bạ
src/campaigns.js  Tạo chiến dịch, render template, worker gửi tin (tick 5s)
src/db.js         Schema SQLite
src/crypto.js     Mã hoá session
public/           Dashboard (HTML/JS thuần)
```

## Triển khai lên server

Chạy sau reverse proxy có HTTPS (Caddy/Nginx) vì Basic auth gửi mật khẩu mỗi request. Dùng `pm2` hoặc systemd để tự khởi động lại.
