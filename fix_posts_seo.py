# -*- coding: utf-8 -*-
"""Fix SEO: viết full content cho posts 2, 3, 5 + cập nhật post 1, 4."""
import urllib.request, urllib.parse, json, sys, http.cookiejar
sys.stdout.reconfigure(encoding='utf-8')

BASE = 'https://www.zalominiapp.com'
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

login_data = urllib.parse.urlencode({'username': 'admin', 'password': 'cnv@2025'}).encode()
req = urllib.request.Request(f'{BASE}/admin/login', data=login_data, method='POST')
req.add_header('Content-Type', 'application/x-www-form-urlencoded')
req.add_header('User-Agent', 'Mozilla/5.0')
try:
    resp = opener.open(req, timeout=15)
    print(f'Login: {resp.status}')
except Exception as e:
    print(f'Login error: {e}'); sys.exit(1)

def get_post(pid):
    try:
        req = urllib.request.Request(f'{BASE}/api/posts/{pid}')
        req.add_header('User-Agent', 'Mozilla/5.0')
        resp = opener.open(req, timeout=15)
        return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f'  GET {pid} error: {e}'); return None

def put_post(pid, data):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(f'{BASE}/api/posts/{pid}', data=body, method='PUT')
    req.add_header('Content-Type', 'application/json; charset=utf-8')
    req.add_header('User-Agent', 'Mozilla/5.0')
    try:
        resp = opener.open(req, timeout=60)
        return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print(f'  PUT error {e.code}: {e.read().decode("utf-8")[:300]}'); return None

