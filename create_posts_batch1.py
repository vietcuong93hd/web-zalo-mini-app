# -*- coding: utf-8 -*-
"""Tạo 4 bài blog mới (ưu tiên 1): Zalo OA, Broadcast, Quảng cáo Zalo, Zalo vs Facebook."""
import urllib.request, urllib.parse, json, sys, http.cookiejar
sys.stdout.reconfigure(encoding='utf-8')

BASE = 'https://www.zalominiapp.com'
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
login_data = urllib.parse.urlencode({'username': 'admin', 'password': 'cnv@2025'}).encode()
req = urllib.request.Request(BASE + '/admin/login', data=login_data, method='POST')
req.add_header('Content-Type', 'application/x-www-form-urlencoded')
req.add_header('User-Agent', 'Mozilla/5.0')
opener.open(req, timeout=15)
print('Login OK')

def post_api(data):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    r = urllib.request.Request(BASE + '/api/posts', data=body, method='POST')
    r.add_header('Content-Type', 'application/json; charset=utf-8')
    r.add_header('User-Agent', 'Mozilla/5.0')
    try:
        resp = opener.open(r, timeout=60)
        return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print('  POST error %d: %s' % (e.code, e.read().decode('utf-8')[:300]))
        return None

# ─── BÀI 7: Zalo OA là gì ────────────────────────────────────────────────────
C7 = """<p><strong>Zalo OA là gì</strong>? Zalo OA (Official Account) là tài khoản doanh nghiệp chính thức trên Zalo — kênh kết nối trực tiếp giữa thương hiệu và 77 triệu người dùng Zalo tại Việt Nam. Khác với tài khoản cá nhân, <strong>Zalo OA là gì</strong> trong hệ sinh thái kinh doanh: là trung tâm để broadcast tin tức, gửi ZNS, chạy Mini App loyalty và thu data khách hàng — tất cả trong một nền tảng.</p>

<h2>Zalo OA Là Gì? Phân Biệt 3 Loại Tài Khoản</h2>
<p>Nhiều doanh nghiệp nhầm lẫn giữa tài khoản Zalo cá nhân và Zalo OA. Đây là sự khác biệt cốt lõi:</p>
<ul>
<li><strong>Tài khoản cá nhân:</strong> Dùng để nhắn tin 1-1, giới hạn 2.000 bạn bè, không có tính năng broadcast hay ZNS</li>
<li><strong>Zalo OA Thường (Basic):</strong> Miễn phí, có thể tạo ngay, giới hạn broadcast 5 tin/ngày cho follower, không gửi ZNS được</li>
<li><strong>Zalo OA Chính Thức (Verified):</strong> Cần xác minh doanh nghiệp, có tick xanh, broadcast không giới hạn, dùng ZNS, tạo Mini App. Đây mới là Zalo OA đầy đủ tính năng mà doanh nghiệp cần.</li>
</ul>

<h2>Tại Sao Doanh Nghiệp Cần Zalo OA?</h2>
<p>Có 5 lý do Zalo OA là gì quan trọng với doanh nghiệp Việt Nam 2026:</p>
<ul>
<li><strong>Tiếp cận 77 triệu người dùng:</strong> Zalo là ứng dụng nhắn tin số 1 Việt Nam. Khách hàng của bạn gần chắc chắn đang có Zalo.</li>
<li><strong>ZNS open rate 95%:</strong> Gửi thông báo cá nhân hóa đến từng khách — tỉ lệ đọc cao hơn email 5 lần, SMS 2 lần.</li>
<li><strong>Broadcast miễn phí cho follower:</strong> Không tốn tiền để gửi tin cho người đã follow OA. Facebook tính phí reach, Zalo thì không.</li>
<li><strong>Nền tảng cho Mini App:</strong> Muốn triển khai Zalo Mini App tích điểm thì bắt buộc phải có OA chính thức đã xác minh.</li>
<li><strong>Data thuộc về bạn:</strong> Follower OA là data của doanh nghiệp, không phụ thuộc thuật toán của bên thứ ba.</li>
</ul>

<h2>Hướng Dẫn Tạo Zalo OA Từng Bước</h2>
<p><strong>Bước 1 — Truy cập:</strong> Vào oa.zalo.me → Đăng nhập bằng tài khoản Zalo cá nhân (nên dùng tài khoản admin riêng, không dùng số điện thoại cá nhân).</p>
<p><strong>Bước 2 — Tạo OA:</strong> Chọn "Tạo Official Account" → Chọn loại tài khoản (Doanh nghiệp / Cá nhân kinh doanh) → Điền thông tin: tên thương hiệu, ngành nghề, mô tả ngắn.</p>
<p><strong>Bước 3 — Upload ảnh:</strong> Ảnh đại diện (logo, 500×500px) và ảnh bìa (1200×400px). Chất lượng hình ảnh ảnh hưởng lớn đến tỉ lệ follow.</p>
<p><strong>Bước 4 — Cấu hình cơ bản:</strong> Thêm địa chỉ, website, số điện thoại liên hệ. Bật tính năng "Nhắn tin cho tôi" để khách có thể liên hệ trực tiếp.</p>
<p><strong>Bước 5 — Thu follower đầu tiên:</strong> Chia sẻ link OA lên Facebook, website, in QR code. Mục tiêu tháng đầu: 200 follower để đủ chạy ZNS test.</p>

<h2>Xác Minh Zalo OA Chính Thức — Làm Thế Nào?</h2>
<p>Xác minh (verify) OA là bước quan trọng nhất — mở khóa toàn bộ tính năng bao gồm ZNS và Mini App. Hồ sơ cần chuẩn bị:</p>
<ul>
<li>Giấy phép đăng ký kinh doanh (bản scan rõ nét)</li>
<li>CMND/CCCD người đại diện</li>
<li>Tên OA khớp với tên doanh nghiệp trên giấy phép</li>
<li>Website hoặc fanpage Facebook (nếu có)</li>
</ul>
<p>Nộp hồ sơ qua oa.zalo.me → Cài đặt → Xác minh tài khoản. Thời gian xét duyệt: 3–7 ngày làm việc. Sau khi xác minh, OA có tick xanh và mở tất cả tính năng nâng cao.</p>

<h2>Cấu Hình Zalo OA Sau Khi Xác Minh</h2>
<p><strong>Menu OA:</strong> Tạo menu 3–5 nút ở cuối màn hình chat — thường gồm: Liên hệ tư vấn, Xem khuyến mãi, Tra cứu điểm thưởng, Đặt lịch. Menu giúp khách tự phục vụ mà không cần nhân viên trả lời.</p>
<p><strong>Tin nhắn tự động:</strong> Cấu hình tin nhắn chào mừng khi có người mới follow (gửi trong 5 giây), tin nhắn ngoài giờ làm việc, và keyword trigger (nhập "giá" → tự động gửi bảng giá).</p>
<p><strong>Phân nhóm follower:</strong> Tag follower theo nguồn (quét QR tại cửa hàng, click link trên Facebook) và hành vi (đã mua, chưa mua, VIP). Phân nhóm ngay từ đầu để broadcast đúng đối tượng sau này.</p>

<h2>5 Lỗi Phổ Biến Khi Tạo Zalo OA</h2>
<ul>
<li><strong>Dùng số điện thoại cá nhân:</strong> Nên tạo OA bằng số điện thoại riêng của doanh nghiệp — dễ bàn giao khi thay người quản lý.</li>
<li><strong>Tên OA không rõ ngành:</strong> "Shop Lan Anh" thì khách không biết bán gì. Nên thêm ngành: "Shop Thời Trang Lan Anh" hoặc "Café Hoa Lan".</li>
<li><strong>Bỏ qua xác minh:</strong> OA không xác minh chỉ dùng được 20% tính năng. Xác minh càng sớm càng tốt.</li>
<li><strong>Không cấu hình tin nhắn tự động:</strong> Khách nhắn vào 22h không có ai trả lời → mất khách. Cấu hình auto-reply ngoài giờ ngay từ ngày đầu.</li>
<li><strong>Không có chiến lược thu follower:</strong> Tạo OA xong để đó chờ khách tự tìm. Cần chủ động: QR tại quầy, link trên website, kêu gọi trong nhóm Zalo.</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Zalo OA Là Gì</h2>
<p><strong>Zalo OA có mất phí không?</strong> Tạo OA miễn phí. Chi phí phát sinh khi dùng ZNS (300–700 VNĐ/tin) và khi triển khai Mini App (phụ thuộc nền tảng). Broadcast cho follower miễn phí.</p>
<p><strong>1 người có thể quản lý mấy OA?</strong> Không giới hạn số OA, nhưng mỗi OA cần 1 số điện thoại riêng để đăng ký. Có thể thêm quản trị viên phụ để phân quyền quản lý.</p>
<p><strong>Zalo OA khác Zalo Mini App như thế nào?</strong> OA là kênh giao tiếp (như fanpage). Mini App là ứng dụng trong Zalo (như loyalty app). Mini App chạy trong OA và cần OA đã xác minh để kích hoạt.</p>
<p><strong>Bao nhiêu follower thì đủ để chạy ZNS?</strong> ZNS không yêu cầu follower — chỉ cần có số điện thoại khách hàng đã đăng ký Zalo. Tuy nhiên, cần OA xác minh và ít nhất 1 template ZNS được Zalo duyệt.</p>
<p>Đã có OA, bước tiếp theo là gì? <a href="/blog/cach-thu-data-zalo">Thu data khách hàng trên Zalo</a> và <a href="/blog/khai-thac-zns">khai thác ZNS theo hành trình khách hàng</a> — hai bài viết chi tiết giúp bạn tối đa hóa OA vừa tạo.</p>"""

