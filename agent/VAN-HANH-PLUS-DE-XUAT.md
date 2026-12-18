# Quản lý phiên GPT trong ngân sách Plus — đề xuất

27/10/2026. Đây là cấu hình vận hành đề xuất, chưa tạo/sửa automation, chưa đổi mô hình hay quyền gửi, chưa áp dụng giới hạn mới thay LUAT.md.

## Mục tiêu

Ưu tiên cuộc trao đổi có cơ hội chốt và giữ đủ hạn mức cho việc đột xuất. Không dùng hết quota chỉ để tăng số lượt chạy. Không thể bảo đảm Plus chạy 24/24, một số phiên cố định hoặc số khách/ngày cố định.

## Ba phiên theo phân công hiện tại (giờ Việt Nam)

| Giờ | Công việc chính | Mức thử nghiệm ban đầu |
|---|---|---|
| 08:30 | Hồ sơ có phản hồi anh ghi nhận → thẻ Zalo approved → lead web mới | Một nhóm 3–5 hồ sơ; khoảng 15–25 phút nếu có việc |
| 14:00 | Lead Claude bàn giao → research phần còn thiếu → soạn đề xuất/bài Fanpage | Một nhóm 3–5 hồ sơ; khoảng 20–30 phút |
| 20:30 | Tin đã duyệt trong giờ cho phép → cập nhật hồ sơ → báo cáo riêng tư | Khoảng 10–15 phút; dừng gửi trước 21h |

Đây là ngân sách công việc, không phải số phút được gói Plus bảo đảm. Việc gửi có giãn cách phải tuân thủ luật; không nén thời gian để đủ số tin. Nếu không có việc mới hoặc thẻ đang kẹt duyệt, đóng lượt sớm. Không tạo thêm phiên kiểm tra inbox vì anh đang tự trực.

## Cách một phiên hoạt động

1. Đọc hướng dẫn cần thiết và kiểm tra thay đổi của quy tắc; không bỏ qua LUAT.md. Đọc brief, hồ sơ/việc đến hạn và kết quả từ lần trước; chỉ mở lịch sử chi tiết khi liên quan quyết định.
2. Kiểm tra khoá chung. Mỗi khách một mã, một bộ bằng chứng và một bước tiếp. Không nghiên cứu lại phần đã xác minh nếu chưa có lý do kiểm tra mới.
3. Ưu tiên: cuộc hẹn/phản hồi → khách hỏi mua → thẻ approved → lỗi gửi → follow-up đến hạn → lead mới. Gửi phải kiểm tra lại approved và trạng thái hồ sơ.
4. Nghiên cứu có điểm dừng: khoảng 5–10 phút/khách. Không đủ bằng chứng thì ghi phần thiếu và chuyển khách khác, không tìm mãi để đủ điểm.
5. Soạn theo flow, mỗi khách một tin riêng. Gom lượt duyệt để anh xem thuận tiện; không sao chép cùng tin cho nhiều người.
6. Lưu kết quả, mốc gửi, việc tiếp theo và điểm nghẽn. Báo cáo chỉ kết quả thật, không kể lại mọi thao tác.

## Giảm tiêu hao

- Phân loại dữ liệu CSV, lọc trùng, tính hạn follow-up, thống kê: dùng logic chương trình có sẵn; AI tập trung nghiên cứu, viết và xử lý tình huống.
- Sổ hồ sơ là bộ nhớ; không dán toàn bộ CSV, nhật ký hoặc lịch sử khách vào mỗi phiên.
- Tách phiên bán hàng khỏi phiên sửa code. Code/SEO chỉ làm khi có việc cụ thể, không mở rộng trong lượt vận hành.
- Dùng ảnh thư viện đã có, không tạo ảnh mới thường xuyên. Bài Fanpage làm sau việc gần doanh thu; có thể chuẩn bị nội dung theo lô để duyệt.
- Dùng chế độ tốc độ Standard. Việc đơn giản có thể dùng mô hình nhẹ hơn nếu anh chọn; việc khó dùng mô hình phù hợp. Chưa tự đổi cài đặt.
- Không mở thêm nhiều agent song song chỉ để tăng công suất; chúng cùng tiêu hao hạn mức tài khoản.

## Điều chỉnh theo hạn mức thật

Kiểm tra usage đầu ngày và trước phiên nặng, không poll liên tục. Các ngưỡng dưới đây là quy tắc đề xuất của đội, không phải chính sách OpenAI:

- Còn hơn 30% cả hai cửa sổ: xử lý kế hoạch ngày theo thứ tự ưu tiên.
- Một cửa sổ còn 15–30%: giảm nghiên cứu mới; giữ phản hồi khách, tin đã duyệt và báo cáo ngắn.
- Một cửa sổ còn dưới 15%: lưu bàn giao, dành phần còn lại cho cơ hội nóng; công việc khác chờ lần đặt lại hạn mức.
- Với tuần, cân đối thêm số ngày còn đến reset: còn nhiều % nhưng còn nhiều ngày vẫn giảm phiên nặng nếu tốc độ dùng vượt ngân sách ngày. Ngân sách ngày tham khảo = phần trăm còn lại trừ dự phòng, chia số ngày đến reset; không phải hạn mức cứng.
- Không mua credits, nâng gói hoặc tự chuyển sang API tính phí. Khi chạm giới hạn thì chờ reset theo tài khoản và tiếp nối từ hồ sơ.

## Đo trong 3–5 ngày trước khi tăng tải

Ghi thời điểm, % đã dùng trước/sau, loại việc, số hồ sơ xử lý mới, số tin gửi thật, thẻ chờ duyệt, lịch hẹn và tiền xác nhận. % là dùng chung tài khoản nên mức chênh có thể gồm việc khác của anh; không quy toàn bộ vào agent.

Tăng số hồ sơ mỗi phiên khi còn ngân sách và hàng duyệt không bị nghẽn. Giảm việc mới nếu anh không kịp duyệt hoặc chưa ghi nhận phản hồi. Không hứa 10–20 tin/ngày sẽ đạt hoặc đủ để có doanh thu.

## Điều kiện chạy tự động

Lịch tự động phải được cấu hình riêng. Với công cụ Zalo và dữ liệu local, phiên cần chạy trên máy có đúng thư mục, tool và quyền truy cập. Máy/app/tool phải sẵn sàng theo cơ chế lịch đang dùng; không mặc định đóng chat là agent vẫn trực 24/24. Trong bản đề xuất này chưa tạo lịch hoặc tiến trình nền.

## Nguồn chính thức để đối chiếu giới hạn

- https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual
- https://learn.chatgpt.com/docs/automations?surface=app

Tài liệu hiện tại nói hạn mức phụ thuộc mô hình, độ phức tạp, context và công cụ; số tin ước tính không phải cam kết. Kiểm tra dashboard tài khoản để biết hạn mức/reset thực tế.