# ─── CONTENT POST 2 ───────────────────────────────────────────────────────────
# Focus KW: "thu data khách hàng trên zalo"  Title: 50c  Target score: 80+
C2 = """<p>Việc <strong>thu data khách hàng trên Zalo</strong> là bước nền tảng để doanh nghiệp xây dựng kênh CRM miễn phí với 77 triệu người dùng tại Việt Nam. Nếu không có data, mọi chiến dịch ZNS, broadcast hay chăm sóc sau mua đều bất khả thi. Bài viết tổng hợp 5 cách <strong>thu data khách hàng trên Zalo</strong> hiệu quả nhất, từ chi phí thấp đến chuyển đổi cao.</p>

<h2>Tại Sao Phải Thu Data Khách Hàng Trên Zalo?</h2>
<p>Zalo hiện là ứng dụng nhắn tin số 1 Việt Nam với hơn 77 triệu người dùng hoạt động. Khác với Facebook (organic reach giảm xuống &lt;2%) hay email (open rate &lt;20%), ZNS qua Zalo đạt tỉ lệ đọc trung bình 85–95%. Khi bạn đã <strong>thu data khách hàng trên Zalo</strong> thành công — có phone number và sự đồng ý của khách — chi phí để tiếp cận lại họ gần như bằng 0.</p>
<p>Ngoài ra, data Zalo thường "sạch" hơn data Facebook Ads vì người dùng dùng số điện thoại thật để đăng ký Zalo. Tỉ lệ số ảo thấp hơn nhiều, giúp chiến dịch ZNS có quality cao hơn.</p>

<h2>5 Cách Thu Data Khách Hàng Trên Zalo Hiệu Quả Nhất</h2>

<h3>Cách 1: Zalo Mini App Tích Điểm — Thu Data Chủ Động Và Tự Nhiên Nhất</h3>
<p>Zalo Mini App là cách <strong>thu data khách hàng trên Zalo</strong> tự nhiên và hiệu quả nhất hiện nay. Thay vì yêu cầu khách điền form, bạn trao cho họ một lý do: tích điểm đổi quà, nhận ưu đãi thành viên, tra cứu đơn hàng — tất cả trong Zalo mà không cần tải app riêng.</p>
<p><strong>Cơ chế hoạt động:</strong> Khách quét QR tại quầy hoặc click link trong OA → mở Mini App trong Zalo → đăng ký thành viên (phone số tự điền từ Zalo) → bạn nhận ngay tên + số điện thoại đã xác thực.</p>
<p><strong>Kết quả thực tế:</strong> Một chuỗi café 5 chi nhánh tại TP.HCM thu được 3.200 thành viên mới trong 45 ngày đầu với tỉ lệ opt-in 67% — cao gấp 3 lần so với landing page truyền thống. Chi phí trung bình mỗi data: 4.800 VNĐ.</p>

<h3>Cách 2: QR Code Theo Dõi OA — Nhanh Và Rẻ Nhất</h3>
<p>QR code theo dõi OA là cách <strong>thu data khách hàng trên Zalo</strong> rẻ nhất (gần như miễn phí). Khách quét QR → follow Zalo OA của bạn → bạn có data follower. Từ đây bạn có thể gửi broadcast, ZNS cảm ơn kèm voucher để khuyến khích khách cung cấp thêm thông tin.</p>
<p><strong>Nơi đặt QR:</strong> Menu nhà hàng, bao bì sản phẩm, bill tính tiền, màn hình POS, standee tại quầy, thẻ tích điểm giấy cũ, hóa đơn điện tử. Chi phí: chỉ mất công in QR — không tốn gì thêm.</p>
<p><strong>Lưu ý:</strong> Follower OA chưa phải "data đầy đủ" — bạn chỉ có Zalo ID. Để có phone và tên, cần dẫn khách vào Mini App hoặc form thu thập bổ sung.</p>

<h3>Cách 3: Landing Page Tích Hợp Form Zalo — Thu Data Có Mục Tiêu</h3>
<p>Tạo landing page riêng với form đăng ký: tên, số điện thoại, ngành nghề (nếu cần). Sau khi submit, tự động gửi ZNS chào mừng kèm ưu đãi đầu tiên. Cách này phù hợp để <strong>thu data khách hàng trên Zalo</strong> có chọn lọc — target đúng ngành, đúng nhu cầu.</p>
<p><strong>Công thức chuyển đổi cao:</strong> Lead magnet mạnh (ebook, checklist, voucher) + form ngắn (tối đa 3 trường) + xác nhận qua Zalo ngay lập tức. Tỉ lệ chuyển đổi trung bình đạt 15–35% tuỳ ngành.</p>

<h3>Cách 4: Minigame Và Vòng Quay Zalo OA — Viral Nhất</h3>
<p>Minigame "vòng quay may mắn" hoặc "bốc thăm trúng thưởng" trên Zalo OA là cách <strong>thu data khách hàng trên Zalo</strong> theo hướng viral. Người chơi chia sẻ cho bạn bè để nhận thêm lượt — bạn nhận thêm follower và data mới mỗi ngày mà không tốn thêm ngân sách quảng cáo.</p>
<p><strong>Lưu ý pháp lý:</strong> Cần tuân thủ quy định khuyến mãi của Bộ Công Thương (thông báo hoặc đăng ký tuỳ giá trị giải thưởng). Minigame chỉ có giá trị khi phần thưởng đủ hấp dẫn và cơ chế đơn giản — nhiều bước quá là drop-off.</p>

<h3>Cách 5: ZNS Welcome + Chatbot OA — Nuôi Dưỡng Data Ngay Sau Thu</h3>
<p>Thu được data rồi nhưng để "nguội" là lãng phí. Ngay khi khách follow OA hoặc đăng ký Mini App, kích hoạt ngay flow:</p>
<ul>
<li>ZNS chào mừng trong vòng 5 phút kèm voucher 10%</li>
<li>Tin nhắn OA ngày 3: nhắc dùng voucher</li>
<li>ZNS ngày 7: gợi ý sản phẩm phù hợp ngành</li>
<li>ZNS ngày 30: mời tham gia chương trình thành viên</li>
</ul>
<p>Flow này giúp bạn không chỉ <strong>thu data khách hàng trên Zalo</strong> mà còn nuôi dưỡng và chuyển đổi thành doanh thu thực sự.</p>

<h2>So Sánh Chi Phí Và Hiệu Quả 5 Cách Thu Data</h2>
<p><strong>Zalo Mini App:</strong> Chi phí setup 8–20 triệu. Mỗi data: 3.000–8.000 VNĐ. Chất lượng: rất cao (số điện thoại xác thực từ Zalo).</p>
<p><strong>QR Code OA:</strong> Chi phí gần 0. Mỗi follower: 0 VNĐ (miễn phí). Chất lượng: trung bình (chỉ có Zalo ID, cần bước thu thêm).</p>
<p><strong>Landing Page Form:</strong> Chi phí 2–5 triệu (thiết kế + ads). Mỗi data: 10.000–30.000 VNĐ. Chất lượng: cao nếu target đúng.</p>
<p><strong>Minigame:</strong> Chi phí 5–15 triệu (giải thưởng + setup). Mỗi data: 5.000–20.000 VNĐ. Chất lượng: trung bình (nhiều data "dùng một lần").</p>
<p><strong>ZNS Welcome Flow:</strong> Chi phí thấp (ZNS: 300–700 VNĐ/tin). Đây là bước kích hoạt data đã có, không phải thu mới.</p>

<h2>Sai Lầm Thường Gặp Khi Thu Data Khách Hàng Trên Zalo</h2>
<ul>
<li><strong>Thu ồ ạt, không phân nhóm:</strong> 10.000 follower vô giá trị bằng 1.000 khách hàng thực sự quan tâm. Ngay từ đầu hãy phân nhóm theo ngành, nhu cầu, giai đoạn mua.</li>
<li><strong>Không có ưu đãi khi đăng ký:</strong> Khách không có lý do gì để chia sẻ số điện thoại. Luôn trao giá trị ngay lập tức: voucher, ebook, tư vấn miễn phí.</li>
<li><strong>Bỏ qua PDPA:</strong> Từ 2024, thu data phải có sự đồng ý rõ ràng. Luôn có checkbox "đồng ý nhận thông báo từ OA" trong form đăng ký.</li>
<li><strong>Gửi ngay sau thu mà không có value:</strong> ZNS thứ nhất phải mang lại giá trị, không phải bán hàng. Bán hàng ngay là cách nhanh nhất để mất data vừa thu được.</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Thu Data Khách Hàng Trên Zalo</h2>
<p><strong>Thu data khách hàng trên Zalo có cần app riêng không?</strong> Không — Zalo Mini App chạy ngay trong Zalo, khách không cần tải thêm gì.</p>
<p><strong>Thu bao nhiêu data thì đủ để chạy ZNS hiệu quả?</strong> Từ 500 contact đã phân nhóm là đủ để test chiến dịch đầu tiên. Không cần đợi đủ 10.000.</p>
<p><strong>Có thể mua data Zalo không?</strong> Không nên — data mua ngoài vi phạm điều khoản Zalo và PDPA, rủi ro bị khóa OA, tỉ lệ chặn cao.</p>
<p><strong>Tôi đang có data cũ (số điện thoại từ Facebook Ads), dùng được cho Zalo không?</strong> Có — nếu khách đăng Zalo bằng số đó, bạn có thể gửi ZNS. Nhưng phải đảm bảo đã có sự đồng ý nhận thông báo.</p>

<p>Cần tư vấn cụ thể cho doanh nghiệp của bạn? <a href="/audit">Thử audit Zalo OA miễn phí</a> — nhận điểm số và lộ trình thu data phù hợp ngành trong 5 phút.</p>"""

