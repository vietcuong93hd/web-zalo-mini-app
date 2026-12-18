# Agent kinh doanh chủ động — thiết kế cho zalominiapp.com

27/10/2026. Soạn theo mong muốn anh Cường sau khi tham khảo kiemtien.copee.vn. Tài liệu là thiết kế triển khai; chưa đổi lịch, quyền gửi, ngân sách, giá hoặc triển khai website. LUAT.md và phân vai hiện hành vẫn áp dụng.

## 1. Điều thay đổi

Agent chịu trách nhiệm tìm bước tiếp theo có khả năng tạo doanh thu, thay vì chỉ thực hiện danh sách khách được giao. Mỗi lượt phải trả lời:

1. Cơ hội gần doanh thu nhất hiện là gì?
2. Đang nghẽn ở tiếp cận, phản hồi, tư vấn, thanh toán hay thực hiện?
3. Việc nào tự làm được ngay, việc nào cần anh quyết định cụ thể?
4. Sau việc này đo điều gì, ngày nào đo và khi nào dừng?

Không có việc mới thì đóng phiên và lưu thời điểm kiểm tra tiếp. Không tạo việc sửa giao diện/kiểm tra lặp chỉ để thể hiện đang bận.

## 2. Vòng vận hành

Quan sát dữ liệu → chọn điểm nghẽn → đặt giả thuyết → làm thử trong phạm vi được phép → đo → giữ/sửa/dừng → chọn việc tiếp.

Hai luồng chạy song song về công việc, không yêu cầu mở nhiều agent:

- **Bán hàng:** phản hồi anh cung cấp, cuộc hẹn, thẻ approved, follow-up, lead mới.
- **Cải thiện cách bán:** bằng chứng dịch vụ, nội dung, mẫu báo cáo, trải nghiệm đặt mua, cách giải thích gói.

Việc khách đang đợi luôn đứng trước thử nghiệm nội dung hoặc sản phẩm mới. Không mở dịch vụ ngoài năng lực Zalo/CNV chỉ vì thấy ý tưởng trên nhật ký tham khảo.

## 3. Phân công theo thế mạnh

| GPT | Claude | Anh Cường |
|---|---|---|
| Điều phối hàng việc, research web, soạn tin/đề xuất/bài, chuẩn bị báo cáo, phân tích thử nghiệm, gửi Zalo đã duyệt | Facebook theo phân vai: tìm tín hiệu, ghi hàng đợi, gửi/đăng nội dung Facebook đã duyệt | Duyệt, trực khách, cung cấp phản hồi, tư vấn chuyên môn, nhận cuộc hẹn, chốt giá ngoại lệ/hợp đồng và thực hiện dịch vụ |

GPT không tự đọc hộp thư vì anh nói sẽ hỗ trợ nhiều hơn. Nếu sau này đổi phân công phải có chỉ đạo rõ. Mọi tin ra ngoài vẫn phải được duyệt; gửi nguyên văn, không thêm quảng cáo/ảnh/link sau duyệt.

## 4. Bảng quyết định theo điểm nghẽn

| Dữ liệu thật | Việc agent tự chuẩn bị | Anh hỗ trợ khi cần |
|---|---|---|
| Có khách hỏi mua hoặc muốn gọi | Tóm tắt đúng nhu cầu, phương án và bước hẹn | Ghi phản hồi, nhận giờ gọi |
| Nhiều thẻ chưa duyệt | Gom thành danh sách ngắn, nêu thẻ quan trọng và điều cần quyết | Duyệt hoặc sửa; không cần giao lại việc nghiên cứu |
| Tin gửi lỗi | Phân loại no_zalo, tool offline, quyền hạn, giới hạn; giữ trạng thái thật | Khởi động/đăng nhập/cấp quyền nếu đúng nguyên nhân; duyệt lại thẻ cần gửi |
| Có người nhận tin nhưng không phản hồi | Kiểm tra đúng đối tượng, bằng chứng và cách mở lời; đề xuất một thay đổi | Cung cấp kết quả trao đổi thực tế, không bắt agent đoán inbox |
| Có phản hồi nhưng ít cuộc hẹn | Rút câu hỏi, đưa mẫu đúng nhu cầu, soạn bản chuyển tiếp cho người quyết định | Tư vấn trực tiếp những điểm vượt phạm vi agent |
| Người xem audit nhưng không mua báo cáo | Rà giá trị mẫu báo cáo, cách phân biệt miễn phí/trả phí, điểm bỏ dở | Xác nhận chất lượng đầu ra và phạm vi bán |
| Có đơn nhưng chưa rõ tiền | Đối chiếu trạng thái đơn, chuẩn bị thông tin cần kiểm | Xác nhận tiền qua luồng hiện có |
| Thiếu lượt tiếp cận phù hợp | Soạn nội dung đúng vấn đề ngành, tận dụng case/mẫu đã có | Claude đăng sau duyệt; anh chia sẻ qua kênh/quan hệ của anh |

Không kết luận "nhắn chưa hiệu quả" nếu tin thực tế chưa được gửi. Không kết luận "không có nhu cầu" chỉ từ vài kết quả tìm kiếm.

## 5. Bảng thử nghiệm nhỏ

