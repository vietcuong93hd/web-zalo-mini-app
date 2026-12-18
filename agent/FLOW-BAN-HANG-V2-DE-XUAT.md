# Flow bán hàng V2 — đề xuất để anh Cường xem

Ngày soạn: 27/10/2026. Chưa thay thế kịch bản đã duyệt. Không tạo quyền gửi mới, không tự áp dụng giá/cam kết hoặc thay lịch chạy. Mọi nội dung gửi vẫn là thẻ approved nguyên văn. GPT không mở Facebook/chat.zalo.me và không đọc hộp thư. Anh ghi nhận hoặc cung cấp đoạn khách trả lời vào ghi chú riêng tư để agent soạn bước sau.

## 1. Đích của cuộc trò chuyện

Không ép mọi khách làm audit. Chọn bước ít trở ngại nhất theo điều khách muốn: nhận gợi ý, xem mẫu, hiểu phạm vi, đặt cuộc gọi, hoặc đặt dịch vụ. Mỗi tin một mục đích và một câu hỏi dễ trả lời. Không hỏi lại dữ kiện đã biết.

```mermaid
flowchart TD
  A[Khách mới / anh cung cấp phản hồi] --> B[Kiểm tra đúng người, nguồn, lịch sử, quyền liên hệ]
  B --> C{Khách đang muốn gì?}
  C -->|Chưa rõ nhu cầu| D[Mở lời cá nhân hoá, xin phép trao đổi]
  C -->|Hỏi giá / hỏi mẫu / muốn gọi| E[Trả lời đúng yêu cầu ngay]
  D --> F{Phản hồi do anh ghi nhận}
  F -->|Quan tâm| G[Hỏi một câu còn thiếu để xác định vấn đề]
  F -->|Im lặng| H[Một follow-up sau 2 ngày từ lần gửi thành công]
  H -->|Đến ngày 5 vẫn im| I[Dừng chủ động]
  F -->|Từ chối / sai người| J[Dừng, không tự tìm người khác để nhắn]
  E --> G
  G --> K[Tóm tắt nhu cầu để khách xác nhận]
  K --> L[Đưa gợi ý hoặc mẫu đúng tình huống]
  L --> M[Đề xuất một gói hoặc bàn giao anh gọi]
  M --> N{Quyết định}
  N -->|Đồng ý| O[Xác nhận phạm vi, giá được duyệt, cách bắt đầu]
  N -->|Còn vướng| P[Hỏi và xử lý đúng một trở ngại]
  N -->|Chưa đúng lúc| Q[Ghi thời điểm khách đồng ý nhắc lại]
  P --> M
  O --> R[Thanh toán được xác nhận qua hệ thống / anh]
  R --> S[Bàn giao thực hiện và hỏi thăm sau bàn giao]
```

## 2. Trước khi soạn: phiếu khách tối thiểu

- Mã khách; nguồn; đã liên hệ bằng kênh nào; thẻ cũ; lần gửi thành công gần nhất.
- Sự thật đã xác minh + URL + ngày. Thiếu thông tin ghi chưa rõ, không biến suy đoán thành điểm yếu.
- Nhu cầu khách tự nói và trích đoạn do anh cung cấp. Không suy diễn "đã trả lời" thành "đồng ý mua".
- Điều chưa biết có ảnh hưởng lựa chọn dịch vụ; chỉ hỏi phần đó.
- Mục đích tin này; mẫu/chứng cứ phù hợp; một bước tiếp theo.
- Khách từ chối/đã chặn/không có Zalo: dừng. Không đổi kênh để né từ chối.

## 3. Mở đầu theo nguồn

Các đoạn có ngoặc vuông là chỗ điền dữ kiện, không gửi nguyên mẫu khi còn ngoặc.

**Khách CNV:**
> Chào anh/chị, em là Cường bên CNV CDP. Trước đây anh/chị có đăng ký tìm hiểu giải pháp chăm sóc khách hàng bên CNV. Em thấy [chi tiết đã xác minh về doanh nghiệp]. Hiện bên mình còn muốn cải thiện việc [vấn đề phù hợp] không ạ?

