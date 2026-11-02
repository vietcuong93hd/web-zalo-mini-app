# PHÂN VIỆC CLAUDE – GPT (anh Cường duyệt 27/10/2026)

Mục tiêu gốc của anh: agent **tự tìm khách, tự soạn tin, anh chỉ duyệt**, tạo doanh thu thật (bán gói Báo cáo 299k, Audit Pro 3tr, Khởi tạo OA 2tr, Tư vấn Mini App 5tr, bàn giao deal lớn CNV CDP).
Nguyên tắc chia việc: **Claude đắt và sắp hết quota → chỉ làm việc bắt buộc phải có trình duyệt Facebook. Mọi việc nghĩ, viết, gửi Zalo, code → GPT.**

## 1. Ai làm gì

| Việc | GPT (Codex, chạy local trong repo) | Claude (agent máy 24/24) | Anh Cường |
|---|---|---|---|
| Đọc `brief` / `state`, xếp việc | ✅ mỗi lượt | ✅ chỉ đầu lượt Facebook | |
| Gửi tin Zalo **đã duyệt** qua zalo-tool (`send-one.js`) | ✅ | ❌ | |
| Lead website (audit, đặt dịch vụ) → soạn tin chăm sóc | ✅ | ❌ | |
| Danh sách khách CNV (Odoo): research web công khai + soạn tin mở đầu + gửi sau duyệt | ✅ (anh cho phép GPT đọc cả SĐT) | ❌ | |
| Tìm khách trên Facebook (search từ khoá toàn FB, group, fanpage) | ❌ | ✅ | |
| Đăng bài Fanpage / comment / xin vào group (đã duyệt) | ❌ | ✅ | |
| Soạn bài Fanpage 1 bài/ngày + chọn ảnh | ✅ | ❌ | |
| Blog SEO / sửa website / zalo-tool / admin | ✅ (commit riêng, báo anh) | ❌ | |
| Follow-up +2 ngày, dừng khi khách trả lời | ✅ soạn thẻ | ✅ chỉ gửi nếu kênh Facebook | |
| Phân tích tuần (thứ 2): phễu, tin nào được trả lời, sửa kịch bản | ✅ đề xuất | ❌ | duyệt |
| Duyệt thẻ, trực hộp thư (tab **Hộp thư** zalo-tool + Fanpage), ghi "khách đã trả lời" vào thẻ | | | ✅ |

## 2. Lịch chạy

| Giờ | Ai | Nội dung lượt |
|---|---|---|
| 08:30 | GPT | brief → gửi thẻ Zalo đã duyệt → lead web → 5 khách Odoo (research + thẻ) |
| 10:00 | **Claude** | Facebook: 1 vòng search từ khoá (F&B → Bán lẻ → Sản xuất → Nha khoa → Giáo dục) + gửi comment/bài đã duyệt |
| 14:00 | GPT | gửi thẻ đã duyệt → research lead Facebook Claude để lại → 5 khách Odoo → soạn bài Fanpage ngày mai |
| 16:00 | **Claude** | Facebook vòng 2 + đăng bài Fanpage đã duyệt |
| 20:30 | GPT | gửi thẻ còn lại (trước 21h) → báo cáo ngày (thẻ riêng tư) |

Claude giảm từ **7 lượt → 2 lượt/ngày** (ước tiết kiệm ~70% token). Mỗi lượt Claude tối đa ~30 phút, xong việc là dừng, không làm thêm việc của GPT.

## 3. Bàn giao giữa hai bên (không tạo thẻ trùng)