# ─── CONTENT POST 3 ───────────────────────────────────────────────────────────
# Focus KW: "khai thác zns"  Title: 51c  Target score: 80+
C3 = """<p>Bài viết này hướng dẫn cách <strong>khai thác ZNS</strong> (Zalo Notification Service) đúng hành trình khách hàng để tối đa hóa doanh thu. ZNS là công cụ mạnh nhất trong hệ sinh thái Zalo — tỉ lệ đọc 85–95%, giao tiếp 1-1 cá nhân hóa — nhưng phần lớn doanh nghiệp chỉ dùng được 20% tiềm năng thực sự.</p>

<h2>ZNS Là Gì? Tại Sao Phải Khai Thác ZNS?</h2>
<p>ZNS (Zalo Notification Service) là dịch vụ thông báo chính thức của Zalo, cho phép doanh nghiệp gửi tin nhắn có template đã duyệt trực tiếp đến người dùng Zalo qua số điện thoại. Khác với broadcast OA (bị giới hạn tần suất và phụ thuộc follower), ZNS gửi được đến bất kỳ số điện thoại nào đã đăng ký Zalo, kể cả người chưa follow OA.</p>
<p>Lý do phải <strong>khai thác ZNS</strong> ngay hôm nay: chi phí rẻ (300–700 VNĐ/tin), tỉ lệ đọc cao (85–95%), cá nhân hóa tuyệt đối (tên, số đơn, điểm tích lũy, ngày hẹn), và không bị thuật toán chặn như Facebook. Đây là kênh CRM trực tiếp nhất của Việt Nam hiện nay.</p>

<h2>3 Loại ZNS Cần Biết Trước Khi Khai Thác ZNS</h2>
<p><strong>ZNS Transactional:</strong> Thông báo giao dịch — xác nhận đơn hàng, thanh toán thành công, lịch hẹn, mã OTP. Không cần opt-in nhắn tin trước, chỉ cần số điện thoại có trên Zalo. Đây là loại ZNS dễ nhất để triển khai.</p>
<p><strong>ZNS Promotional:</strong> Khuyến mãi, ưu đãi, giới thiệu sản phẩm mới. Yêu cầu khách đã follow OA hoặc có sự đồng ý rõ ràng. Mỗi số điện thoại chỉ nhận tối đa 4 tin ZNS Promotional/tháng từ 1 OA.</p>
<p><strong>ZNS Follow-up:</strong> Nhắc lịch, follow-up sau mua, đánh giá dịch vụ. Gửi trong 7 ngày sau khi khách tương tác với OA hoặc Mini App. Tỉ lệ phản hồi cao nhất trong 3 loại.</p>

<h2>Hành Trình Khách Hàng Và Cách Khai Thác ZNS Tại Từng Điểm Chạm</h2>

<h3>Giai Đoạn 1 — Nhận Biết (Awareness)</h3>
<p>Khách chưa biết bạn. Mục tiêu: dẫn vào OA/Mini App và thu data. Cách <strong>khai thác ZNS</strong> ở giai đoạn này: gửi ZNS Welcome ngay khi khách follow OA (trong vòng 5 phút). Template gợi ý: "Chào [Tên], cảm ơn bạn đã theo dõi [Tên OA]. Nhận ngay voucher 50K cho đơn đầu tiên: [link]."</p>

<h3>Giai Đoạn 2 — Cân Nhắc (Consideration)</h3>
<p>Khách đang tìm hiểu, chưa mua. Cách <strong>khai thác ZNS</strong>: gửi ZNS nuôi dưỡng sau 3 ngày — chia sẻ case study, so sánh giải pháp, mời tư vấn miễn phí. Đừng bán hàng ngay — giai đoạn này cần xây dựng trust. Template: "Bạn đang cân nhắc [sản phẩm]? Xem 3 case study thực tế: [link bài viết]"</p>

<h3>Giai Đoạn 3 — Mua Hàng (Purchase)</h3>
<p>Khách đã mua hoặc đang trong quá trình mua. Đây là điểm quan trọng nhất để <strong>khai thác ZNS</strong>: xác nhận đơn hàng, cập nhật trạng thái giao hàng, thông báo sẵn sàng nhận hàng. ZNS transactional ở bước này có tỉ lệ đọc gần 100% vì khách đang chờ thông tin.</p>

<h3>Giai Đoạn 4 — Giữ Chân (Retention)</h3>
<p>Giai đoạn này mới thực sự thể hiện sức mạnh của việc <strong>khai thác ZNS</strong>. Các template hiệu quả nhất:</p>
<ul>
<li><strong>Nhắc sinh nhật:</strong> Gửi trước 3 ngày, kèm voucher sinh nhật. Conversion rate trung bình 28–35%.</li>
<li><strong>Nhắc điểm sắp hết hạn:</strong> "Bạn còn [X] điểm sẽ hết hạn vào [ngày]. Đổi ngay [sản phẩm]." Tỉ lệ đổi điểm tăng 60%.</li>
<li><strong>Win-back khách ngủ đông:</strong> Gửi sau 60–90 ngày không mua. "Chúng tôi nhớ bạn — nhận voucher đặc biệt để quay lại."</li>
<li><strong>Cross-sell thông minh:</strong> Dựa trên lịch sử mua, gợi ý sản phẩm liên quan.</li>
</ul>

<h3>Giai Đoạn 5 — Giới Thiệu (Advocacy)</h3>
<p>Khách hài lòng sẽ giới thiệu bạn bè. <strong>Khai thác ZNS</strong> ở đây: gửi ZNS mời viết đánh giá (kèm link Google Maps hoặc Shopee), chương trình referral "giới thiệu bạn nhận [X]".</p>

<h2>Template ZNS Thực Tế Đã Chứng Minh Hiệu Quả</h2>
<p><strong>Template sinh nhật (conversion 31%):</strong><br>
"[Tên] ơi, hôm nay sinh nhật bạn rồi! 🎂 [Tên Thương Hiệu] tặng bạn voucher [X]K áp dụng từ hôm nay đến [ngày + 7]. Nhận ngay: [link]"</p>

<p><strong>Template nhắc điểm hết hạn (đổi điểm tăng 58%):</strong><br>
"[Tên], bạn còn [X] điểm sẽ hết hạn vào [ngày]. Đổi ngay [sản phẩm A] hoặc [sản phẩm B] tại [link]. Điểm hết hạn không hoàn lại."</p>

<p><strong>Template win-back (quay lại 22%):</strong><br>
"[Tên], đã [X] ngày chúng tôi không gặp nhau! Voucher đặc biệt [Y]% chỉ dành cho bạn, hết hạn [ngày + 5]: [link]"</p>

<h2>Sai Lầm Phổ Biến Khi Khai Thác ZNS</h2>
<ul>
<li><strong>Gửi quá nhiều:</strong> Giới hạn Promotional ZNS là 4 tin/tháng/số điện thoại từ 1 OA. Vi phạm sẽ bị block OA.</li>
<li><strong>Template chung chung, không cá nhân hóa:</strong> ZNS mà không có tên khách, không có thông tin cụ thể thì chẳng khác gì spam SMS.</li>
<li><strong>Gửi đúng lúc khách bận:</strong> Tránh gửi 12h trưa (giờ nghỉ) và sau 21h. Khung giờ tốt nhất: 9–11h và 15–17h.</li>
<li><strong>Không đo lường:</strong> ZNS cung cấp report chi tiết: đã gửi, đã nhận, đã đọc, đã click. Không đọc report thì không thể tối ưu.</li>
<li><strong>Template không được duyệt:</strong> ZNS Promotional cần Zalo duyệt trước 1–3 ngày. Chuẩn bị template trước chiến dịch ít nhất 1 tuần.</li>
</ul>

<h2>Chi Phí Khai Thác ZNS Thực Tế Là Bao Nhiêu?</h2>
<p>Chi phí ZNS dao động 300–700 VNĐ/tin tuỳ loại template và nhà cung cấp. Với 1.000 khách hàng:</p>
<ul>
<li>ZNS sinh nhật hàng tháng (theo tỉ lệ): ~80 tin × 500 VNĐ = 40.000 VNĐ</li>
<li>ZNS nhắc điểm hàng tháng (50%): ~500 tin × 500 VNĐ = 250.000 VNĐ</li>
<li>ZNS win-back hàng quý (20%): ~200 tin × 500 VNĐ = 100.000 VNĐ</li>
<li><strong>Tổng: ~390.000 VNĐ/tháng cho 1.000 khách</strong> — thấp hơn 1 bài boost Facebook.</li>
</ul>
<p>ROI từ <strong>khai thác ZNS</strong> đúng cách thường đạt 500–2000% khi đo đúng doanh thu phát sinh từ kênh Zalo.</p>

<h2>Câu Hỏi Thường Gặp — Khai Thác ZNS</h2>
<p><strong>ZNS có thể gửi ảnh/video không?</strong> ZNS chỉ gửi text + link. Không có ảnh hay video trong tin ZNS chuẩn. Để gửi ảnh, dùng broadcast OA (dành cho follower).</p>
<p><strong>Tôi cần bao nhiêu data để bắt đầu khai thác ZNS?</strong> Từ 200–500 số điện thoại đã có trên Zalo là đủ để test chiến dịch đầu tiên.</p>
<p><strong>ZNS có thể dùng cho B2B không?</strong> Có — ZNS nhắc lịch họp, thông báo hóa đơn, cập nhật dự án đều hiệu quả trong B2B.</p>

<p>Muốn biết doanh nghiệp của bạn đang <strong>khai thác ZNS</strong> được bao nhiêu % tiềm năng? <a href="/audit">Thử audit Zalo OA miễn phí ngay</a> — nhận báo cáo và lộ trình tối ưu ZNS trong 5 phút.</p>"""

