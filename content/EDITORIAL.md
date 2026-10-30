# Vận hành nội dung zalominiapp.com

## Ủy quyền và mục tiêu

Nguyễn Viết Cường giao ChatGPT quản lý nội dung website, tạo một bài hoàn chỉnh mỗi ngày với ảnh tự tạo bằng GPT, nhằm phát triển truy vấn tìm kiếm phù hợp, traffic có chất lượng và lead. Ngày 26/10/2026, chủ website đã chọn **Tự động đăng**, không cần gửi từng bài xin duyệt. Phạm vi gồm bài viết, ảnh của bài, metadata, liên kết nội bộ, lịch biên tập và sửa lỗi xuất bản cần thiết. Không được mở rộng thành đăng mạng xã hội, gửi tin nhắn/email, thay giá dịch vụ hoặc thay thông tin thương mại chưa được xác nhận.

Tài khoản GitHub: `vietcuong93hd`. Kho: `vietcuong93hd/web-zalo-mini-app`. Website production: https://www.zalominiapp.com/. Dùng kết nối GitHub tương ứng đúng tài khoản này; không dùng tài khoản `nguyenvietcuong93hd3-rgb`.

## Nhịp và tiêu chí thành công

- Một bài mới cho mỗi ngày Việt Nam; chạy lại không được tạo bài thứ hai trùng ngày hoặc trùng ý định tìm kiếm. Bài đầu đã chuẩn bị ngày 26/10/2026, slug `ke-hoach-trien-khai-zalo-mini-app-90-ngay`.
- Mặc định công việc chạy mỗi sáng khoảng 08:00 giờ Việt Nam. Đọc lịch `content/calendar.json` để chọn đề tài tiếp theo, nhưng kiểm tra website và các file đã có trước khi viết.
- Từ khóa là giả thuyết biên tập khi chưa có dữ liệu Search Console/công cụ từ khóa. Không bịa search volume, độ khó, thứ hạng hoặc KPI tăng trưởng.
- Kết quả cuối là bài live đọc được, ảnh tải được, canonical và schema đúng, CTA hoạt động. Commit/merge thành công chưa đủ để thông báo đã xuất bản.
- Không hứa top 1, top 3, traffic hay số lead trước khi có dữ liệu nền. Traffic không đúng nhóm mua hàng có thể không tạo cơ hội bán hàng.

## Đối tượng và nội dung ưu tiên

Chủ doanh nghiệp, giám đốc marketing, người phụ trách CRM/CDP, chuỗi F&B/bán lẻ, FMCG, nhà sản xuất và đơn vị muốn loyalty cho đại lý/thầu thợ. Tập trung vào kế hoạch Mini App, vận hành OA, loyalty, thu thập dữ liệu có đồng ý, tích hợp hệ thống, ngân sách và đo hiệu quả.

### Ưu tiên dịch vụ đang bán — cập nhật 30/10/2026

Theo yêu cầu trực tiếp của chủ website, tập trung bài viết vào ba dịch vụ thực có trong mục `/#services`:

1. **Soi Khám Zalo:** audit OA hoặc Mini App hiện tại; giúp khách xác định điểm nghẽn, dữ liệu cần kiểm tra và quyết định bước cải thiện.
2. **Khởi Tạo Zalo OA:** thiết lập OA theo hành trình, menu, phân loại khách, trả lời tự động, kịch bản phù hợp và bàn giao vận hành trong phạm vi được xác nhận.
3. **Tư vấn kế hoạch triển khai Mini App trước khi đầu tư:** làm rõ bài toán, phạm vi theo giai đoạn, yêu cầu nghiệp vụ, review proposal/wireframe/demo và tiêu chí đánh giá.

Đây là các dịch vụ tư vấn/thiết lập đang chào bán, không tự mô tả thành gói phát triển phần mềm trọn gói hoặc bổ sung dịch vụ mới. Xác minh lại trang chủ trước khi viết; không tự sao chép số liệu thành tích, lời chứng thực, giá, thời gian, chính sách hoàn tiền hay cam kết từ giao diện thành bằng chứng của bài khi chưa được đối chiếu và xác nhận phạm vi hiện hành.

Ưu tiên người đang cân nhắc thuê dịch vụ: đã có OA/Mini App nhưng chưa rõ vấn đề; cần người setup để vận hành; hoặc đang chuẩn bị đầu tư và muốn kiểm tra kế hoạch trước khi ký vendor. Bài theo ngành F&B, bán lẻ, FMCG, thầu thợ vẫn phù hợp khi giải thích rõ dịch vụ nào giải quyết bước nào trong bài toán của họ.