- **Claude → GPT:** lead tìm được trên Facebook ghi 1 dòng vào `agent/private/hang-doi/fb-YYYY-MM-DD.md`: link, tên trang/người, ngành, tín hiệu nhu cầu, ngày thấy. Claude **không** research sâu, **không** soạn tin dài.
- **GPT:** lượt sau đọc hàng đợi → research công khai → chấm điểm `PHEU.md` → soạn tin theo `KICH-BAN-TUONG-TAC.md` → `approval-add`. Kênh `facebook` thì để Claude gửi; kênh `zalo` thì GPT tự gửi sau khi anh duyệt.
- **Chống trùng:** trước khi `approval-add`, tìm trong `approvals` cùng mã OD-… / cùng link; đã có thẻ (kể cả failed) thì không tạo mới.
- **Khoá:** `agent/private/dang-chay.lock` ghi `claude HH:MM` hoặc `gpt HH:MM`. Khoá dưới 60 phút của bên kia → chỉ làm việc không đụng tài khoản (research, soạn), không gửi.

## 4. Luật chung (giữ nguyên, cả hai bên)

- Mọi tin / comment / bài gửi ra ngoài **phải qua anh duyệt**. Ngoại lệ duy nhất: xin vào group (Claude).
- Danh sách Odoo bảo mật: không lên nhật ký công khai, không lên git, SĐT chỉ nằm trong CSV, chỗ khác che `09xx xxx 123`.
- Zalo: tối đa **50 tin/ngày** (nâng 29/10/2026), 8h–21h (zalo-tool tự chặn). **Không mở `chat.zalo.me`** (Zalo Web sẽ đá tool ra).
- Không đọc / trả lời hộp thư khách. Anh tự trực.
- GPT sửa code: commit riêng từng việc, ghi rõ trong commit, báo anh trước khi push file web (`app.py`, `*.html`).

## 5. Chỉ tiêu ngày (đo bằng kết quả thật)

- 30–50 tin Zalo **đã gửi thật**. 5–10 lead Facebook mới. 1 bài Fanpage. Blog theo `content/calendar.json`.
- Tuần: số khách trả lời, số cuộc hẹn gọi, số đơn đã trả tiền. Không lấy số khách tìm được thay cho doanh thu.

## 6. Thư mục làm việc

- Lượt vận hành của **cả hai** (gửi, research, thẻ duyệt) chạy trong `C:\Users\Admin\Desktop\zalominiapp-agent` — chung `agent/private/` (CSV Odoo, ảnh, hàng đợi, khoá, sổ phễu).
- Việc sửa code / blog của GPT làm trong repo chính `Desktop\web zalo mini app`, commit + push, rồi `git pull` ở thư mục agent.

## 7. Lời nhắc cho lịch GPT (dán vào Codex, 08:30 / 14:00 / 20:30)

> Làm việc trong `C:\Users\Admin\Desktop\zalominiapp-agent`. `git pull`. Đọc `agent/LUAT.md`, `agent/PHAN-VIEC-CLAUDE-GPT.md`, `agent/LUOT-CHAY.md` rồi chạy một lượt theo vai **GPT**. Không mở Facebook, không mở chat.zalo.me, không đọc hộp thư khách. Mọi tin gửi khách phải là thẻ anh Cường đã duyệt, gửi nguyên văn bằng `node C:/Users/Admin/Desktop/zalo-tool/scripts/send-one.js`. Lượt 20:30 thêm báo cáo ngày (thẻ riêng tư). Không sửa file code trong lượt vận hành. Báo bàn làm việc và nhận việc được giao theo mục "Văn phòng AI" trong `LUOT-CHAY.md`.

## 8. Việc cần làm để chạy plan

1. Commit các thay đổi GPT đang để local (brief, admin chép tin, API chặn failed→sent) sau khi anh xem.
2. Cho GPT biết zalo-tool: lệnh gửi, giới hạn, tab Hộp thư (`KE-HOACH-SAN-KHACH.md` mục 7 đã cập nhật).
3. Đổi lịch task Claude `ai-sales-agent` sang `0 10,16 * * *`, chỉ làm phần Facebook.
4. Đặt lịch GPT 08:30 / 14:00 / 20:30 (anh cài trong Codex, mình soạn sẵn lời nhắc).
5. Tạo `agent/private/hang-doi/`.