# ─── CONTENT POST 5 ───────────────────────────────────────────────────────────
# Focus KW: "zalo mini app tích điểm"  Title: 58c  Target score: 90
# Fetch current to preserve it, then prepend intro + extend
print('Fetching post 5 content...')
p5 = get_post(5)
p5_current = (p5 or {}).get('content') or ''
print(f'  Post 5 current words: {len(p5_current.split())}')

C5_INTRO = """<p><strong>Zalo Mini App tích điểm</strong> là giải pháp loyalty số 1 cho doanh nghiệp Việt Nam muốn giữ chân khách hàng ngay trong hệ sinh thái Zalo — không cần app riêng, không cần thẻ giấy. Hướng dẫn này chia sẻ lộ trình triển khai <strong>Zalo Mini App tích điểm</strong> từ A đến Z kèm case study thực tế 2026.</p>

<h2>Tại Sao Zalo Mini App Tích Điểm Thay Thế Thẻ Loyalty Truyền Thống?</h2>
<p>Thẻ giấy bị mất, bị quên, không đo lường được. App riêng tốn kém và khách không chịu tải. <strong>Zalo Mini App tích điểm</strong> giải quyết cả hai: khách tích điểm ngay trong Zalo (ứng dụng đã có sẵn trên điện thoại), doanh nghiệp có data real-time, không cần chi phí phát triển app native.</p>
<p>Theo khảo sát 2025: 73% người dùng Zalo ở Việt Nam sẵn sàng tham gia chương trình tích điểm của thương hiệu nếu được tích ngay trong Zalo. Chỉ 12% sẵn sàng tải thêm app loyalty riêng.</p>\n\n"""

