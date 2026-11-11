# QUY TRÌNH CHUẨN CHO TOÀN SITE zalominiapp.com

Áp dụng cho mọi việc sửa web: trang, API, blog, admin, SEO. Cách chia vai mượn từ MetaGPT (`FoundationAgents/MetaGPT`): mỗi vai làm một việc và đưa văn bản cho vai sau. Không cài MetaGPT, không cần khoá API.

## 1. Năm vai (đã tạo thành agent trong `.claude/agents/`)

| # | Agent | Việc | Quyền |
|---|---|---|---|
| 1 | `sp-nghien-cuu` | Xem đối thủ, từ khoá, nhu cầu khách | Đọc, tìm web |
| 2 | `sp-yeu-cau` | Mục tiêu, khách, nút chính, **KHÔNG làm gì** | Đọc |
| 3 | `sp-thiet-ke` | File nào, route nào, bảng nào; việc nào dễ đụng việc dở | Đọc |
| 4 | `sp-lam` | Viết code đúng thiết kế | Sửa file, không commit/push |
| 5 | `sp-kiem-tra` | Chạy `check_site.py`, thử luồng chính, rà diff | Đọc, chạy lệnh |

Việc nhỏ (sửa chữ, một dòng) có thể bỏ bước 1–3, nhưng **bước 5 luôn phải chạy**.

## 2. Bản đồ site

| Trang | File | Ghi chú rủi ro |
|---|---|---|
| Trang chủ | `index.html` | SEO, Schema.org; nút sang hệ thống đơn CNV |
| Blog | `blog.html`, `blog-post.html`, `content/posts/` | Đi theo `content/EDITORIAL.md` và `calendar.json`; chạy `python test_public_seo.py` và `python check_site.py` |
| Audit | `audit.html`, `audit-report.html` | Dữ liệu ngành lặp ở 3 file (xem mục 4) |
| Case study | `casestudy.html` (render qua bài blog) | Không bịa case |
| AI nhật ký | `ai-nhat-ky.html`, `pet-room.js/css` | Không có dữ liệu khách |
| Admin | `admin.html` | Lẫn việc dở của GPT; staging chọn lọc |
| API + DB | `app.py` | SQL dùng `?`; đóng kết nối; auth theo decorator |
| Agent bán hàng | `agent/`, `agent_crm.py` | Dữ liệu riêng nằm ở `agent/private/`, không vào git |

## 3. Luồng một thay đổi

1. **Thẻ việc** theo mẫu ở mục 6 (bước 1–3 ghi vào thẻ).
2. **Làm** (`sp-lam`) trên file đã thiết kế, diff nhỏ.
3. **Kiểm** (`sp-kiem-tra`): `python check_site.py`, mở trang liên quan trên local, không lỗi console, đối chiếu mục "KHÔNG làm".
4. **Commit chọn lọc**: chỉ file/phần của việc này. Nếu file có thay đổi chưa commit của người khác (thường là GPT trong `app.py`, `admin.html`), stage bản `HEAD` + đúng phần sửa, không `git add` cả file.
5. **Đẩy**: `git pull --rebase --autostash` rồi `git push`. Railway tự deploy.
6. **Xác nhận live** trên `https://www.zalominiapp.com` (tên miền không có www hiện chưa phân giải, xem mục 7).
7. Báo anh Cường: đã đổi gì, chưa kiểm gì, cần anh quyết gì.

Báo anh trước khi đẩy nếu việc chạm: giá, nội dung pháp lý/cam kết, xoá dữ liệu, đăng nhập/quyền, thông tin liên hệ.

## 4. Quy tắc dữ liệu

- **Thêm một ngành mới** phải sửa đủ: `audit.html` (option, `IND_LABELS`, 4 bảng số liệu), `audit-report.html` (`IND_LABELS`, `ROADMAPS`, `PACKAGES`), `admin.html` (`AUDIT_IND`, `indLabels`), danh sách `_AUDIT_INDUSTRIES` trong `app.py`. `check_site.py` đối chiếu các nơi này.
- Gói và giá: chỉ dùng lại dòng giá đã có hoặc bảng giá gốc CNV. Không tự ghi %, ROI hay thời gian hoàn vốn khi chưa có số liệu thật.
- Dữ liệu công khai từ client (form audit, lead) phải được kiểm độ dài, kiểu, danh sách cho phép ở server.
- Bí mật (token, mật khẩu, SĐT khách Odoo) không vào git, không vào trang công khai, không in ra chat.

## 5. Quy tắc nội dung

- Tiếng Việt, `lang="vi"`. Mini App dùng ngay trên Zalo, không viết "khách tải app".
- Không bịa số liệu, case study, đánh giá, khách hàng. Chưa có case thật thì dùng ví dụ ghi rõ "minh hoạ" hoặc bỏ.
- Không để số điện thoại hay đường dẫn giả trong trang công khai.

## 6. Mẫu thẻ việc

```
# Việc: <tên>
## 1. Nghiên cứu
## 2. Yêu cầu   Mục tiêu / Khách / Nút chính / KHÔNG làm
## 3. Thiết kế  File → thay đổi / Chỗ dễ đụng việc dở
## 4. Làm       Commit
## 5. Kiểm tra  [ ] check_site.py  [ ] local  [ ] console  [ ] luồng chính  [ ] đúng "KHÔNG làm"  [ ] live
```

## 7. Việc tồn đọng đã biết (cập nhật 30/10/2026)

- (Đã xử lý 30/10) hotline trong audit-report.html đổi sang số thật.
- `admin.html` `AUDIT_IND` thiếu Y tế, Sản xuất, Ngành khác: rơi về kịch bản F&B. Sửa khi GPT commit xong phần admin.
- Case study và số liệu trong `audit.html`: anh Cường quyết GIỮ nguyên (30/10/2026). Không thêm case hay số mới khi chưa có nguồn thật.
- `zalominiapp.com` (không www) không có bản ghi DNS A: anh sửa ở Mắt Bão.
- Đổi `SECRET_KEY` / `ADMIN_PASSWORD` mặc định trên Railway nếu chưa đặt.
