# Hồ sơ khách và việc ưu tiên

Sau khi triển khai bản cập nhật website, admin → AI Agent → **Khách & việc tiếp theo**.

## Cho anh Cường

- Tạo hồ sơ theo mã ổn định (OD-…, website-audit-…, tên miền), ghi nguồn, nhu cầu, bằng chứng và bước tiếp theo. Không nhập SĐT CNV vào web; số đầy đủ chỉ nằm trong CSV riêng tư.
- Gắn đúng thẻ tin nhắn/bình luận cũ vào hồ sơ; kiểm tra người nhận trước khi gắn. Một thẻ chỉ gắn một khách.
- Ghi phản hồi bằng nút **Đã trả lời / Quan tâm / Hẹn gọi / Từ chối / Đã mua**. Việc này dừng các thẻ chưa gửi cũ để tránh gửi nội dung không còn phù hợp. Tin tiếp theo phải được soạn và duyệt mới.
- **Đã mua** là ghi nhận bán hàng, không ghi sổ tiền hay mở khoá báo cáo. Vẫn đối soát thanh toán như trước.
- Khách từ chối được dừng liên hệ; không có thao tác mở lại tự động.
- Nút **Lưu nghiên cứu & bước tiếp theo** cập nhật hồ sơ mà không đổi trạng thái phản hồi.

## Cho GPT / Claude

Chỉ dùng sau deploy; các API dưới đây riêng tư, cần token agent hoặc phiên admin.

```text
python agent/agent_cli.py customers
python agent/agent_cli.py customer-add OD-123 "Tên doanh nghiệp" --source cnv --intent exploring --evidence-file agent/private/research.txt --next-action "Xác minh nhu cầu"
python agent/agent_cli.py customer-update 1 --evidence-file agent/private/research.txt --next-action "Soạn đề xuất để anh duyệt"
python agent/agent_cli.py customer-link 1 16
python agent/agent_cli.py approval-add --customer-id 1 --channel zalo --name "OD-123 · Tên doanh nghiệp" --content-file agent/private/tin-gui.txt
python agent/agent_cli.py brief
```

Tạo lại cùng mã trả về hồ sơ hiện có, không ghi đè nghiên cứu. Dùng customer-update để bổ sung bằng chứng. approval-add có customer-id ngăn thêm thẻ khi đã có thẻ pending/approved/failed của khách; xử lý thẻ cũ trước.

brief đọc hàng việc từ state.crm.work_queue: phản hồi/hẹn gọi → khách đang hỏi mua → tin đã duyệt → lỗi gửi → follow-up đến hạn → nghiên cứu lạnh. Không tự gửi chỉ vì có việc trong hàng đợi: đọc lại thẻ, trạng thái hồ sơ, admin_note, khoá tài khoản và giới hạn kênh trước khi gửi. Các tin đã duyệt mới sau phản hồi vẫn có thể được xử lý.

Follow-up chỉ là **việc soạn thẻ**, không tự gửi: sau 2 ngày từ lần gửi thành công, dưới 2 lần chạm, chưa ghi nhận phản hồi. Từ ngày thứ 5 dừng chủ động. Thẻ cũ chưa gắn hồ sơ vẫn hiện để xử lý; hệ thống không tự suy đoán chủ sở hữu và không nhập dữ liệu thử của website thành khách thật.

Hiện chưa đồng bộ hộp thư, chưa tự chuyển mô hình hoặc tạo lịch chạy, chưa tự nhập CSV/lead website. Hai agent dùng chung hồ sơ qua API; anh vẫn trực hộp thư. Các quy tắc LUAT.md và phân vai giữ nguyên.
