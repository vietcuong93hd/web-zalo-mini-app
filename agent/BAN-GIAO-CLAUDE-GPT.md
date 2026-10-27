# Tiếp nối Claude / GPT — 27/10/2026

Mục tiêu anh Cường: agent chủ động, chọn đúng khách, rút ngắn thời gian tiếp cận và tạo doanh thu thật.

## Dùng chung một trạng thái

- Đọc LUAT.md và LUOT-CHAY.md, chạy `python agent/agent_cli.py brief`, sau đó `state` để xem chi tiết. Lệnh brief chỉ đọc và xếp việc, không tự gửi tin hay gọi mô hình.
- Cùng dùng mã task/approval trên website. Không tạo thẻ trùng khi chuyển từ Claude sang GPT.
- Chỉ một phiên vận hành tài khoản ở một thời điểm; giữ quy tắc khoá trình duyệt hiện có. Phiên sửa code không tự nhận là đang trực khách.
- Không đọc hộp thư khách; anh Cường vẫn tự trực theo chỉ đạo hiện hành. Không đánh dấu đã gửi nếu chưa có bằng chứng gửi thành công.

## Điểm nghẽn đã xác minh

API lúc khoảng 11:52 ngày 27/10: 2 thẻ tiếp cận đã duyệt (#16, #17), 7 thẻ gửi lỗi (#5, #6, #7, #9, #10, #11, #14). Các thẻ thông báo nội bộ approved không phải tin khách hàng sẵn sàng gửi. Đây là ảnh chụp tại thời điểm kiểm tra; luôn đọc lại API trước hành động.

Nhật ký các lượt trước báo bị chặn thao tác gửi. Không coi việc sửa giao diện là đã giải quyết quyền gửi của công cụ. Không thử cách khác để vượt chặn; bàn giao anh gửi hoặc xử lý quyền theo đúng công cụ.

## Tiêu chí cho lượt tìm khách tiếp theo

1. Kiểm tra lead chủ động hỏi mua/đặt dịch vụ trước; loại dữ liệu thử và khách đã có thẻ.
2. Mỗi nhận định có nguồn công khai và ngày kiểm tra. Phân biệt sự thật với giả thuyết; chưa thấy menu/ZNS/OA không đồng nghĩa doanh nghiệp không có.
3. Khách không đạt điểm theo PHEU.md thì theo dõi, không ép đủ điểm. Ghi rõ vì sao phù hợp, bước tiếp theo và một câu hỏi dễ trả lời.
4. Tin mở đầu theo KICH-BAN-TUONG-TAC.md: một chi tiết đã xác minh, một ý, một câu hỏi; không link/giá/ảnh. Không hứa kết quả chưa có số thật.
5. Khi đã có lỗi gửi chưa xử lý, gom điểm nghẽn một lần, tránh tiếp tục dồn hàng chờ vô hạn.

## Phần đã triển khai local

- CLI brief: ưu tiên tin duyệt, tin lỗi, lead website rồi research.
- Admin: chép nội dung đã duyệt, xác nhận đã gửi tay, đưa thẻ lỗi về chờ sửa/duyệt lại.
- API: không cho chuyển trực tiếp thẻ failed thành sent; phải duyệt lại.
- Thanh toán: tách tên người mua và tên chủ tài khoản, hiện lại nút báo chuyển khoản khi mở đơn mới.

## Phần còn cần xây tiếp

- Hồ sơ lead có bằng chứng, bước bán hàng, lần liên hệ và việc tiếp theo; liên kết approval với lead thay vì chỉ ghi text.
- Ghi nhận phản hồi/hẹn gọi nhanh cho anh Cường, không tự đọc hộp thư khi chưa đổi chỉ đạo.
- Nhắc follow-up dựa trên lần gửi thành công; dừng khi có phản hồi/từ chối; tránh tạo trùng giữa hai mô hình.
- Đo thời gian từ tìm thấy → duyệt → gửi → phản hồi → hẹn → thanh toán. So sánh cách mở lời bằng kết quả thật.

Các thay đổi local chưa deploy. Chưa thiết lập tự động chuyển mô hình khi hết quota và chưa thay đổi lịch chạy Claude.