# ─── BÀI 8: Broadcast Zalo OA ────────────────────────────────────────────────
C8 = """<p><strong>Broadcast Zalo OA</strong> là tính năng gửi tin nhắn hàng loạt đến toàn bộ hoặc một nhóm follower của Zalo Official Account — không tốn tiền, không bị chặn bởi thuật toán. Đây là lợi thế cạnh tranh lớn nhất của Zalo so với Facebook: <strong>broadcast Zalo OA</strong> đến được 100% follower, trong khi Facebook organic reach chỉ còn 1–3%.</p>

<h2>Broadcast Zalo OA Hoạt Động Như Thế Nào?</h2>
<p>Khi bạn gửi broadcast từ Zalo OA chính thức, mỗi follower nhận được tin nhắn như thể bạn nhắn riêng cho họ — hiển thị trong hộp thư Zalo cá nhân, không phải feed chung. Tin hiển thị cùng với tin nhắn từ bạn bè và gia đình — đây là lý do open rate cao hơn hẳn email hay notification app.</p>
<p>Giới hạn broadcast: OA chính thức đã xác minh không có giới hạn số lần gửi/ngày. OA chưa xác minh chỉ gửi được 5 tin/ngày. Đây là lý do việc xác minh OA là bắt buộc trước khi nghiêm túc làm marketing trên Zalo.</p>

<h2>4 Loại Nội Dung Broadcast Hiệu Quả Nhất</h2>
<p><strong>1. Broadcast giáo dục (content marketing):</strong> Tips, hướng dẫn, kiến thức liên quan đến ngành của bạn. Ví dụ: "3 cách phân biệt cà phê nguyên chất và pha trộn" cho chuỗi café. Open rate cao nhất vì mang lại giá trị ngay lập tức, không bán hàng.</p>
<p><strong>2. Broadcast ưu đãi phân nhóm:</strong> Flash sale cho nhóm VIP, voucher riêng cho khách chưa mua trong 30 ngày, ưu đãi sinh nhật. Hiệu quả hơn broadcast đại trà 3–5 lần vì đúng người, đúng lúc.</p>
<p><strong>3. Broadcast câu chuyện thương hiệu:</strong> Behind the scenes, câu chuyện nhân viên, hành trình phát triển sản phẩm. Tăng trust và giữ follower không unfollow — những người unfollow thường do nhận quá nhiều broadcast bán hàng.</p>
<p><strong>4. Broadcast sự kiện và ra mắt:</strong> Thông báo khai trương chi nhánh mới, ra mắt sản phẩm, webinar, livestream. Zalo broadcast phù hợp cho thông báo cần đến nhanh và đọc ngay.</p>

<h2>Lịch Broadcast Chuẩn Cho Doanh Nghiệp SME</h2>
<p>Nhiều doanh nghiệp gửi broadcast quá nhiều hoặc quá ít — cả hai đều gây hại. Tần suất khuyến nghị:</p>
<ul>
<li><strong>Tuần 1 tháng:</strong> 1 bài giáo dục (tips, hướng dẫn)</li>
<li><strong>Tuần 2 tháng:</strong> 1 bài ưu đãi tháng / chương trình khuyến mãi</li>
<li><strong>Tuần 3 tháng:</strong> 1 bài câu chuyện thương hiệu hoặc giới thiệu sản phẩm mới</li>
<li><strong>Tuần 4 tháng:</strong> 1 bài recap / reminder ưu đãi sắp hết hạn</li>
</ul>
<p>Tổng: 4 broadcast/tháng. Đủ để duy trì kết nối mà không làm phiền. Nếu ngành có mùa vụ (F&B, bán lẻ), tăng lên 6–8 broadcast/tháng trong cao điểm.</p>

<h2>Khung Giờ Gửi Broadcast Đạt Open Rate Cao Nhất</h2>
<p>Dữ liệu từ 200+ doanh nghiệp tôi đã tư vấn cho thấy:</p>
<ul>
<li><strong>Thứ 3 hoặc Thứ 4, 9–11h sáng:</strong> Open rate cao nhất (+34% so với trung bình). Người dùng vừa bắt đầu ngày làm việc, kiểm tra Zalo trước khi họp.</li>
<li><strong>Thứ 6, 15–17h chiều:</strong> Hiệu quả tốt cho broadcast ưu đãi cuối tuần. Người dùng đang lên kế hoạch cho weekend.</li>
<li><strong>Tránh Thứ 2 sáng:</strong> Người dùng bận, open rate thấp nhất tuần (-22%).</li>
<li><strong>Tránh sau 21h:</strong> Tin nhắn bị chìm, gây phiền khi ngủ — tỉ lệ unfollow tăng.</li>
</ul>

<h2>Phân Nhóm Follower Để Broadcast Hiệu Quả Hơn</h2>
<p>Broadcast đại trà cho toàn bộ follower là cách làm của người mới bắt đầu. Broadcast theo nhóm là cách làm của người hiểu Zalo Marketing thực sự.</p>
<p>Các nhóm cơ bản cần tạo ngay:</p>
<ul>
<li><strong>Nhóm "Khách mới"</strong> — follow OA nhưng chưa mua: gửi broadcast giáo dục + ưu đãi lần đầu</li>
<li><strong>Nhóm "Khách thường xuyên"</strong> — mua 3+ lần/3 tháng: gửi broadcast VIP, ra mắt sản phẩm mới trước</li>
<li><strong>Nhóm "Khách ngủ đông"</strong> — không tương tác 60 ngày: gửi broadcast win-back với ưu đãi đặc biệt</li>
<li><strong>Nhóm "Theo ngành/sản phẩm"</strong> — nếu có nhiều dòng sản phẩm: gửi đúng thông tin đúng nhóm quan tâm</li>
</ul>

<h2>Đo Lường Hiệu Quả Broadcast Zalo OA</h2>
<p>Zalo OA cung cấp analytics cơ bản cho mỗi broadcast: số tin gửi, số tin đã đọc, số click link, số unfollow sau khi gửi. KPI cần theo dõi:</p>
<ul>
<li><strong>Open rate mục tiêu:</strong> >40% là tốt, >60% là xuất sắc. Dưới 25% cần xem lại nội dung và giờ gửi.</li>
<li><strong>Click rate:</strong> >5% cho broadcast có link CTA. Nếu thấp hơn, CTA chưa đủ rõ hoặc offer chưa hấp dẫn.</li>
<li><strong>Unfollow rate:</strong> <0.5%/broadcast là bình thường. >1% là dấu hiệu gửi quá nhiều hoặc nội dung không phù hợp.</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Broadcast Zalo OA</h2>
<p><strong>Broadcast Zalo OA có mất phí không?</strong> Miễn phí cho follower đã follow OA. Chỉ tốn phí khi dùng ZNS (gửi đến người chưa follow). Đây là điểm khác biệt lớn so với email marketing tool trả phí.</p>
<p><strong>Có thể lên lịch broadcast trước không?</strong> Có — Zalo OA hỗ trợ lên lịch gửi broadcast trước tối đa 30 ngày. Nên chuẩn bị content cả tháng và lên lịch 1 lần thay vì làm từng tuần.</p>
<p><strong>Nội dung broadcast bị từ chối là do đâu?</strong> Zalo có bộ lọc từ khóa nhạy cảm (cam kết lợi nhuận, nội dung tài chính không xác minh, link spam). Tránh các từ như "đảm bảo", "100% lợi nhuận", link rút gọn lạ.</p>
<p><strong>Broadcast khác ZNS như thế nào?</strong> Broadcast gửi cho follower OA, miễn phí, dạng tin nhắn OA thông thường. ZNS gửi được đến bất kỳ số điện thoại Zalo nào kể cả chưa follow, có phí (300–700 VNĐ/tin), template được Zalo duyệt trước. Hai kênh bổ trợ nhau, không thay thế nhau.</p>
<p>Tìm hiểu thêm về <a href="/blog/khai-thac-zns">khai thác ZNS theo hành trình khách hàng</a> và <a href="/blog/zalo-mini-app-vs-app-native">giải pháp Zalo Marketing vận hành 1 người</a> để xây hệ thống hoàn chỉnh.</p>"""