Chỉ nhắc quan hệ cũ khi đúng người và có nguồn. Chức danh/đối tác dùng đúng thông tin anh đã xác nhận; không tự thêm danh xưng mới.

**Khách công khai, chưa có quan hệ:**
> Chào anh/chị, em hỗ trợ doanh nghiệp triển khai Zalo. Em thấy [chi tiết cụ thể của doanh nghiệp]. Bên mình đang ưu tiên [mục tiêu A] hay [mục tiêu B] ạ?

Không nhận đã kiểm tra OA nếu chưa kiểm tra. Tin đầu không link, ảnh, giá theo kịch bản hiện hành; ngoại lệ khách đã chủ động hỏi giá/xem mẫu thì trả lời đúng yêu cầu, không bắt đi qua tin mở đầu.

**Khách audit:**
> Chào anh/chị, em đã nhận bài kiểm tra OA của [doanh nghiệp]. Kết quả đang chỉ ra [mục yếu có dữ liệu thật]. Anh/chị muốn tự chỉnh phần này hay cần người hỗ trợ triển khai ạ?

Điểm bài kiểm tra là dữ liệu khách khai báo, không phải kết luận đã kiểm tra trực tiếp OA. Nếu thiếu dữ liệu, không nói đã tìm ra ba lỗi.

**Khách đã đặt dịch vụ:**
> Chào anh/chị, em đã nhận yêu cầu [dịch vụ]. Anh/chị còn cần làm rõ phần nào về phạm vi hoặc cách bắt đầu không ạ?

Không nhắc chuyển khoản nếu trạng thái đơn đã paid. Không coi đơn pending là khách đã đồng ý mọi điều khoản.

## 4. Phân nhánh phản hồi

| Khách nói | Mục đích tin tiếp theo | Mẫu gợi ý |
|---|---|---|
| "Có quan tâm" | Xác định vấn đề chính | "Dạ bên mình muốn ưu tiên khách quay lại hay giảm việc chăm sóc thủ công trước ạ?" |
| "OA bên anh có rồi" | Hiểu cách đang dùng | "Dạ hiện OA chủ yếu để khách hỏi thông tin hay đã có người vận hành chăm sóc sau mua ạ?" |
| "Chưa có OA" | Hiểu mục đích lập OA | "Dạ mình muốn OA phục vụ việc nào trước: khách hỏi dịch vụ, đặt hàng hay chăm sóc sau mua ạ?" |
| "Gửi giá" | Báo đúng phần khách hỏi | "Dạ [gói] hiện là [giá đã được xác nhận], gồm [phạm vi]. Để tránh báo sai gói, anh/chị đang cần [một điểm quyết định] đúng không ạ?" |
| "Gửi mẫu" | Minh hoạ đúng ngành | "Dạ em gửi mẫu [tính năng] bên em đã thiết kế, để mình hình dung [liên quan nhu cầu]. Anh/chị muốn ưu tiên phần này cho bên mình không ạ?" |
| "Là sao em?" | Nói một lợi ích cụ thể | "Dạ em đang nói đến việc [một việc theo ngành]. Hiện bên mình đang làm việc đó thủ công hay có công cụ rồi ạ?" |
| "Không đúng người" | Dừng lịch liên hệ | "Dạ cảm ơn anh/chị đã báo, em xin dừng liên hệ số này ạ." Không tự xin SĐT người khác. |
| "Gọi anh" | Bàn giao | "Dạ anh tiện khung giờ nào để anh Cường trao đổi trực tiếp ạ?" Chỉ xác nhận giờ khi anh Cường nhận lịch. |
| "Bạn là AI?" | Minh bạch | "Dạ em là trợ lý AI của anh Cường. Nội dung được anh duyệt; anh sẽ trực tiếp tư vấn và thực hiện dịch vụ ạ." |
| "Không quan tâm / đừng nhắn" | Dừng | Ghi declined và dừng. Không gửi thêm tin cảm ơn tự động nếu khách yêu cầu không liên hệ nữa. |