Mỗi đề tài mới phải có `service_id`, `service_name`, `buyer_problem` và `cta` trong calendar. Nội dung cần giúp người đọc hiểu: dấu hiệu cần dịch vụ, khi nào chưa cần thuê, phạm vi/đầu ra đã xác nhận, thông tin cần chuẩn bị và bước tư vấn tiếp theo. Có hướng dẫn hoặc ví dụ thực dụng riêng cho từng bài, tránh tạo 25 bài theo cùng một khuôn chỉ thay tên ngành.

Dẫn người đọc tới mục dịch vụ hiện có `/#services` khi phù hợp và form tư vấn `/#form-lead`/modal hiện tại. CTA phải nêu đúng nhu cầu của bài: soi khám, khởi tạo OA hoặc tư vấn kế hoạch Mini App; không dùng CTA mua phần mềm chung cho mọi bài. Không thêm UTM vào liên kết nội bộ và không mở thanh toán/đặt dịch vụ thay người đọc.

Phần lớn bài mới hướng tới đánh giá và lựa chọn dịch vụ; bài kiến thức chỉ giữ khi trực tiếp hỗ trợ quyết định mua đó. Không tạo thêm bài định nghĩa chung hoặc hướng dẫn kỹ thuật rời rạc. So sánh với bài cũ và ý định tìm kiếm trước khi viết; bài 90 ngày, checklist yêu cầu, POS, voucher, QR FMCG đã đăng là nguồn liên kết hỗ trợ, không viết lại cùng nội dung dưới tên dịch vụ.

Không tái tạo thêm các bài định nghĩa OA/Mini App hoặc bảng giá gần giống bài hiện có. Rà các bài cũ bị trùng chủ đề hoặc lệch slug trước khi lập kế hoạch gộp; không tự xóa hoặc chuyển hướng hàng loạt.

## Chuẩn bài viết

1. Viết tiếng Việt tự nhiên, rõ đối tượng và vấn đề. Trả lời trọng tâm ở mở bài; bố cục H2/H3, có checklist/bảng/ví dụ hữu ích. Thường khoảng 1.200–2.200 từ nếu chủ đề cần; không kéo dài để đạt số từ.
2. Mỗi bài có một ý định tìm kiếm riêng, từ khóa chính, title, meta description, slug bền vững, đoạn giới thiệu và CTA sát nhu cầu.
3. Kiểm tra ít nhất 2 nguồn phù hợp khi có tuyên bố về nền tảng. Dùng tài liệu chính thức Zalo và nguồn gốc cho thông tin kỹ thuật/chính sách; lưu URL và ngày đối chiếu. Không suy từ nội dung tiếp thị thành cam kết hiệu quả.
4. Không bịa case khách hàng, lời chứng thực, kinh nghiệm cá nhân, kết quả doanh thu, giải thưởng hoặc tỷ lệ chuyển đổi. Ví dụ tự xây phải ghi rõ giả định/minh họa. Không tự biến các tên khách trong hồ sơ thành bằng chứng dự án của bài.
5. Với giá, loại tin, hạn mức, quyền truy cập và thủ tục Zalo, kiểm tra tài liệu hiện hành. Không dùng mặc định các mức giá/hạn mức trong lịch cũ. Phân biệt quan tâm OA, truy cập Mini App, UID và đồng ý chia sẻ số điện thoại.
6. Thêm 3–5 liên kết nội bộ tới URL thực có nội dung phù hợp; ưu tiên URL canonical. Không thêm UTM vào liên kết nội bộ làm sai nguồn organic. CTA dùng form tư vấn đang có; không tạo offer, giá hoặc cam kết mới.
7. Dùng tên tác giả Nguyễn Viết Cường, vai trò Giám đốc Kinh doanh CNV CDP Hà Nội. Không đổi thông tin liên hệ.
8. Ghi nhận trợ giúp AI khi phù hợp; hình ảnh AI phải có caption phân biệt ảnh minh họa với ảnh chụp sản phẩm/dự án.

## Ảnh do GPT tạo