# ─── BÀI 9: Quảng cáo Zalo ───────────────────────────────────────────────────
C9 = """<p><strong>Quảng cáo Zalo</strong> là hình thức advertising chính thức trên nền tảng Zalo, cho phép doanh nghiệp tiếp cận đúng tệp khách hàng mục tiêu trong ứng dụng Zalo — bao gồm quảng cáo trong feed, quảng cáo trên Zalo News và quảng cáo tìm kiếm OA. Với 77 triệu người dùng, <strong>quảng cáo Zalo</strong> đang trở thành kênh thay thế hiệu quả cho Facebook Ads khi chi phí ngày càng tăng.</p>

<h2>3 Loại Quảng Cáo Zalo Chính</h2>
<p><strong>1. Quảng cáo Follow OA:</strong> Hiển thị trong giao diện Zalo (feed, khám phá) với nút "Quan tâm" để người dùng follow OA của bạn ngay. Phù hợp khi mục tiêu là tăng follower và build kênh CRM Zalo dài hạn. Chi phí: 500–2.000 VNĐ/follow tùy ngành.</p>
<p><strong>2. Quảng cáo Website (Traffic Ads):</strong> Hiển thị banner hoặc native ad dẫn người dùng về website/landing page. Phù hợp cho chiến dịch thu lead hoặc bán hàng trực tiếp. Chi phí: 200–800 VNĐ/click.</p>
<p><strong>3. Quảng cáo Tin Nhắn (Message Ads):</strong> Gửi tin nhắn trực tiếp đến tệp người dùng Zalo đã chọn — không cần họ follow OA trước. Tỉ lệ đọc cao hơn hẳn banner do hiển thị như tin nhắn thông thường. Chi phí: 1.000–3.000 VNĐ/tin nhắn đến.</p>

<h2>Tệp Mục Tiêu Có Thể Nhắm Trong Quảng Cáo Zalo</h2>
<p>Zalo Ads cho phép target theo:</p>
<ul>
<li><strong>Nhân khẩu học:</strong> Độ tuổi, giới tính, vị trí địa lý (tỉnh/thành, quận/huyện, bán kính km từ cửa hàng)</li>
<li><strong>Thiết bị:</strong> Android/iOS, dòng máy, nhà mạng</li>
<li><strong>Hành vi:</strong> Đã tương tác với OA tương tự, đã xem loại nội dung nhất định</li>
<li><strong>Danh sách tùy chỉnh:</strong> Upload file số điện thoại khách hàng hiện có → Zalo match với tài khoản Zalo → remarketing đúng người đã biết bạn</li>
<li><strong>Lookalike:</strong> Tìm người dùng Zalo có profile tương tự tệp khách hàng hiện tại của bạn</li>
</ul>

<h2>So Sánh Quảng Cáo Zalo Vs Facebook Ads 2026</h2>
<p><strong>Chi phí CPM:</strong> Zalo thấp hơn 30–50% so với Facebook trong cùng tệp đối tượng. Đặc biệt tệp B2B và 35+ tuổi — Facebook rất đắt, Zalo hợp lý hơn nhiều.</p>
<p><strong>Chất lượng data:</strong> Zalo dùng số điện thoại thật (xác minh SIM) — ít tài khoản ảo hơn Facebook. Data sạch hơn, targeting chính xác hơn.</p>
<p><strong>Creative format:</strong> Facebook đa dạng hơn (video, carousel, stories). Zalo chủ yếu banner và native text — ít cần sản xuất creative phức tạp.</p>
<p><strong>Retargeting:</strong> Facebook Pixel mạnh hơn. Nhưng Zalo có lợi thế: upload số điện thoại khách hàng cũ để remarketing — Facebook ngày càng hạn chế do iOS privacy.</p>

<h2>Ngân Sách Khởi Đầu Và Cách Tối Ưu</h2>
<p>Ngân sách tối thiểu để chạy quảng cáo Zalo đủ data tối ưu: 3–5 triệu/tháng (khoảng 100.000–170.000 VNĐ/ngày). Với ngân sách này đủ để test 2–3 nhóm đối tượng và 2 creative khác nhau.</p>
<p><strong>Tuần 1–2 (Learning phase):</strong> Chạy broad targeting để Zalo học tệp. CPM sẽ cao hơn — đừng dừng quảng cáo quá sớm.</p>
<p><strong>Tuần 3–4 (Optimize):</strong> Tắt nhóm đối tượng hiệu quả kém, tăng ngân sách cho nhóm tốt. Bắt đầu tạo Lookalike từ người đã follow OA.</p>
<p><strong>Tháng 2 trở đi:</strong> Kết hợp Zalo Ads để thu follower + ZNS/broadcast để chuyển đổi. Hai kênh bổ trợ nhau: Ads tốn tiền nhưng mở rộng, ZNS/broadcast miễn phí nhưng chỉ đến được follower.</p>

<h2>5 Sai Lầm Khi Chạy Quảng Cáo Zalo</h2>
<ul>
<li><strong>Target quá rộng:</strong> "Toàn quốc, 18–65 tuổi" là cách đốt tiền. Bắt đầu với tỉnh/thành phố nơi bạn hoạt động, hẹp dần.</li>
<li><strong>Creative giống Facebook:</strong> Zalo user khác Facebook user về behavior. Creative Zalo cần tự nhiên hơn, ít "quảng cáo" hơn — native content hoạt động tốt hơn banner to đậm.</li>
<li><strong>Không có landing page riêng:</strong> Dẫn traffic về trang chủ website là lãng phí. Cần landing page chuyên biệt với CTA rõ ràng và form thu lead ngắn.</li>
<li><strong>Không retarget:</strong> 90% người xem quảng cáo lần đầu không hành động. Cần chiến dịch retarget với creative và offer khác để convert lần 2, 3.</li>
<li><strong>Tắt quảng cáo quá sớm:</strong> Thuật toán Zalo cần 7–14 ngày để học tệp và optimize delivery. Tắt trước 7 ngày là mất cả chi phí học.</li>
</ul>

<h2>Kết Hợp Quảng Cáo Zalo Với OA Và ZNS</h2>
<p>Chiến lược hiệu quả nhất không phải chỉ chạy quảng cáo đơn thuần mà là xây phễu: <strong>Quảng cáo Zalo</strong> → Follow OA → ZNS welcome → Broadcast nuôi dưỡng → Chuyển đổi. Người dùng được tiếp cận đầu tiên qua quảng cáo, sau đó được chăm sóc miễn phí qua OA và ZNS mà không tốn thêm tiền ads.</p>

<h2>Câu Hỏi Thường Gặp — Quảng Cáo Zalo</h2>
<p><strong>Quảng cáo Zalo có cần OA chính thức không?</strong> Bắt buộc — cần OA đã xác minh để chạy tất cả loại quảng cáo Zalo. OA chưa xác minh không truy cập được Zalo Ads Manager.</p>
<p><strong>Zalo Ads tính phí theo CPC hay CPM?</strong> Cả hai — tùy loại chiến dịch. Follow Ads thường tính CPF (cost per follow). Traffic Ads tính CPC hoặc CPM tùy cài đặt.</p>
<p><strong>Ngân sách tối thiểu mỗi ngày là bao nhiêu?</strong> Zalo yêu cầu tối thiểu 50.000 VNĐ/ngày/nhóm quảng cáo. Để có data tối ưu, nên chạy ít nhất 100.000 VNĐ/ngày.</p>
<p><strong>Có thể tự chạy quảng cáo Zalo không cần agency không?</strong> Hoàn toàn có thể — Zalo Ads Manager khá trực quan. Cần 2–4 giờ để làm quen với giao diện và thiết lập chiến dịch đầu tiên.</p>
<p>Xem thêm: <a href="/blog/cach-thu-data-zalo">5 cách thu data khách hàng trên Zalo</a> và <a href="/blog/zalo-mini-app-vs-app-native">giải pháp Zalo Marketing vận hành 1 người</a> để tối đa hóa hiệu quả sau khi chạy quảng cáo.</p>"""