## 5. Chẩn đoán ngắn và xác nhận

Tối đa 2–3 thông tin mới trước khi đưa giá trị; hỏi từng câu, dừng hỏi khi đã đủ.

1. Mục tiêu cụ thể khách muốn đạt.
2. Cách đang làm và vướng chỗ nào (OA/POS/người vận hành nếu liên quan).
3. Mốc triển khai mong muốn, nếu khách đang hỏi giải pháp thực hiện.

Không đòi khách cung cấp mật khẩu, quyền truy cập hoặc toàn bộ danh sách khách hàng qua chat.

> Dạ em hiểu bên mình đang [hiện trạng], muốn [mục tiêu] nhưng vướng [điểm khách đã nói]. Mình ưu tiên xử lý [một việc] trước, đúng không ạ?

## 6. Gửi giá trị trước đề xuất

Chọn một cách, không gửi cả bộ tài liệu dài:

- Khách muốn tự làm: 2–3 việc cụ thể, nói rõ việc nào cần kiểm tra điều kiện.
- Khách muốn hình dung: 1–2 ảnh đúng ngành đã được duyệt, giải thích ảnh là mẫu thiết kế; không biến thành bằng chứng tăng doanh thu.
- Khách muốn đánh giá OA: mời bài kiểm tra miễn phí, giải thích dùng để gợi ý ưu tiên.
- Khách hỏi triển khai ngay: đi thẳng phạm vi và bàn giao, không bắt làm audit.

> Dạ với mục tiêu đó, em đề xuất bắt đầu bằng [việc cụ thể]. Mẫu này minh hoạ [trải nghiệm], còn phần tích hợp bên mình cần kiểm tra [điều kiện]. Anh/chị muốn tự thử trước hay để anh Cường tư vấn cách triển khai ạ?

Không hứa ZNS/voucher/tự động hoá chắc chắn được duyệt hoặc hoạt động trước khi xác minh điều kiện nền tảng và tích hợp.

## 7. Đề xuất và chốt bước tiếp theo

| Tình huống xác nhận | Hướng đề xuất |
|---|---|
| Chưa có OA, cần người làm từ đầu | Gói khởi tạo OA theo phạm vi/giá được anh duyệt |
| Muốn tự sửa, cần xem đánh giá chi tiết | Báo cáo chi tiết; phân biệt rõ với chuyên gia trực tiếp kiểm tra |
| Cần chuyên gia xem và lập lộ trình | Audit Pro; xác nhận đầu vào và cách thực hiện |
| Nhiều chi nhánh, đại lý, tích hợp POS/CRM, hỏi Mini App/CDP | Bàn giao anh Cường; không báo giá trọn gói hoặc cam kết tích hợp tự động |

> Dạ với [nhu cầu đã xác nhận], gói [tên] phù hợp vì [lý do]. Phạm vi gồm [đầu việc], giá [giá đang được anh xác nhận], thời gian [đã được anh nhận]. Anh/chị muốn bắt đầu hay trao đổi thêm với anh Cường trước ạ?

Trước khi gửi link thanh toán: đúng gói, đúng số tiền, phạm vi, đầu vào cần khách cung cấp và người phụ trách. Không tự thêm thời hạn giữ giá, khan hiếm, bảo đảm doanh thu, điều kiện hoàn tiền hay giảm giá. Cam kết gọi lại/bàn giao chỉ dùng khi anh thực sự nhận được.

## 8. Xử lý trở ngại, không lặp chào bán