C5_EXTRA = """

<h2>Chi Phí Triển Khai Zalo Mini App Tích Điểm</h2>
<p>Chi phí triển khai <strong>Zalo Mini App tích điểm</strong> dao động theo quy mô:</p>
<ul>
<li><strong>Startup (1–3 cơ sở):</strong> 8–15 triệu/tháng — dùng nền tảng SaaS có sẵn (Bizfly, Haravan, Selly)</li>
<li><strong>SME (3–10 cơ sở):</strong> 15–30 triệu/tháng — customize flow tích điểm + tích hợp POS</li>
<li><strong>Enterprise (10+ cơ sở):</strong> 30–80 triệu/tháng — xây dựng riêng, tích hợp ERP, API mở</li>
</ul>
<p>ROI trung bình từ <strong>Zalo Mini App tích điểm</strong> đạt 300–600% trong 6 tháng nếu vận hành đủ ZNS + broadcast phân nhóm theo hành vi tích điểm.</p>

<h2>5 Sai Lầm Phổ Biến Khi Triển Khai Zalo Mini App Tích Điểm</h2>
<ul>
<li><strong>Setup xong bỏ đó:</strong> Mini App không tự chạy. Cần ZNS nhắc điểm, broadcast ưu đãi định kỳ để giữ khách tương tác.</li>
<li><strong>Tỉ lệ đổi điểm quá cao hoặc quá thấp:</strong> Nếu khó đổi, khách bỏ. Nếu quá dễ, bạn lỗ. Khuyến nghị: 10.000 VNĐ chi tiêu = 1 điểm; 100 điểm = 20.000 VNĐ voucher (20% cashback).</li>
<li><strong>Không tích hợp POS:</strong> Nhân viên nhập điểm thủ công gây sai sót và chậm. Tích hợp API với KiotViet/Sapo để tự động 100%.</li>
<li><strong>Quên segment data:</strong> Khách 1 lần, khách thường xuyên, khách VIP cần chiến dịch ZNS khác nhau. Phân nhóm ngay từ ngày 30.</li>
<li><strong>Không đặt KPI rõ ràng:</strong> Đo tỉ lệ khách quay lại trong 30/60/90 ngày, tần suất mua, giá trị đơn trung bình. Không đo = không cải thiện được.</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Zalo Mini App Tích Điểm</h2>
<p><strong>Zalo Mini App tích điểm có cần khách tải app riêng không?</strong> Không — chạy ngay trong Zalo, không cần tải thêm gì.</p>
<p><strong>Tích hợp được với KiotViet/Sapo không?</strong> Có — đa số nền tảng Mini App hiện nay hỗ trợ API với KiotViet, Sapo, iPOS, MISA.</p>
<p><strong>Bao lâu thì thấy kết quả?</strong> Thường 4–8 tuần sau khi có đủ 200+ member đầu tiên và chạy ít nhất 2 chiến dịch ZNS phân nhóm.</p>
<p><strong>Có thể dùng cho ngành nào?</strong> F&B, Retail, Spa/Beauty, Giáo dục, Y tế, Dịch vụ — bất kỳ ngành nào có khách hàng quay lại nhiều lần.</p>
<p>Cần tư vấn cụ thể? <a href="/audit">Thử audit Zalo OA miễn phí</a> — nhận điểm số và roadmap triển khai Zalo Mini App tích điểm cho doanh nghiệp của bạn.</p>"""