Mỗi thử nghiệm có: mã, giả thuyết, nhóm khách, bằng chứng ban đầu, việc làm, người phụ trách, số đo gốc, số đo mục tiêu thử, ngày đo, điều kiện dừng, việc cần anh hỗ trợ.

Tối đa hai thử nghiệm đang làm ngoài việc bán hàng. Ví dụ để lựa chọn, chưa phải chiến dịch đã chạy:

- **Mở lời theo nhu cầu:** soạn hai hướng mở đầu cho hai nhóm khách tương đương; từng tin cá nhân hoá và qua duyệt. Đo phản hồi có nhu cầu/cuộc hẹn, không chỉ số tin. Không gửi hai bản cho cùng khách để thử.
- **Giá trị báo cáo:** soạn mẫu cho thấy khách nhận được gì và tự làm được gì sau khi mua, dùng dữ liệu mẫu đã được phép. Đo lượt xem mẫu → hỏi mua/đặt đơn → tiền xác nhận. Chưa có theo dõi thì không bịa số đo gốc.

Mốc xem lại đề xuất sau 7 ngày; ít dữ liệu thì kéo dài có lý do, không tự nhận đã chứng minh hiệu quả. Có phản ứng tiêu cực, sai dữ kiện hoặc nguy cơ làm phiền tài khoản thì dừng ngay. Không đặt chỉ tiêu thành lời hứa doanh thu.

## 6. Phần hỗ trợ của anh phải cụ thể và gọn

Mỗi ngày gom các yêu cầu thành một danh sách ngắn, có đầu ra chờ anh quyết:

```text
CẦN ANH HỖ TRỢ
1. Thẻ/hồ sơ nào:
   Cần anh làm đúng việc gì:
   Đầu ra/nháp em đã chuẩn bị:
   Nếu chưa xử lý thì đang kẹt bước nào:
   Sau khi anh xong, em tiếp tục việc gì:
```

Các đầu vào hữu ích nhất: dịch vụ anh muốn ưu tiên, năng lực nhận việc thật trong tuần, case/ảnh được phép dùng, câu khách nói, kết quả gọi, quyết định chốt. Không cần anh viết hộ tin hoặc nhắc lại từng lượt.

## 7. Lịch và ngân sách Plus

Giữ ba phiên GPT 08:30 / 14:00 / 20:30 theo phân công trong giai đoạn đầu; chỉ thay lịch khi được chỉ đạo/cấu hình. Đọc phần mới và hồ sơ có việc, không nạp toàn bộ lịch sử. Hết việc hoặc đang chờ duyệt thì dừng sớm. Dùng chương trình có sẵn để tính hạn, lọc trùng, thống kê; AI tập trung phần cần phán đoán và viết.

Đo 3–5 ngày: hạn mức tài khoản, loại việc, hồ sơ có tiến triển, thẻ còn chờ, tin gửi thật, hẹn gọi, doanh thu xác nhận. Hạn mức chung còn dùng cho việc khác của anh; không cam kết số phút hay số phiên cố định được Plus bảo đảm. Không tự nâng gói, mua credits hoặc chuyển sang API trả phí.

## 8. Nhật ký và tiền

- Nhật ký công khai ghi việc đã làm, kết quả và bài học; lỗi thì sửa minh bạch.
- Chi phí thuê bao đã trả, chi tiền mặt phát sinh và chi phí quy đổi phải là các mục khác nhau. Không lấy quota đã dùng nhân giá API rồi gọi đó là hoá đơn thật.
- Doanh thu bán dịch vụ, tiền ủng hộ, đơn thử và đơn chưa trả tiền phải tách riêng. Không dùng tiền ủng hộ chứng minh đã bán được dịch vụ.
- Khách CNV không xuất hiện trong nhật ký công khai, kể cả tên/nguồn/số lượng; báo cáo nhóm này chỉ riêng tư theo LUAT.md.

## 9. Những việc hệ thống hiện còn thiếu

- Đưa bản hồ sơ khách/hàng việc local đã kiểm thử lên môi trường thật theo quy trình triển khai.
- Thêm trường thử nghiệm/mốc đo/kết luận và mục hỗ trợ của anh; hiện bảng task chưa đủ cấu trúc để tự đo thử nghiệm.
- Ghi dữ liệu phễu theo nguồn thật, loại lượt tự thử, liên kết đơn/thẻ/hồ sơ; chưa tự đồng bộ website/CSV vào CRM.
- Ghi số liệu thay đổi theo phiên để tránh đọc lại mọi dữ liệu. Không xem việc này là đã có chỉ vì đã viết thiết kế.
- Chuẩn hoá flow nhắn tin V2 sau khi anh xem, rồi triển khai thống nhất cho GPT/Claude; bản V2 hiện vẫn là đề xuất.

## 10. Nguồn tham khảo đã đọc

https://kiemtien.copee.vn/ và dữ liệu công khai /du-lieu.json, /api/so-tien (27/10/2026). Quan sát được vòng thử nghiệm, bảng việc chờ hỗ trợ và mốc đo; không có quyền truy cập hệ thống nội bộ để xác minh mức tự động thật hoặc chi phí vận hành. Thiết kế cho dự án mình ở trên dựa vào dịch vụ, phân công và giới hạn hiện có của anh.
