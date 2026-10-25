# Cài SePay để web tự xác nhận khi tiền về

> **Hiện tại (chưa cài SePay): chế độ xác nhận tay.** Khách quét QR → bấm "Tôi đã chuyển khoản xong" → admin → 🤖 AI Agent → Chờ duyệt hiện thẻ **ĐỐI SOÁT** → anh kiểm tra Techcombank → admin → 💳 Thanh toán → **Xác nhận tay**. Trang của khách tự mở báo cáo ngay khi anh bấm. Khách đã đóng trang thì bấm **💬 Copy link gửi khách** rồi gửi qua Zalo.
>
> Làm theo các bước dưới đây khi muốn chuyển sang tự động: chỉ cần đặt `SEPAY_API_KEY`, không phải sửa code.

Luồng: khách bấm mua trên `/audit` → web tạo **mã đơn** (dạng `CNVAB12CD`) và mã QR VietQR có sẵn số tiền + nội dung = mã đơn → khách quét QR chuyển khoản → tiền vào Techcombank → **SePay** thấy giao dịch, gọi về `https://www.zalominiapp.com/api/pay/sepay` → web khớp mã đơn, chuyển đơn sang "Đã nhận tiền":

- **Báo cáo 299k**: tự mở khoá, khách được chuyển tới `/audit-report?t=...`.
- **Audit Pro 3tr**: lead chuyển "Đã xác nhận CK", tạo thẻ **BÀN GIAO** trong admin → 🤖 AI Agent → Chờ duyệt để anh gọi chốt lịch. Khách đã mua báo cáo thì được trừ 299k.
- Cả hai: ghi vào sổ tiền agent (đã xác nhận) và một dòng nhật ký công khai trên `/ai-nhat-ky` (ẩn tên khách).

## 1. Đăng ký SePay (anh tự làm)
1. Vào https://sepay.vn → Đăng ký tài khoản.
2. **Ngân hàng → Thêm tài khoản** → chọn Techcombank, số TK `999591888888`. Làm theo hướng dẫn liên kết của SePay.
3. **Cấu hình công ty → Cấu hình chung → Mã thanh toán**: bật nhận diện mã, **tiền tố `CNV`**, độ dài phần sau **6 ký tự**, kiểu chữ + số. (Web vẫn tự tìm mã trong nội dung CK, cấu hình này giúp SePay hiển thị đúng.)

## 2. Tạo webhook
1. SePay → **Tích hợp WebHooks → Thêm webhook**:
   - Sự kiện: **Có tiền vào**
   - Tài khoản: Techcombank 999591888888
   - URL: `https://www.zalominiapp.com/api/pay/sepay`
   - Kiểu chứng thực: **API Key**
   - API Key: tạo một chuỗi bí mật, ví dụ chạy trên máy cá nhân:
     ```bash
     python -c "import secrets; print(secrets.token_urlsafe(32))"
     ```
2. Lưu.

## 3. Khai báo trên Railway
Railway → project → **Variables**:

| Biến | Giá trị |
|---|---|
| `SEPAY_API_KEY` | đúng chuỗi API Key vừa nhập ở SePay |
| `BANK_ID` | `TCB` (mặc định, không cần đặt nếu vẫn dùng Techcombank) |
| `BANK_ACCOUNT` | `999591888888` (mặc định) |
| `BANK_ACCOUNT_NAME` | `NGUYEN VIET CUONG` (mặc định) |

Chưa đặt `SEPAY_API_KEY` thì webhook từ chối mọi yêu cầu (an toàn), đơn sẽ nằm ở "Chờ tiền" để anh **Xác nhận tay**.

## 4. Thử
1. Làm bài kiểm tra trên `/audit` bằng SĐT của anh → bấm **Mở khoá báo cáo**.
2. Chuyển khoản thử đúng 299.000đ bằng QR.
3. Trong ~1 phút trang tự báo "Đã nhận tiền" và mở báo cáo.
4. Admin → **💳 Thanh toán**: đơn hiện "Đã nhận tiền". Admin → **🤖 AI Agent → Sổ tiền**: có dòng 299.000đ đã xác nhận.
5. SePay → Webhooks → lịch sử: trạng thái 200.

## Khi có sự cố
| Hiện tượng | Xử lý |
|---|---|
| Khách ghi sai/thiếu nội dung CK | Admin → Thanh toán → mục "Tiền vào chưa khớp đơn" → tìm đơn → **Xác nhận tay** |
| Khách chuyển thiếu tiền | Hiện "⚠️ Chuyển thiếu" ở mục đối soát; liên hệ khách chuyển bù rồi Xác nhận tay |
| SePay báo lỗi 401 | `SEPAY_API_KEY` trên Railway khác với API Key trong SePay |
| SePay báo lỗi 503 | Chưa đặt `SEPAY_API_KEY` trên Railway |