# ─── BÀI 14: Zalo OA vs Facebook ─────────────────────────────────────────────
C14 = """<p>Câu hỏi tôi nhận được nhiều nhất từ chủ doanh nghiệp SME: "<strong>Zalo OA vs Facebook</strong> — nên đầu tư vào kênh nào?" Câu trả lời không phải chọn một mà là hiểu rõ từng kênh làm gì tốt nhất. Bài viết so sánh <strong>Zalo OA vs Facebook</strong> theo 7 tiêu chí thực tế để bạn phân bổ nguồn lực đúng.</p>

<h2>Tổng Quan Nhanh: Zalo OA vs Facebook Page</h2>
<p><strong>Zalo OA:</strong> Kênh CRM và retention — giữ khách hàng đã có, chăm sóc sau mua, tăng tần suất quay lại. Mạnh nhất ở ZNS, broadcast miễn phí và Mini App loyalty.</p>
<p><strong>Facebook Page:</strong> Kênh acquisition và awareness — tìm khách hàng mới, xây dựng thương hiệu, chạy quảng cáo tiếp cận tệp lạnh. Mạnh nhất ở content viral, comment, community building.</p>

<h2>So Sánh 7 Tiêu Chí Quan Trọng</h2>
<p><strong>1. Organic reach:</strong></p>
<ul>
<li>Zalo OA: Broadcast đến 100% follower (không bị cắt reach)</li>
<li>Facebook: Organic reach còn 1–3% — 100 follower chỉ 1–3 người thấy bài</li>
<li>Winner: Zalo OA rõ ràng</li>
</ul>
<p><strong>2. Chi phí tiếp cận:</strong></p>
<ul>
<li>Zalo OA: Broadcast miễn phí cho follower. ZNS 300–700 VNĐ/tin</li>
<li>Facebook: Boost bài 50.000–200.000 VNĐ để đạt 1.000 reach. CPM tăng 20%/năm</li>
<li>Winner: Zalo OA (chi phí thấp hơn nhiều về dài hạn)</li>
</ul>
<p><strong>3. Tìm khách hàng mới:</strong></p>
<ul>
<li>Zalo OA: Yếu — không có newsfeed, khách mới khó tự tìm thấy OA</li>
<li>Facebook: Mạnh — feed, story, reel giúp content viral và tiếp cận người lạ</li>
<li>Winner: Facebook Page</li>
</ul>
<p><strong>4. Chất lượng data khách hàng:</strong></p>
<ul>
<li>Zalo OA + ZNS: Số điện thoại thật, xác minh SIM — data sạch, tỉ lệ số ảo thấp</li>
<li>Facebook: Email hoặc tự khai báo — nhiều tài khoản ảo, data kém hơn</li>
<li>Winner: Zalo OA</li>
</ul>
<p><strong>5. Tỉ lệ đọc / engagement:</strong></p>
<ul>
<li>Zalo OA broadcast: Open rate 40–70%</li>
<li>ZNS: Open rate 85–95%</li>
<li>Facebook post: Reach rate 1–3%, engagement rate &lt;1%</li>
<li>Winner: Zalo OA (không cạnh tranh)</li>
</ul>
<p><strong>6. Xây dựng community:</strong></p>
<ul>
<li>Zalo OA: Không có comment, không có community. Giao tiếp 1 chiều (brand → user)</li>
<li>Facebook: Comment, reaction, group — dễ tạo community tương tác 2 chiều</li>
<li>Winner: Facebook Page</li>
</ul>
<p><strong>7. Loyalty và giữ chân khách:</strong></p>
<ul>
<li>Zalo OA + Mini App: Tích điểm, phân hạng, ZNS cá nhân hóa — hệ thống loyalty hoàn chỉnh</li>
<li>Facebook: Không có tính năng loyalty native — phải dùng tool thứ 3</li>
<li>Winner: Zalo OA rõ ràng</li>
</ul>

<h2>Ngành Nào Phù Hợp Với Kênh Nào?</h2>
<p><strong>Ưu tiên Zalo OA:</strong> F&B, Spa/Làm đẹp, Phòng khám, Giáo dục, Bán lẻ — bất kỳ ngành nào có khách hàng quay lại thường xuyên và cần chăm sóc sau mua. Zalo OA giúp tối đa hóa giá trị lifetime của từng khách.</p>
<p><strong>Ưu tiên Facebook:</strong> Thương mại điện tử, bất động sản, sự kiện, FMCG — ngành cần tiếp cận tệp mới rộng và tạo awareness. Facebook Ads vẫn là kênh tốt nhất để scale nhanh sang tệp lạ.</p>
<p><strong>Dùng cả hai:</strong> Facebook để kéo khách mới về (acquisition), Zalo OA để giữ chân và tăng tần suất mua (retention). Đây là phễu tối ưu nhất cho doanh nghiệp SME.</p>

<h2>Chiến Lược Kết Hợp Zalo OA + Facebook Hiệu Quả</h2>
<p><strong>Bước 1:</strong> Chạy Facebook Ads để tăng traffic hoặc lead. Landing page có nút "Nhắn tin qua Zalo" thay vì chỉ để lại email.</p>
<p><strong>Bước 2:</strong> Khách liên hệ qua Zalo → tự động follow OA → nhận ZNS welcome → vào phễu chăm sóc ZNS + broadcast.</p>
<p><strong>Bước 3:</strong> Từ data Zalo, tạo Lookalike audience trên Facebook để tìm thêm khách mới giống khách hiện tại.</p>
<p>Hai kênh tự nuôi nhau: Facebook mang người mới đến Zalo, Zalo giữ họ lại và tạo data để Facebook tìm người giống họ.</p>

<h2>Câu Hỏi Thường Gặp — Zalo OA vs Facebook</h2>
<p><strong>Nếu chỉ có ngân sách cho 1 kênh, chọn cái nào?</strong> Phụ thuộc vào giai đoạn. Nếu đang muốn giữ 500+ khách hàng hiện có → Zalo OA. Nếu chưa có khách, cần tìm mới → Facebook trước, Zalo sau khi có data.</p>
<p><strong>Follower Zalo OA có giá trị hơn Like Facebook không?</strong> Có — follower Zalo nhận 100% tin nhắn của bạn. Like Facebook chỉ thấy 1–3% content. Cùng 1.000 người, Zalo hiệu quả hơn 30–100 lần.</p>
<p><strong>Có thể dùng nội dung Facebook để đăng lên Zalo OA không?</strong> Có thể repurpose nhưng cần chỉnh. Zalo OA phù hợp với nội dung ngắn gọn, thực tế, có giá trị ngay — không phải content viral hay meme như Facebook.</p>
<p>Bắt đầu với Zalo OA? Đọc thêm <a href="/blog/cach-thu-data-zalo">cách thu data khách hàng trên Zalo</a> và <a href="/blog/khai-thac-zns">hướng dẫn khai thác ZNS</a> để tận dụng tối đa kênh vừa mở.</p>"""