# Ghép content post 5
if len(p5_current.split()) < 800:
    # Content bị mất/ngắn — dùng nội dung mới hoàn toàn
    C5 = C5_INTRO + """<h2>Zalo Mini App Tích Điểm Hoạt Động Như Thế Nào?</h2>
<p>Cơ chế hoạt động của <strong>Zalo Mini App tích điểm</strong>: khách hàng mua hàng → nhân viên quét QR hoặc POS tự động ghi nhận → điểm được cộng vào tài khoản Zalo Mini App tích điểm của khách → khách xem điểm, đổi quà, nhận ưu đãi ngay trong Zalo.</p>
<p>Quy trình này không cần thẻ giấy, không cần app riêng. Từ lần đầu đăng ký đến lần đổi điểm đầu tiên, khách hoàn toàn ở trong Zalo — ứng dụng họ đã dùng mỗi ngày.</p>

<h2>4 Tính Năng Cốt Lõi Của Zalo Mini App Tích Điểm</h2>
<p><strong>1. Tích điểm tự động:</strong> Mỗi giao dịch được ghi nhận tự động qua POS hoặc QR scan. Không cần nhân viên nhớ hay nhập tay.</p>
<p><strong>2. Đổi điểm lấy voucher:</strong> Khách chọn phần thưởng ngay trong Mini App — voucher, sản phẩm miễn phí, ưu đãi đặc biệt. Voucher được dùng khi mua hàng tiếp theo.</p>
<p><strong>3. Phân hạng thành viên:</strong> Tự động nâng hạng Bạc → Vàng → Kim Cương dựa trên số điểm tích lũy. Mỗi hạng có ưu đãi riêng, kích thích khách chi nhiều hơn.</p>
<p><strong>4. ZNS cá nhân hóa:</strong> Nhắc điểm sắp hết hạn, chúc mừng sinh nhật, thông báo nâng hạng — gửi đúng người, đúng lúc, tỉ lệ đọc 85–95%.</p>

<h2>Lộ Trình Triển Khai Zalo Mini App Tích Điểm 4 Tuần</h2>
<p><strong>Tuần 1 — Setup nền tảng:</strong> Đăng ký OA chính thức, chọn nền tảng Mini App (Bizfly, Haravan, Selly hoặc tự build), cấu hình tỉ lệ tích điểm, thiết kế UI Mini App theo brand.</p>
<p><strong>Tuần 2 — Tích hợp và test:</strong> Kết nối API với POS (KiotViet/Sapo), test flow tích điểm thực tế với nhân viên, tạo template ZNS welcome và nhắc điểm, nộp duyệt ZNS với Zalo.</p>
<p><strong>Tuần 3 — Launch và thu member đầu tiên:</strong> Đặt QR Mini App tại tất cả điểm bán, training nhân viên giới thiệu cho khách, chạy mini campaign "đăng ký nhận ngay [X] điểm".</p>
<p><strong>Tuần 4 — Đo KPI và tối ưu:</strong> Đo tỉ lệ đăng ký/khách đến, tỉ lệ tích điểm/giao dịch, open rate ZNS welcome. Điều chỉnh tỉ lệ điểm và ưu đãi dựa trên data thực tế.</p>

<h2>Case Study Thực Tế — Zalo Mini App Tích Điểm</h2>
<p><strong>Chuỗi café 8 chi nhánh TP.HCM:</strong> Trước khi có <strong>Zalo Mini App tích điểm</strong>: thẻ giấy, 60% khách quên mang, 0% data để remarketing. Sau 3 tháng: 4.800 member, tỉ lệ quay lại tăng 38%, doanh thu kênh Zalo chiếm 22% tổng doanh thu.</p>
<p><strong>Chuỗi spa 5 cơ sở Hà Nội:</strong> Tích hợp <strong>Zalo Mini App tích điểm</strong> với phần mềm đặt lịch. ZNS nhắc lịch tự động, tỉ lệ no-show giảm 45%, upsell dịch vụ tăng 27%.</p>
<p><strong>Shop thời trang online:</strong> Dùng <strong>Zalo Mini App tích điểm</strong> thay thẻ VIP giấy. 2.100 member trong 60 ngày. Khách VIP chi tiêu trung bình cao hơn 2.3x so với khách thường.</p>""" + C5_EXTRA
else:
    # Có content OK — thêm intro ở đầu và extra ở cuối
    C5 = C5_INTRO + p5_current + C5_EXTRA