- Dùng image_gen/imagegen tích hợp của ChatGPT, không dùng API trả phí bên ngoài hoặc yêu cầu API key. Hai ảnh mới mỗi bài: ảnh bìa ngang và một ảnh trong bài, cùng hệ màu navy/blue/trắng, nhấn vàng vừa phải.
- Nội dung ảnh phải gắn với vấn đề của bài; không tạo logo khách hàng, kết quả giả, ảnh chụp dự án giả hoặc ảnh giao diện bị mô tả như ảnh sản phẩm thật. Tránh chữ dài dễ sai chính tả.
- Sơ đồ, bảng số liệu hoặc công thức cần chính xác dùng HTML/SVG/code; không dùng imagegen thay cho dữ liệu chính xác. Ảnh GPT phục vụ minh họa khái niệm, không làm bằng chứng.
- Xem lại ảnh, dùng alt tiếng Việt mô tả đúng, width/height, ảnh bìa ưu tiên tải và ảnh trong bài lazy loading. Tối ưu WebP thường dưới 250 KB/ảnh nếu chất lượng cho phép.
- Lưu ảnh trong `images/blog/`, nội dung tham chiếu đường dẫn tương ứng. Không dùng URL tạm hoặc link xem ảnh riêng trong ChatGPT làm URL ảnh website. Lưu prompt tóm tắt trong JSON để có thể truy vết.
- Nếu không tạo được ảnh hoặc ảnh lỗi, không lặng lẽ đăng thiếu ảnh; giữ bản nháp và báo đúng trở ngại.

## Cách xuất bản

Mỗi bài là `content/posts/<slug>.json`. Bài mẫu có đầy đủ trường. `status=published`, `post_type=blog`, `published_at` là ISO 8601 có múi giờ và không nằm trong tương lai khi cần đăng ngay. `sources` là danh sách URL HTTPS và ngày đối chiếu. Không dùng trường views hay seo_score nội bộ làm bằng chứng hiệu quả Google.

Backend gọi `repository_posts.sync_repository_posts` lúc khởi động để nhập vào CMS. Bài từ CMS có slug trùng không bị chiếm quyền. Bài do kho mã quản lý chỉ được cập nhật khi CMS vẫn giống bản nhập trước đó. Sửa tay/xóa trong CMS được tôn trọng; xung đột phải báo lại, không ép ghi đè.

Quy trình một lần chạy:

1. Đọc file hướng dẫn này và calendar từ nhánh main mới nhất. Kiểm tra quyền GitHub và dữ liệu bài công khai. Nếu bài của ngày đã live, chỉ kiểm tra và báo lại; không tạo thêm bài.
2. Chọn đề tài chưa có, nghiên cứu nguồn mới, viết bản hoàn chỉnh và tạo ảnh GPT. Kiểm tra nội dung, URL, alt, caption, chính tả và JSON.
3. Dùng nhánh riêng từ main mới nhất. Đưa JSON, hai ảnh và cập nhật lịch vào cùng commit. Giữ nguyên thay đổi đồng thời của người khác; kiểm tra head trước khi cập nhật.
4. Chạy kiểm thử phù hợp (`python -m unittest -v test_public_seo test_repository_posts` khi môi trường hỗ trợ), kiểm tra JSON và tất cả ảnh nội bộ tồn tại. Không truy cập credential, không gọi API ghi production bằng cách bỏ qua đăng nhập.
5. Tạo PR, kiểm tra diff và xung đột, merge đúng SHA sau khi kiểm tra. Chủ website đã ủy quyền tự động xuất bản bài; không hỏi lại quyền cho từng bài trong phạm vi này. Không merge thay đổi không liên quan của tác vụ khác.
6. Chờ deploy rồi kiểm tra URL bài, ảnh, title, description, canonical, Article schema, liên kết từ /blog và sitemap. Chỉ báo đã đăng khi bài thật sự đọc được trên production. Nếu deploy chưa xong/lỗi, báo trạng thái thật, giữ bản chuẩn bị và link PR/commit để tiếp tục; không tạo bài thay thế trùng.
7. Gửi báo cáo ngắn: tiêu đề, từ khóa, link live, nội dung hỗ trợ chuyển đổi, tình trạng ảnh và trở ngại. Không tự liên hệ người khác.

## Theo dõi hiệu quả

Hiện chưa xác minh được kết nối dữ liệu Search Console/GA4 để ChatGPT đọc tự động. Không tuyên bố đã đo rank, organic traffic hoặc số lead từ Google khi chưa có quyền/dữ liệu. Sau khi có dữ liệu hợp lệ, theo dõi click/impression không chứa thương hiệu, URL và truy vấn, organic session, form thành công, lead đủ điều kiện và hợp đồng. Click Zalo không đồng nghĩa đã có hội thoại hay lead đủ điều kiện.

Mỗi tuần rà bài vừa đăng và bài liên quan; chọn cải thiện dựa trên dữ liệu có thật. Trước khi có dữ liệu, báo được tình trạng xuất bản, metadata, ảnh và nội dung; không dựng dashboard số liệu mẫu thành kết quả thật.