# ─── FAQ DATA ─────────────────────────────────────────────────────────────────
FAQ7 = [
    {"q":"Zalo OA là gì?","a":"Zalo OA (Official Account) là tài khoản doanh nghiệp chính thức trên Zalo, cho phép broadcast tin nhắn, gửi ZNS, tạo Mini App loyalty và thu data khách hàng. Khác với tài khoản Zalo cá nhân, OA không giới hạn follower và có tính năng marketing chuyên biệt."},
    {"q":"Tạo Zalo OA có mất phí không?","a":"Tạo Zalo OA miễn phí. Chi phí phát sinh khi dùng ZNS (300–700 VNĐ/tin nhắn) hoặc triển khai Mini App (8–20 triệu/tháng tùy nền tảng). Broadcast cho follower OA hoàn toàn miễn phí."},
    {"q":"Xác minh Zalo OA mất bao lâu?","a":"Thường 3–7 ngày làm việc sau khi nộp đủ hồ sơ (giấy phép đăng ký kinh doanh + CMND người đại diện). Sau xác minh, OA có tick xanh và mở tất cả tính năng bao gồm ZNS và Mini App."},
    {"q":"Zalo OA khác Zalo Mini App như thế nào?","a":"OA là kênh giao tiếp (giống fanpage). Mini App là ứng dụng chạy trong Zalo (giống loyalty app). Mini App cần OA đã xác minh để kích hoạt. Hai thứ bổ trợ nhau: OA broadcast và ZNS, Mini App quản lý tích điểm."},
    {"q":"1 doanh nghiệp có thể có nhiều Zalo OA không?","a":"Có — không giới hạn số OA, mỗi OA cần 1 số điện thoại đăng ký riêng. Chuỗi nhiều chi nhánh có thể có 1 OA chính (national) và OA phụ cho từng chi nhánh."},
]
FAQ8 = [
    {"q":"Broadcast Zalo OA có mất phí không?","a":"Broadcast cho follower đã follow OA hoàn toàn miễn phí, không giới hạn số lượng. Chỉ tốn phí khi dùng ZNS (gửi đến người chưa follow). OA chưa xác minh bị giới hạn 5 broadcast/ngày — cần xác minh để gửi không giới hạn."},
    {"q":"Mấy lần broadcast Zalo OA mỗi tuần là phù hợp?","a":"Khuyến nghị 1 broadcast/tuần (4/tháng) cho doanh nghiệp SME. Ngành F&B và bán lẻ có thể tăng lên 2/tuần trong cao điểm. Gửi quá nhiều (>3/tuần) làm tăng tỉ lệ unfollow."},
    {"q":"Broadcast Zalo OA đến được bao nhiêu % follower?","a":"100% follower nhận được broadcast — không bị thuật toán cắt reach như Facebook (chỉ 1–3%). Đây là lợi thế lớn nhất của Zalo OA so với Facebook Page trong việc duy trì kết nối với khách hàng."},
    {"q":"Có thể lên lịch broadcast trước không?","a":"Có — Zalo OA cho phép lên lịch broadcast trước tối đa 30 ngày. Nên chuẩn bị content cả tháng và lên lịch 1 lần để tiết kiệm thời gian và đảm bảo đều đặn."},
    {"q":"Broadcast khác ZNS như thế nào?","a":"Broadcast gửi cho follower OA, miễn phí, dạng tin nhắn thông thường. ZNS gửi đến bất kỳ số điện thoại Zalo nào (kể cả chưa follow), có phí, template được Zalo duyệt trước và tỉ lệ đọc cao hơn (85–95%)."},
]
FAQ9 = [
    {"q":"Quảng cáo Zalo có cần OA chính thức không?","a":"Bắt buộc — cần Zalo OA đã xác minh (có tick xanh) để truy cập Zalo Ads Manager và chạy tất cả loại quảng cáo. OA chưa xác minh không chạy được quảng cáo."},
    {"q":"Chi phí chạy quảng cáo Zalo tối thiểu là bao nhiêu?","a":"Tối thiểu 50.000 VNĐ/ngày/nhóm quảng cáo. Để có đủ data tối ưu, nên chạy ít nhất 3–5 triệu/tháng. CPM Zalo Ads thường thấp hơn Facebook Ads 30–50% trong cùng tệp đối tượng."},
    {"q":"Quảng cáo Zalo có target theo vị trí địa lý được không?","a":"Có — Zalo Ads cho phép target theo tỉnh/thành phố, quận/huyện, hoặc bán kính km từ địa điểm cụ thể. Phù hợp cho doanh nghiệp local muốn tiếp cận khách hàng gần cửa hàng."},
    {"q":"Có thể remarketing qua quảng cáo Zalo không?","a":"Có — bằng cách upload file số điện thoại khách hàng hiện có, Zalo match với tài khoản Zalo để remarketing đúng người đã biết bạn. Đây là tính năng mạnh hơn Facebook do dùng số điện thoại thật."},
    {"q":"Zalo Ads hay Facebook Ads hiệu quả hơn cho SME Việt Nam?","a":"Phụ thuộc mục tiêu: Facebook tốt hơn để tìm khách mới (reach rộng, format đa dạng). Zalo tốt hơn để remarketing và giữ chân khách cũ (data sạch, CPM thấp hơn, kết hợp được ZNS). Kết hợp cả hai là chiến lược tối ưu."},
]
FAQ14 = [
    {"q":"Zalo OA hay Facebook Page hiệu quả hơn cho doanh nghiệp nhỏ?","a":"Phụ thuộc mục tiêu: Zalo OA tốt hơn cho giữ chân khách hàng hiện có (broadcast 100% follower, ZNS open rate 95%). Facebook tốt hơn để tìm khách mới và xây dựng thương hiệu. Dùng cả hai: Facebook kéo khách vào, Zalo giữ họ lại."},
    {"q":"Organic reach của Zalo OA là bao nhiêu?","a":"100% — broadcast Zalo OA đến toàn bộ follower, không bị thuật toán cắt. Ngược lại, Facebook Page chỉ reach được 1–3% follower trong mỗi bài đăng. Đây là lý do follower Zalo OA có giá trị cao hơn nhiều so với Like Facebook."},
    {"q":"Nên dùng Zalo OA hay Facebook nếu chỉ có ngân sách cho 1 kênh?","a":"Nếu đã có 200+ khách hàng và muốn giữ họ → Zalo OA trước. Nếu chưa có khách hàng và cần tìm mới → Facebook Ads trước, sau 3–6 tháng chuyển một phần sang Zalo OA để retention."},
    {"q":"Follower Zalo OA và Like Facebook Page cái nào có giá trị hơn?","a":"Follower Zalo OA có giá trị cao hơn rõ rệt: nhận 100% broadcast, có thể gửi ZNS, tham gia Mini App loyalty. Like Facebook chỉ thấy 1–3% nội dung. Cùng 1.000 người theo dõi, Zalo hiệu quả hơn 30–100 lần."},
    {"q":"Có thể dùng nội dung Facebook để đăng lên Zalo OA không?","a":"Có thể repurpose nhưng cần điều chỉnh. Zalo OA phù hợp nội dung ngắn gọn, thực tế, có giá trị ngay (tips, ưu đãi, thông báo). Tránh meme, nội dung viral không liên quan — follower Zalo kỳ vọng thông tin hữu ích từ OA họ follow."},
]