| Trở ngại | Cách xử lý |
|---|---|
| Giá cao | Hỏi đang vướng tổng ngân sách hay chưa rõ giá trị/phạm vi; giải thích hoặc đưa lựa chọn nhỏ phù hợp, không tự giảm |
| Đã có nhà cung cấp | Hỏi còn phần nào chưa đáp ứng; nếu khách hài lòng thì dừng, không chê nhà cung cấp |
| Chưa có người vận hành | Làm rõ ai nhận bàn giao; không bán thêm tính năng trước khi biết người dùng |
| Chưa cần | Hỏi có muốn nhắc lại vào thời điểm cụ thể không; chỉ đặt nhắc khi khách đồng ý |
| Chưa tin | Đưa phạm vi, mẫu thật hoặc hẹn chuyên gia; không bịa kết quả/case |
| Cần hỏi sếp | Soạn bản tóm tắt ngắn để khách chuyển nội bộ; không tự xin liên hệ sếp |
| Tích hợp phức tạp / pháp lý / VAT / giảm giá / khiếu nại | Bàn giao anh, không tự cam kết |

Một lần làm rõ trở ngại, một đề xuất bước tiếp; khách vẫn chưa muốn thì chờ. Không tạo vòng lặp "phản đối → chào bán" vô hạn.

## 9. Follow-up và dừng

- Chỉ tính thời gian từ sent thành công, không từ lúc tạo/duyệt thẻ. Chưa gửi thì không follow-up.
- Khách chưa từng trả lời: sau 2 ngày soạn một tin nhắc có giá trị; tối đa 2 lần chạm chủ động. Đến ngày 5 vẫn im thì dừng chủ động.
- Khách đã trao đổi: dùng ghi chú/đoạn trả lời anh cung cấp; ưu tiên lịch khách đồng ý. Trước khi gửi kiểm tra lại xem đã trả lời, đã mua hay từ chối chưa.
- Không tự đánh dấu "không trả lời" chỉ vì agent không được đọc inbox.
- Thẻ failed: không gửi lại, không đổi kênh để né lỗi; chờ anh xử lý và duyệt lại.
- no_zalo: ghi không có Zalo, không retry. Cảnh báo tài khoản/captcha: dừng kênh.
- Giao dịch đang chờ đối soát: không gửi tin đòi trả thêm hoặc tạo QR mới trùng đơn.

Mẫu nhắc cho khách chưa trả lời:
> Em gửi thêm một gợi ý liên quan [chi tiết doanh nghiệp]: [mẹo thực tế, không khẳng định lỗi chưa biết]. Nếu việc này đang phù hợp, anh/chị muốn em gửi checklist ngắn không ạ?

## 10. Bàn giao và sau bán

Thẻ BÀN GIAO gồm: mã khách, nhu cầu nguyên văn do anh ghi nhận, hiện trạng, phần chưa rõ, gói/phạm vi đã trao đổi, thời gian khách tiện, bước anh cần làm. Không đưa toàn bộ lịch sử dài nếu đã có hồ sơ; dẫn mã thẻ liên quan.

Anh ghi "đã mua" chưa đồng nghĩa tiền đã xác nhận. Chỉ tiền được xác nhận mới ghi doanh thu. Sau bàn giao kiểm tra tiến độ thực hiện trước khi hỏi hài lòng; không gửi hỏi "chạy ổn chưa" khi chưa bàn giao xong. Xin phản hồi/case study cần khách đồng ý phạm vi sử dụng, không tự đăng tên khách.

## 11. Mẫu thẻ duyệt ngắn

```text
Mã khách / kênh / bước hiện tại:
Khách vừa nói (do anh cung cấp):
Sự thật đã xác minh + nguồn + ngày:
Mục tiêu tin này:
Nội dung gửi (nguyên văn):
Ảnh đã chọn (nếu có):
Bước sau nếu đồng ý / im lặng / từ chối:
Điều chưa xác minh / cần anh quyết định:
```

Đánh giá hàng tuần theo tỷ lệ trả lời, phản hồi phù hợp, cuộc hẹn và tiền xác nhận; không tối ưu chỉ theo số tin. Thử một thay đổi cách mở lời mỗi đợt, giữ lại mẫu có bằng chứng tốt hơn; số mẫu nhỏ thì chỉ ghi quan sát, không kết luận chắc chắn.