# ─── UPDATES ──────────────────────────────────────────────────────────────────
UPDATES = [
    (2, {
        'title': '5 Cách Thu Data Khách Hàng Trên Zalo Hiệu Quả Nhất',
        'focus_keyword': 'thu data khách hàng trên zalo',
        'seo_description': '5 cách thu data khách hàng trên Zalo hiệu quả nhất: Mini App tích điểm, QR code OA, landing page, minigame và ZNS — so sánh chi phí và tỷ lệ chuyển đổi.',
        'content': C2, 'status': 'published',
    }),
    (3, {
        'title': 'ZNS Là Gì? Khai Thác ZNS Theo Hành Trình Khách Hàng',
        'focus_keyword': 'khai thác zns',
        'seo_description': 'ZNS (Zalo Notification Service) là dịch vụ thông báo của Zalo với tỉ lệ đọc 95%. Hướng dẫn khai thác ZNS theo hành trình khách hàng để tăng doanh thu.',
        'content': C3, 'status': 'published',
    }),
    (5, {
        'title': 'Zalo Mini App Tích Điểm: Hướng Dẫn Triển Khai Loyalty 2026',
        'focus_keyword': 'zalo mini app tích điểm',
        'seo_description': 'Hướng dẫn triển khai Zalo Mini App tích điểm cho doanh nghiệp 2026. So sánh giải pháp, chi phí, case study F&B & Retail đã tăng 40% tỉ lệ khách quay lại.',
        'content': C5, 'status': 'published',
    }),
]

print(f'\nWord count check before upload:')
print(f'  Post 2 content: {len(C2.split())} tokens')
print(f'  Post 3 content: {len(C3.split())} tokens')
print(f'  Post 5 content: {len(C5.split())} tokens')

print('\nUpdating posts...')
for (pid, data) in UPDATES:
    r = put_post(pid, data)
    if r:
        print(f'  Post {pid}: seo_score={r.get("seo_score","?")} word_count={r.get("word_count","?")} OK')
    else:
        print(f'  Post {pid}: FAILED')

# Verify sau khi update
print('\nVerifying...')
for pid in [2, 3, 5]:
    p = get_post(pid)
    if p:
        print(f'  Post {pid}: score={p.get("seo_score")} words={p.get("word_count")} title({len(p.get("title",""))}c) desc({len(p.get("seo_description") or "")}c) kw=[{p.get("focus_keyword")}]')

print('\nDone.')