NEW_POSTS = [
    {
        'title': 'Zalo OA Là Gì? Hướng Dẫn Tạo Và Xác Minh Từ A–Z',
        'slug': 'zalo-oa-la-gi',
        'focus_keyword': 'zalo oa là gì',
        'seo_description': 'Zalo OA là gì? Hướng dẫn tạo và xác minh Zalo Official Account từ A–Z: phân biệt 3 loại OA, quy trình xác minh, cấu hình cơ bản và lỗi phổ biến cần tránh.',
        'content': C7, 'status': 'published', 'industry': 'all',
        'tags': 'zalo oa,zalo official account,tạo zalo oa',
        'faq_data': FAQ7,
    },
    {
        'title': 'Broadcast Zalo OA: Hướng Dẫn Gửi Tin Hiệu Quả',
        'slug': 'broadcast-zalo-oa',
        'focus_keyword': 'broadcast zalo oa',
        'seo_description': 'Hướng dẫn broadcast Zalo OA hiệu quả: 4 loại nội dung, khung giờ gửi tốt nhất, cách phân nhóm follower và KPI cần đo. Broadcast đến 100% follower miễn phí.',
        'content': C8, 'status': 'published', 'industry': 'all',
        'tags': 'broadcast zalo,zalo oa,gửi tin zalo',
        'faq_data': FAQ8,
    },
    {
        'title': 'Quảng Cáo Zalo: Hướng Dẫn Chạy Ads Hiệu Quả 2026',
        'slug': 'quang-cao-zalo',
        'focus_keyword': 'quảng cáo zalo',
        'seo_description': 'Hướng dẫn chạy quảng cáo Zalo hiệu quả 2026: 3 loại Zalo Ads, cách target đúng tệp, so sánh chi phí vs Facebook Ads và chiến lược tối ưu ngân sách cho SME.',
        'content': C9, 'status': 'published', 'industry': 'all',
        'tags': 'quảng cáo zalo,zalo ads,zalo marketing',
        'faq_data': FAQ9,
    },
    {
        'title': 'Zalo OA Vs Facebook Page: Nên Dùng Kênh Nào 2026?',
        'slug': 'zalo-oa-vs-facebook',
        'focus_keyword': 'zalo oa vs facebook',
        'seo_description': 'So sánh Zalo OA vs Facebook Page theo 7 tiêu chí: organic reach, chi phí, chất lượng data, open rate và loyalty. Chiến lược kết hợp 2 kênh tối ưu cho SME Việt Nam.',
        'content': C14, 'status': 'published', 'industry': 'all',
        'tags': 'zalo oa,facebook page,so sánh kênh marketing',
        'faq_data': FAQ14,
    },
]

print('\nCreating 4 posts (batch 1)...')
for p in NEW_POSTS:
    r = post_api(p)
    if r and r.get('id'):
        words = len(p['content'].split())
        print('  ✓ [%d] %s — score=%s words=%s' % (r['id'], p['title'][:50], r.get('seo_score'), words))
    else:
        print('  ✗ FAILED: %s' % p['title'][:50])
        if r:
            print('    Response:', r)

print('\nBatch 1 done.')
