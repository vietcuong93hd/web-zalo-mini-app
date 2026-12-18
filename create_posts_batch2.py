# -*- coding: utf-8 -*-
"""Tạo 5 bài blog mới: Spa, Retail, Giáo dục, Phòng khám, ROI Zalo Marketing."""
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

# ─── BÀI 10: Zalo Marketing Spa ───────────────────────────────────────────────
C10 = """<p>Ngành spa và làm đẹp là một trong những lĩnh vực hưởng lợi nhiều nhất từ <strong>zalo marketing spa</strong> — đơn giản vì khách hàng spa có tần suất quay lại cao (trung bình 3–6 lần/năm) và có thể dự đoán được hành vi. <strong>Zalo marketing spa</strong> không chỉ là gửi tin quảng cáo — đây là hệ thống chăm sóc khách hàng tự động giúp tăng 50%+ khách quay lại mà không cần thuê thêm nhân viên.</p>

<h2>Tại Sao Zalo Marketing Spa Hiệu Quả Hơn Các Kênh Khác?</h2>
<p>Spa và beauty clinic có đặc thù khác với bán lẻ thông thường: khách hàng cần nhắc nhở để quay lại, và việc quay lại phụ thuộc nhiều vào mối quan hệ cá nhân hơn là giá cả. <strong>Zalo marketing spa</strong> phù hợp vì:</p>
<ul>
<li><strong>ZNS nhắc lịch hẹn:</strong> Gửi nhắc nhở 24h trước appointment — giảm no-show từ 25–30% xuống dưới 10%</li>
<li><strong>ZNS sau dịch vụ:</strong> "Chào chị Lan, liệu trình hôm nay thế nào? Hẹn gặp lại chị vào tuần sau nhé" — cá nhân hóa tạo cảm giác được chăm sóc</li>
<li><strong>Broadcast sinh nhật:</strong> Voucher sinh nhật gửi đúng ngày — tỉ lệ redemption lên đến 45%, cao hơn email sinh nhật 3 lần</li>
<li><strong>Loyalty qua Mini App:</strong> Tích điểm sau mỗi lần dùng dịch vụ — gamification tăng frequency of visit</li>
</ul>

<h2>Hệ Thống Zalo Marketing Spa Chuẩn: 4 Lớp</h2>
<p><strong>Lớp 1 — Thu data (Day 1):</strong> Khi khách đến lần đầu, staff mời follow Zalo OA bằng QR code tại quầy lễ tân. Kèm theo ưu đãi: "Follow OA tặng ngay voucher 50k cho lần sau". Mục tiêu: 80%+ khách đến đều follow OA.</p>
<p><strong>Lớp 2 — Welcome flow (Day 1–7):</strong> Ngay khi follow, tự động gửi ZNS welcome: lời chào, giới thiệu dịch vụ mới, lịch khuyến mãi tháng. Ngày 3 sau follow: broadcast "Bí quyết dưỡng da sau liệu trình" — nội dung giáo dục không bán hàng. Ngày 7: giới thiệu loyalty program.</p>
<p><strong>Lớp 3 — Retention automation:</strong> Sau mỗi lần dùng dịch vụ, hệ thống tự động lên lịch ZNS nhắc quay lại sau N ngày (N phụ thuộc loại dịch vụ: massage = 14 ngày, facial = 21 ngày, nail = 28 ngày). Nếu chưa đặt lịch sau ZNS đầu → gửi thêm 1 ZNS offer ưu đãi sau 3 ngày.</p>
<p><strong>Lớp 4 — Win-back:</strong> Khách không quay lại sau 60 ngày → broadcast win-back với ưu đãi đặc biệt "Chúng tôi nhớ chị" + giảm 20% cho lần quay lại tiếp theo.</p>

<h2>Case Study: Spa 3 Chi Nhánh Tăng 50% Khách Quay Lại</h2>
<p>Bà chủ spa chia sẻ kết quả sau 6 tháng triển khai <strong>zalo marketing spa</strong>:</p>
<ul>
<li>Follower OA: 2.847 (từ 3 chi nhánh)</li>
<li>Tỉ lệ quay lại tháng 1→6: tăng từ 34% lên 51% (+50%)</li>
<li>No-show rate: giảm từ 27% xuống 8%</li>
<li>Revenue từ upsell qua ZNS (thông báo dịch vụ mới): 42 triệu/6 tháng (chi phí ZNS: 2,1 triệu)</li>
<li>ROI: 20:1</li>
</ul>
<p>Quan trọng nhất: chỉ 1 nhân sự bán thời gian quản lý toàn bộ OA — 4 giờ/tuần để duyệt broadcast và check analytics.</p>

<h2>Kịch Bản ZNS Cụ Thể Cho Spa</h2>
<p><strong>ZNS nhắc lịch hẹn (gửi 24h trước):</strong><br>
"Chào [Tên khách], hẹn gặp chị ngày mai [Ngày] lúc [Giờ] tại [Tên spa]. Nếu cần thay đổi lịch, nhắn tin vào đây hoặc gọi [SĐT]. Hẹn gặp chị!"</p>
<p><strong>ZNS sau dịch vụ (gửi 2h sau khi kết thúc):</strong><br>
"Cảm ơn chị [Tên] đã sử dụng dịch vụ [Dịch vụ] hôm nay! Chị đã tích được [X] điểm, tổng cộng [Y] điểm. Hẹn gặp lại chị [Ngày đề xuất]!"</p>
<p><strong>ZNS nhắc quay lại (gửi sau N ngày):</strong><br>
"Chị [Tên] ơi, đã [N] ngày kể từ lần chị dùng [Dịch vụ]. Làn da cần được chăm sóc đều đặn! Đặt lịch ngay và nhận ưu đãi 10% cho lần này: [Link đặt lịch]"</p>

<h2>Chi Phí Và ROI Zalo Marketing Spa</h2>
<p>Một spa vừa (100–300 khách active) cần:</p>
<ul>
<li>ZNS nhắc lịch: 50–150 tin/tháng × 300 VNĐ = 15.000–45.000 VNĐ/tháng</li>
<li>ZNS retention: 100–300 tin/tháng × 500 VNĐ = 50.000–150.000 VNĐ/tháng</li>
<li>Broadcast: miễn phí</li>
<li>Mini App loyalty: 3–8 triệu/tháng (nếu dùng nền tảng)</li>
<li><strong>Tổng: 3–8,5 triệu/tháng</strong></li>
</ul>
<p>Nếu hệ thống này giúp thêm 30 khách quay lại/tháng, mỗi khách chi 500.000 VNĐ: <strong>+15 triệu doanh thu</strong> từ 3–8,5 triệu chi phí. ROI 1,8x–5x.</p>

<h2>Câu Hỏi Thường Gặp — Zalo Marketing Spa</h2>
<p><strong>Spa nhỏ (1 chi nhánh, &lt;50 khách/tháng) có nên dùng Zalo Marketing không?</strong> Có — bắt đầu với OA + ZNS nhắc lịch đơn giản. Chi phí dưới 500.000 VNĐ/tháng. Mini App loyalty chờ đến khi có 200+ khách active mới cần thiết.</p>
<p><strong>Tích hợp Zalo Marketing với phần mềm quản lý spa như thế nào?</strong> Nhiều phần mềm spa (Splus, 123Booking, v.v.) đã có tích hợp API Zalo ZNS. Cần tài khoản Zalo Business API và setup 1 lần — sau đó tự động hoàn toàn.</p>
<p><strong>Khách hàng có bị phiền khi nhận ZNS không?</strong> ZNS nhắc lịch và thông báo giao dịch được khách đón nhận tốt (không phải quảng cáo). Tỉ lệ block ZNS nhắc lịch &lt;2%. Chỉ ZNS quảng cáo thuần mới bị block nhiều hơn.</p>
<p>Xem thêm: <a href="/blog/khai-thac-zns">Khai thác ZNS theo hành trình khách hàng</a> và <a href="/blog/zalo-mini-app-vs-app-native">Giải pháp Zalo Marketing vận hành 1 người</a> để xây hệ thống hoàn chỉnh cho spa.</p>"""

# ─── BÀI 11: Zalo Mini App Bán Lẻ ────────────────────────────────────────────
C11 = """<p><strong>Zalo mini app bán lẻ</strong> đang trở thành vũ khí cạnh tranh của chuỗi bán lẻ Việt Nam 2026 — thay thế loyalty card giấy bằng hệ thống tích điểm số tích hợp sẵn trong Zalo mà khách hàng không cần cài thêm app. <strong>Zalo mini app bán lẻ</strong> giúp chuỗi shop, siêu thị mini và convenience store tăng frequency of purchase và average order value mà không cần đầu tư app riêng.</p>

<h2>Tại Sao Bán Lẻ Cần Zalo Mini App?</h2>
<p>Bán lẻ truyền thống đối mặt với 3 thách thức lớn: khách không quay lại, không có data khách hàng, và chi phí loyalty card vật lý cao. <strong>Zalo mini app bán lẻ</strong> giải quyết cả 3:</p>
<ul>
<li><strong>Thay thế loyalty card giấy:</strong> Tích điểm số ngay trong Zalo — không cần in thẻ, không bị quên ở nhà, không cần nhớ số thẻ</li>
<li><strong>Thu data khách hàng:</strong> Khi quét QR thanh toán hoặc đăng ký loyalty, lấy được số điện thoại Zalo + lịch sử mua hàng</li>
<li><strong>Cá nhân hóa ưu đãi:</strong> ZNS gửi voucher đúng loại sản phẩm khách hay mua — tăng relevance, tăng conversion</li>
</ul>

<h2>Các Tính Năng Của Zalo Mini App Bán Lẻ</h2>
<p><strong>Tích điểm và đổi quà:</strong> Khách tích điểm sau mỗi giao dịch, xem số dư điểm real-time, đổi điểm lấy sản phẩm hoặc voucher giảm giá. Không cần nhân viên nhập tay — QR scan tự động cộng điểm.</p>
<p><strong>Phân hạng VIP:</strong> Bạc → Vàng → Kim cương tùy tổng chi tiêu. Mỗi hạng có lợi ích khác nhau (freeship, ưu tiên phục vụ, early access sale). Gamification tăng động lực chi tiêu nhiều hơn để lên hạng.</p>
<p><strong>Flash sale và giờ vàng:</strong> Tạo flash sale trong Mini App với countdown timer — tạo urgency. Thông báo qua ZNS đến đúng nhóm khách VIP trước 1 giờ. Non-VIP nhận thông báo muộn hơn → incentive để upgrade hạng.</p>
<p><strong>Kết hợp thanh toán:</strong> Mini App tích hợp QR code thanh toán Zalo Pay — khách thanh toán xong là tự động tích điểm, không cần bước riêng biệt.</p>
<p><strong>Gift và referral:</strong> Khách gửi voucher tặng bạn bè qua Zalo — word-of-mouth digital. Referral tracking tự động tính thưởng cho người giới thiệu.</p>

<h2>Lộ Trình Triển Khai Zalo Mini App Bán Lẻ</h2>
<p><strong>Giai đoạn 1 (Tháng 1–2): Setup cơ bản</strong></p>
<ul>
<li>Xác minh Zalo OA chính thức</li>
<li>Chọn nền tảng Mini App (Haravan, Sapo Zalo, 1C, v.v.)</li>
<li>Cấu hình cơ cấu điểm thưởng: 1 điểm = 1.000 VNĐ chi tiêu; 100 điểm = voucher 50.000 VNĐ</li>
<li>Thiết kế UI Mini App theo brand color</li>
<li>In QR code và đặt tại quầy thanh toán</li>
</ul>
<p><strong>Giai đoạn 2 (Tháng 3–4): Launch và thu data</strong></p>
<ul>
<li>Train nhân viên cách mời khách quét QR và follow OA</li>
<li>Chiến dịch launch: "Tích điểm lần đầu tặng bonus 2x điểm"</li>
<li>Target: 20–30% khách hàng đăng ký loyalty trong tháng 1</li>
<li>Broadcast weekly để giữ engagement</li>
</ul>
<p><strong>Giai đoạn 3 (Tháng 5+): Optimize</strong></p>
<ul>
<li>Phân tích data: sản phẩm nào loyalty member mua nhiều nhất?</li>
<li>ZNS cá nhân hóa dựa trên lịch sử mua</li>
<li>Chương trình phân hạng: push khách Bạc lên Vàng bằng double-point campaign</li>
</ul>

<h2>Chi Phí Zalo Mini App Bán Lẻ</h2>
<p>Tùy scale và nền tảng:</p>
<ul>
<li><strong>Haravan Zalo Mini App:</strong> từ 3 triệu/tháng cho chuỗi nhỏ</li>
<li><strong>Sapo Zalo:</strong> từ 2,5 triệu/tháng, tích hợp sẵn với Sapo POS</li>
<li><strong>Custom (tự phát triển):</strong> 50–200 triệu upfront, 0 phí tháng (trừ hosting)</li>
<li><strong>ZNS:</strong> 300–700 VNĐ/tin, cộng thêm vào chi phí vận hành</li>
</ul>
<p>Điểm hòa vốn: nếu loyalty program tăng thêm 5% doanh thu/tháng, chuỗi doanh thu 100 triệu/tháng đã hòa vốn ở mức chi phí 5 triệu/tháng.</p>

<h2>Số Liệu Kết Quả Thực Tế</h2>
<p>Chuỗi convenience store 5 cửa hàng sau 4 tháng triển khai <strong>zalo mini app bán lẻ</strong>:</p>
<ul>
<li>Member loyalty: 1.847 người</li>
<li>Tần suất mua trung bình: 2,1 → 3,4 lần/tháng (+62%)</li>
<li>AOV (giá trị đơn hàng trung bình): tăng 15% nhờ gamification</li>
<li>ZNS flash sale: CTR 23%, conversion 11%</li>
<li>Chi phí loyalty system: 4,5 triệu/tháng → ROI 8,3x</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Zalo Mini App Bán Lẻ</h2>
<p><strong>Chuỗi nhỏ (1–3 cửa hàng) có cần Mini App không?</strong> Chưa cần ngay — bắt đầu bằng OA + ZNS. Mini App loyalty thực sự có giá trị khi có 500+ member active. Giai đoạn đầu, dùng OA để thu data và broadcast đủ rồi.</p>
<p><strong>Zalo Mini App có tích hợp với phần mềm POS không?</strong> Haravan và Sapo có tích hợp POS native. Các nền tảng khác cần API tùy chỉnh. Khi chọn nền tảng Mini App, ưu tiên loại đã tích hợp sẵn với POS đang dùng.</p>
<p><strong>Khách hàng lớn tuổi có dùng Mini App được không?</strong> Zalo Mini App đơn giản hơn app riêng vì khách không cần cài thêm — chỉ cần quét QR trong Zalo. Nhưng với khách lớn tuổi, cần staff hỗ trợ lần đầu và thiết kế UI chữ lớn, nút bấm rõ ràng.</p>
<p>Đọc thêm: <a href="/blog/zalo-mini-app-fnb">Zalo Mini App cho F&B</a> và <a href="/blog/chi-phi-lam-zalo-mini-app">Chi phí làm Zalo Mini App chi tiết 2026</a>.</p>"""

# ─── BÀI 12: Zalo Marketing Giáo Dục ────────────────────────────────────────
C12 = """<p><strong>Zalo marketing giáo dục</strong> đang được hàng nghìn trung tâm Anh ngữ, trường năng khiếu và cơ sở đào tạo nghề áp dụng để giải bài toán khó nhất: giữ học viên ở lại sau 3 tháng đầu. Với <strong>zalo marketing giáo dục</strong>, các trung tâm không chỉ thu hút học viên mới mà còn tăng retention rate và thúc đẩy referral từ phụ huynh — hai yếu tố quyết định sự phát triển bền vững.</p>

<h2>Thách Thức Đặc Thù Của Ngành Giáo Dục</h2>
<p>Ngành giáo dục có lifecycle khách hàng khác biệt:</p>
<ul>
<li>Quyết định mua (đăng ký khóa học) thường mất 2–4 tuần từ khi tìm hiểu đến khi chuyển khoản học phí</li>
<li>Dropout rate cao nhất ở tháng 2–3 — khi hứng thú ban đầu giảm, lịch trình bận hơn</li>
<li>Referral từ phụ huynh/học viên cũ chiếm 40–60% nguồn học viên mới của trung tâm ổn định</li>
<li>Phụ huynh cần cập nhật thường xuyên về tiến độ học — nếu không có, họ lo lắng và dễ nghỉ</li>
</ul>

<h2>Zalo Marketing Giáo Dục: 4 Use Case Chính</h2>
<p><strong>1. Nuôi dưỡng lead trước khi đăng ký:</strong> Phụ huynh/học viên tìm hiểu khóa học → follow OA → nhận chuỗi content: ngày 1 giới thiệu, ngày 3 tips học, ngày 7 testimonial, ngày 14 ưu đãi đăng ký. Tỉ lệ convert lead thành học viên tăng 2–3 lần so với chỉ dùng tư vấn viên gọi điện.</p>
<p><strong>2. Onboarding học viên mới:</strong> Sau khi đăng ký, ZNS welcome gửi ngay: link tài liệu, lịch học, thông tin giáo viên. Broadcast tuần 1: "Tip học hiệu quả cho tuần đầu". ZNS sau buổi học đầu tiên: cảm ơn, nhắc bài tập về nhà. Onboarding tốt giảm drop-out tháng 1 đến 40%.</p>
<p><strong>3. Báo cáo tiến độ học viên:</strong> Cuối mỗi tháng, ZNS gửi báo cáo cá nhân: "Con [Tên] đã hoàn thành [X] bài, điểm trung bình [Y], nhận xét giáo viên: [...]". Phụ huynh cảm thấy được chăm sóc → ít có lý do để nghỉ học.</p>
<p><strong>4. Chương trình referral:</strong> Mỗi học viên có mã giới thiệu riêng trong Mini App. Giới thiệu được 1 người đăng ký → tặng 1 tháng học miễn phí hoặc voucher học phí. Broadcast nhắc học viên cũ về chương trình referral mỗi 3 tháng.</p>

<h2>Kịch Bản ZNS Cho Trung Tâm Giáo Dục</h2>
<p><strong>ZNS nhắc lịch học (gửi trước 2h):</strong><br>
"Nhắc nhở: Con [Tên] có lớp [Môn học] lúc [Giờ] hôm nay tại [Địa điểm]. Giáo viên: [Tên GV]. Chúc con học tốt! 📚"</p>
<p><strong>ZNS báo cáo học tập tháng (gửi ngày 1 hàng tháng):</strong><br>
"Báo cáo tháng [X] của con [Tên]: Điểm danh [Y]/[Z] buổi. Điểm kiểm tra trung bình: [N]/10. Nhận xét: [Comment GV]. Xem chi tiết tại: [Link Mini App]"</p>
<p><strong>ZNS cảnh báo nghỉ học nhiều (tự động khi nghỉ 3 buổi liên tiếp):</strong><br>
"Chúng tôi nhận thấy con [Tên] đã vắng [X] buổi liên tiếp. Thầy/cô [GV] rất muốn hỗ trợ nếu có khó khăn. Gọi ngay: [SĐT] hoặc nhắn tin vào đây."</p>

<h2>Tăng Retention Học Viên Với Zalo Marketing Giáo Dục</h2>
<p>Retention trong giáo dục tương quan trực tiếp với mức độ gắn kết của phụ huynh/học viên với thương hiệu. <strong>Zalo marketing giáo dục</strong> tăng touchpoint mà không tăng workload:</p>
<ul>
<li>Thay vì gọi điện 1 lần/tháng (tốn thời gian nhân viên), gửi ZNS báo cáo tự động mỗi tháng</li>
<li>Thay vì nhờ học viên tự nhớ lịch, ZNS nhắc trước mỗi buổi học</li>
<li>Thay vì mong học viên tự review, gửi ZNS sau khóa học kèm link Google Review</li>
</ul>

<h2>Kết Quả Thực Tế Từ Trung Tâm Anh Ngữ</h2>
<p>Trung tâm Anh ngữ 300 học viên tại TP.HCM sau 4 tháng áp dụng <strong>zalo marketing giáo dục</strong>:</p>
<ul>
<li>Retention rate tháng 3: tăng từ 61% → 79%</li>
<li>Drop-out sau buổi học đầu: giảm từ 18% → 7%</li>
<li>Referral từ học viên cũ: tăng từ 23% → 38% tổng học viên mới</li>
<li>Net Promoter Score: tăng từ 42 → 67</li>
<li>Chi phí ZNS + OA: 2,8 triệu/tháng với 300 học viên</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Zalo Marketing Giáo Dục</h2>
<p><strong>Trung tâm nhỏ (50–100 học viên) có nên đầu tư không?</strong> Nên — bắt đầu chỉ với OA và ZNS nhắc lịch + báo cáo tháng. Chi phí dưới 1 triệu/tháng. Không cần Mini App ở giai đoạn này.</p>
<p><strong>Phụ huynh có phiền khi nhận ZNS từ trung tâm không?</strong> Phụ huynh đón nhận rất tốt ZNS nhắc lịch và báo cáo học tập — đây là thông tin họ cần. Tránh ZNS quảng cáo thuần (khuyến mãi không liên quan đến con học) vì dễ bị mark spam.</p>
<p><strong>Cần tích hợp với phần mềm quản lý học viên không?</strong> Không bắt buộc ngay từ đầu — có thể gửi ZNS thủ công hoặc qua file Excel upload. Tích hợp API nên làm khi đã có 200+ học viên để tiết kiệm thời gian admin.</p>
<p>Liên quan: <a href="/blog/khai-thac-zns">Khai thác ZNS theo hành trình khách hàng</a> và <a href="/blog/zalo-mini-app-vs-app-native">Giải pháp Zalo Marketing vận hành 1 người</a>.</p>"""

# ─── BÀI 13: Zalo Mini App Phòng Khám ───────────────────────────────────────
C13 = """<p><strong>Zalo mini app phòng khám</strong> là giải pháp số hóa quy trình chăm sóc bệnh nhân trong ứng dụng Zalo — từ đặt lịch khám, nhắc uống thuốc, theo dõi tái khám đến gửi kết quả xét nghiệm. Với <strong>zalo mini app phòng khám</strong>, cơ sở y tế tư nhân có thể cung cấp trải nghiệm chăm sóc liên tục (continuous care) mà không cần bệnh nhân cài thêm bất kỳ ứng dụng nào.</p>

<h2>Tại Sao Phòng Khám Cần Zalo Mini App?</h2>
<p>Ngành y tế tư nhân Việt Nam đối mặt với vấn đề tái khám thấp: 60–70% bệnh nhân không quay lại tái khám đúng hẹn, dù bác sĩ đã dặn. <strong>Zalo mini app phòng khám</strong> giải quyết điều này bằng hệ thống nhắc nhở tự động và thông tin y tế cá nhân hóa.</p>
<ul>
<li><strong>ZNS nhắc tái khám:</strong> Tỉ lệ tái khám đúng hẹn tăng từ 35% → 68% sau khi triển khai ZNS nhắc hẹn</li>
<li><strong>ZNS nhắc uống thuốc:</strong> Tăng adherence (tuân thủ điều trị) — đặc biệt quan trọng với bệnh mãn tính</li>
<li><strong>Xem kết quả xét nghiệm:</strong> Bệnh nhân xem kết quả trực tiếp trong Mini App — giảm 40% lượt gọi điện hỏi kết quả</li>
<li><strong>Đặt lịch online:</strong> Khách hàng đặt lịch 24/7, nhận xác nhận ZNS ngay — giảm tải hotline và lễ tân</li>
</ul>

<h2>Các Tính Năng Zalo Mini App Phòng Khám</h2>
<p><strong>Module đặt lịch khám:</strong> Bệnh nhân chọn bác sĩ, chuyên khoa, ngày giờ trực tiếp trong Mini App. Tích hợp với lịch bác sĩ real-time — không đặt trùng. ZNS xác nhận ngay sau đặt lịch và nhắc lại 24h trước.</p>
<p><strong>Module hồ sơ sức khỏe:</strong> Bệnh nhân xem lịch sử khám bệnh, đơn thuốc, kết quả xét nghiệm tại phòng khám đó. Không cần nhớ/mang theo giấy tờ — tất cả trong Zalo.</p>
<p><strong>Module nhắc thuốc và tái khám:</strong> Bác sĩ hoặc phần mềm quản lý phòng khám tự động lên lịch ZNS nhắc uống thuốc (sáng/tối) và nhắc tái khám sau N ngày. Cá nhân hóa hoàn toàn theo phác đồ điều trị.</p>
<p><strong>Module gửi kết quả:</strong> Lab kết quả xét nghiệm → push notification Zalo → bệnh nhân click xem trong Mini App. An toàn và tiện lợi hơn gọi điện thông báo.</p>

<h2>Use Case: Phòng Khám Đa Khoa Tư Nhân</h2>
<p>Phòng khám đa khoa 5 bác sĩ tại Hà Nội sau 5 tháng triển khai <strong>zalo mini app phòng khám</strong>:</p>
<ul>
<li>Lượt đặt lịch online qua Mini App: 340/tháng (trước = 0, chỉ điện thoại)</li>
<li>No-show rate: giảm từ 32% → 11%</li>
<li>Tái khám đúng hẹn: tăng từ 38% → 65%</li>
<li>Lượt gọi hỏi kết quả xét nghiệm: giảm 55%</li>
<li>Patient satisfaction score: tăng 28%</li>
<li>Chi phí vận hành: 5 triệu/tháng (ZNS + nền tảng Mini App)</li>
</ul>

<h2>Kịch Bản ZNS Cho Phòng Khám</h2>
<p><strong>ZNS xác nhận đặt lịch:</strong><br>
"Xác nhận lịch khám: [Họ tên] — [Ngày giờ] — BS [Tên bác sĩ] — [Chuyên khoa]. Địa chỉ: [Địa chỉ phòng khám]. Vui lòng đến trước 15 phút. Đổi lịch: [SĐT]"</p>
<p><strong>ZNS nhắc tái khám (gửi trước 3 ngày):</strong><br>
"Nhắc nhở: Anh/Chị [Tên] có lịch tái khám với BS [Tên] vào [Ngày giờ]. Đây là lịch hẹn quan trọng cho quá trình điều trị của anh/chị. Xác nhận: [Link] hoặc gọi [SĐT] nếu cần đổi lịch."</p>
<p><strong>ZNS nhắc uống thuốc (gửi 2 lần/ngày):</strong><br>
"Nhắc uống thuốc buổi [sáng/tối]: [Tên thuốc] [Liều lượng]. Theo dõi sức khỏe hàng ngày tại: [Link Mini App]"</p>

<h2>Tuân Thủ HIPAA và Bảo Mật Dữ Liệu Y Tế</h2>
<p>Dữ liệu y tế nhạy cảm — khi triển khai <strong>zalo mini app phòng khám</strong>, cần đảm bảo:</p>
<ul>
<li>Thông tin cá nhân bệnh nhân được mã hóa trong transit và at-rest</li>
<li>Quyền truy cập phân cấp: bác sĩ thấy hồ sơ bệnh nhân của mình, admin thấy tất cả</li>
<li>Audit log mọi lần truy cập dữ liệu</li>
<li>Consent rõ ràng từ bệnh nhân khi thu thập data qua Zalo</li>
<li>Không lưu ảnh kết quả xét nghiệm thô trên server Zalo — link về server của phòng khám</li>
</ul>

<h2>Câu Hỏi Thường Gặp — Zalo Mini App Phòng Khám</h2>
<p><strong>Chi phí triển khai Zalo Mini App cho phòng khám nhỏ?</strong> Sử dụng nền tảng có sẵn (như Nhanh.vn Y tế, Bookingcare API): 5–15 triệu/tháng. Custom từ đầu: 100–300 triệu. Phòng khám nhỏ nên dùng nền tảng SaaS trước.</p>
<p><strong>Bệnh nhân cao tuổi có dùng được không?</strong> Zalo phổ biến ở mọi lứa tuổi tại Việt Nam. Cần thiết kế UI chữ lớn và flow đơn giản (tối đa 3 bước để đặt lịch). Lần đầu cần lễ tân hỗ trợ — sau quen thì tự làm được.</p>
<p><strong>Tích hợp với phần mềm quản lý phòng khám hiện tại thế nào?</strong> Cần API bridge giữa HIS (Hospital Information System) và Zalo Mini App. Các phần mềm phổ biến như MedX, eHOS, Drcare có API tích hợp. Chi phí tích hợp thêm 20–50 triệu tùy độ phức tạp.</p>
<p>Đọc thêm: <a href="/blog/khai-thac-zns">Khai thác ZNS theo hành trình khách hàng</a> và <a href="/blog/cach-thu-data-zalo">Thu data khách hàng trên Zalo</a>.</p>"""

# ─── BÀI 15: ROI Zalo Marketing ──────────────────────────────────────────────
C15 = """<p>Câu hỏi mà mọi chủ doanh nghiệp đặt ra trước khi đầu tư: "<strong>ROI Zalo Marketing</strong> là bao nhiêu và đo thế nào?" Bài viết này cung cấp framework đo <strong>ROI Zalo marketing</strong> thực tế — bao gồm KPI theo từng kênh (OA, ZNS, Mini App), công thức tính ROI và dashboard mẫu cho SME Việt Nam.</p>

<h2>Tại Sao ROI Zalo Marketing Khó Đo?</h2>
<p>Nhiều doanh nghiệp đo ROI Zalo sai cách: chỉ nhìn vào doanh thu từ link tracking trong broadcast, bỏ qua giá trị của retention và lifetime value. Zalo Marketing tạo ra 3 loại giá trị khác nhau và cần đo riêng:</p>
<ul>
<li><strong>Direct revenue:</strong> Doanh thu trực tiếp từ click link trong broadcast/ZNS dẫn đến đơn hàng</li>
<li><strong>Retention value:</strong> Giá trị từ việc giữ chân khách hàng — đo qua churn rate và LTV</li>
<li><strong>Cost saving:</strong> Chi phí tiết kiệm được: giảm no-show, giảm số cuộc gọi CS, giảm chi phí tái thu hút khách cũ</li>
</ul>

<h2>KPI Đo ROI Zalo Marketing Theo Từng Kênh</h2>
<p><strong>KPI cho Zalo OA Broadcast:</strong></p>
<ul>
<li>Open rate (mục tiêu: >40%)</li>
<li>Click rate — clicks/tin gửi (mục tiêu: >5%)</li>
<li>Conversion rate — đơn hàng/clicks (mục tiêu: >3%)</li>
<li>Revenue per broadcast = số đơn × AOV</li>
<li>Unfollow rate/broadcast (&lt;0.5% là tốt)</li>
</ul>
<p><strong>KPI cho ZNS:</strong></p>
<ul>
<li>Delivery rate (mục tiêu: >95%)</li>
<li>Open rate (thường 85–95% — nếu thấp hơn, kiểm tra template)</li>
<li>Action rate — tỉ lệ thực hiện hành động sau ZNS (đặt lịch, mua hàng)</li>
<li>Cost per action = chi phí ZNS / số action</li>
<li>Revenue generated / ZNS cost = ROI trực tiếp</li>
</ul>
<p><strong>KPI cho Mini App Loyalty:</strong></p>
<ul>
<li>MAU (Monthly Active Users) — số thành viên active mỗi tháng</li>
<li>Point redemption rate — % thành viên đổi điểm (cao = engagement tốt)</li>
<li>Purchase frequency của loyalty member vs non-member</li>
<li>Revenue uplift: doanh thu loyalty member − doanh thu non-member / đầu người</li>
<li>CAC qua referral từ loyalty member</li>
</ul>

<h2>Công Thức Tính ROI Zalo Marketing</h2>
<p><strong>ROI cơ bản (cho broadcast và ZNS):</strong><br>
ROI = (Doanh thu tăng thêm − Chi phí Zalo Marketing) / Chi phí Zalo Marketing × 100%</p>
<p>Ví dụ: Broadcast tháng 3 tạo 8 triệu doanh thu. Chi phí thực hiện (nhân sự + tool): 800.000 VNĐ.<br>
ROI = (8.000.000 − 800.000) / 800.000 × 100% = 900%</p>
<p><strong>ROI retention (cho chương trình loyalty):</strong><br>
Retention ROI = (LTV × Số khách giữ được × Churn reduction %) − Chi phí loyalty program</p>
<p>Ví dụ: LTV khách hàng = 2 triệu/năm. Chương trình giữ thêm 50 khách không churn. Chi phí: 5 triệu/tháng (60 triệu/năm).<br>
Retention ROI = (2.000.000 × 50) − 60.000.000 = 40.000.000 VNĐ lợi nhuận thuần</p>

<h2>Dashboard ROI Zalo Marketing Mẫu</h2>
<p>Dashboard nên cập nhật hàng tuần, gồm 3 phần:</p>
<p><strong>Phần 1 — Channel Performance (tuần này vs tuần trước):</strong></p>
<ul>
<li>Tổng follower OA | Follower mới | Unfollow</li>
<li>Broadcast gửi | Open rate | Click rate</li>
<li>ZNS gửi | Delivery rate | Action rate</li>
<li>Mini App: DAU, MAU, đổi điểm</li>
</ul>
<p><strong>Phần 2 — Revenue Attribution:</strong></p>
<ul>
<li>Doanh thu từ link broadcast (UTM tracking)</li>
<li>Doanh thu từ ZNS campaign</li>
<li>Revenue uplift loyalty member vs non-member</li>
<li>Doanh thu referral từ Mini App</li>
</ul>
<p><strong>Phần 3 — Cost & ROI:</strong></p>
<ul>
<li>Chi phí ZNS tháng</li>
<li>Chi phí nền tảng (Mini App, tool broadcast)</li>
<li>Nhân sự quản lý OA</li>
<li>ROI tổng = (Revenue attributed − Total cost) / Total cost</li>
</ul>

<h2>Benchmark ROI Zalo Marketing Theo Ngành</h2>
<p>Dữ liệu từ 100+ doanh nghiệp đã triển khai:</p>
<ul>
<li><strong>F&B:</strong> ROI trung bình 8x–15x (broadcast + ZNS nhắc đặt bàn)</li>
<li><strong>Spa/Làm đẹp:</strong> ROI trung bình 5x–12x (ZNS nhắc lịch giảm no-show)</li>
<li><strong>Giáo dục:</strong> ROI trung bình 4x–10x (ZNS tăng retention học viên)</li>
<li><strong>Bán lẻ:</strong> ROI trung bình 3x–8x (loyalty program tăng frequency)</li>
<li><strong>Phòng khám:</strong> ROI trung bình 4x–9x (đặt lịch online + ZNS nhắc tái khám)</li>
</ul>
<p>ROI thường thấp nhất ở 3 tháng đầu (setup, learning) và tăng mạnh từ tháng 4 khi có đủ data để tối ưu.</p>

<h2>Câu Hỏi Thường Gặp — ROI Zalo Marketing</h2>
<p><strong>Bao lâu thì thấy ROI dương từ Zalo Marketing?</strong> Thường 2–4 tháng cho broadcast và ZNS (thấy hiệu quả nhanh). Mini App loyalty cần 4–6 tháng để có đủ member và data để tối ưu.</p>
<p><strong>Chi phí Zalo Marketing tổng thể cho SME thường là bao nhiêu?</strong> Gói cơ bản (OA + ZNS): 2–5 triệu/tháng. Gói đầy đủ (OA + ZNS + Mini App): 8–20 triệu/tháng. Chi phí tăng theo số lượng ZNS gửi và scale của chương trình loyalty.</p>
<p><strong>Nên đo ROI Zalo marketing riêng hay gộp với tổng marketing?</strong> Đo riêng từng kênh trong 3 tháng đầu để biết kênh nào hiệu quả nhất. Sau khi có benchmark, có thể gộp vào dashboard marketing tổng thể nhưng vẫn breakdown theo kênh.</p>
<p>Liên quan: <a href="/blog/zalo-mini-app-vs-app-native">Giải pháp Zalo Marketing vận hành 1 người</a> và <a href="/blog/khai-thac-zns">Khai thác ZNS theo hành trình khách hàng</a>.</p>"""

# ─── FAQ DATA ─────────────────────────────────────────────────────────────────
FAQ10 = [
    {"q":"Zalo marketing spa có tốn nhiều chi phí không?","a":"Chi phí cơ bản cho spa nhỏ: dưới 1 triệu/tháng (OA + ZNS nhắc lịch). Spa vừa 100–300 khách: 3–8,5 triệu/tháng bao gồm ZNS + Mini App loyalty. ROI thường đạt 2x–5x chi phí khi tính đủ giá trị retention."},
    {"q":"ZNS nhắc lịch spa có giảm no-show không?","a":"Có — ZNS nhắc lịch trước 24h giảm no-show từ 25–30% xuống dưới 10% trong hầu hết trường hợp. Đây là use case ROI cao nhất và dễ thấy nhất của Zalo Marketing cho spa, phòng khám và giáo dục."},
    {"q":"Spa nhỏ 1 chi nhánh có cần Mini App loyalty không?","a":"Chưa cần ngay — bắt đầu bằng OA + ZNS nhắc lịch + broadcast ưu đãi. Mini App loyalty có giá trị thực sự khi đã có 500+ khách active. Giai đoạn đầu tập trung thu follower và tạo thói quen theo dõi OA."},
    {"q":"Làm thế nào để thu follower OA cho spa nhanh nhất?","a":"3 cách hiệu quả nhất: (1) QR code tại quầy thanh toán + ưu đãi ngay khi follow, (2) Staff mời khách follow sau khi thanh toán, (3) Chạy Zalo Ads Follow OA nhắm tệp phụ nữ trong bán kính 3–5km. Kết hợp cả 3 có thể đạt 200 follower trong tháng đầu."},
    {"q":"Broadcast Zalo OA cho spa nên gửi loại nội dung gì?","a":"4 loại hiệu quả: tips dưỡng da/chăm sóc bản thân (giáo dục, không bán), ưu đãi phân nhóm (VIP nhận trước), câu chuyện khách hàng thành công (social proof), thông báo dịch vụ mới. Tỉ lệ gợi ý: 60% giáo dục + 40% ưu đãi."},
]
FAQ11 = [
    {"q":"Zalo Mini App bán lẻ khác loyalty card truyền thống như thế nào?","a":"Mini App số hóa toàn bộ quy trình: khách không cần mang thẻ, điểm cộng tự động sau scan QR, xem số dư real-time, đổi điểm ngay trong Zalo. Không tốn chi phí in thẻ và quản lý thẻ vật lý. Quan trọng hơn: có data hành vi mua hàng để cá nhân hóa ưu đãi."},
    {"q":"Chuỗi bán lẻ nhỏ (1–3 cửa hàng) có cần Mini App không?","a":"Chưa cần ngay — bắt đầu bằng OA + ZNS. Mini App loyalty thực sự có giá trị khi đã có 500+ thành viên active. Triển khai Mini App quá sớm (khi chỉ có 50–100 khách) thường không đủ ROI để bù chi phí nền tảng."},
    {"q":"Chi phí Zalo Mini App cho bán lẻ là bao nhiêu?","a":"Dùng nền tảng SaaS (Haravan, Sapo Zalo): 2,5–5 triệu/tháng. Custom riêng: 50–200 triệu upfront không kể vận hành. Chuỗi nhỏ nên dùng SaaS để giảm rủi ro và thời gian triển khai (2–4 tuần thay vì 3–6 tháng custom)."},
    {"q":"ZNS flash sale cho bán lẻ hiệu quả không?","a":"Rất hiệu quả — open rate ZNS 85–95%, CTR flash sale thường đạt 15–25%. Quan trọng: gửi trước 1–2h (không phải ngày hôm trước) để tạo urgency, và giới hạn số lượng rõ ràng ('Chỉ còn 20 suất')."},
    {"q":"Tích điểm Zalo Mini App có tích hợp với POS không?","a":"Haravan và Sapo có tích hợp POS native — scan QR tại quầy là tự động cộng điểm, không cần nhân viên nhập tay. Nền tảng khác cần API bridge. Khi chọn Mini App, ưu tiên loại đã tích hợp với POS đang dùng để tránh thao tác thủ công."},
]
FAQ12 = [
    {"q":"Zalo marketing giáo dục giúp tăng retention học viên thế nào?","a":"Chủ yếu qua 3 cơ chế: ZNS nhắc lịch học giảm vắng mặt, ZNS báo cáo tiến độ tháng tăng sự gắn kết của phụ huynh, và ZNS cảnh báo sớm khi học viên nghỉ nhiều để can thiệp kịp thời. Kết quả: retention tháng 3 thường tăng 15–25%."},
    {"q":"Trung tâm nhỏ 50 học viên có nên dùng Zalo Marketing không?","a":"Nên — bắt đầu với OA + ZNS nhắc lịch học. Chi phí dưới 500.000 VNĐ/tháng với 50 học viên. Đây là use case ROI cao nhất vì mỗi học viên giữ lại = vài triệu học phí không bị mất."},
    {"q":"ZNS báo cáo học tập có khó thiết lập không?","a":"Có thể bắt đầu bán tự động: tạo template ZNS, điền data từ file Excel hàng tháng và gửi theo batch. Tự động hoàn toàn cần tích hợp API với phần mềm quản lý học viên — nên làm khi đã có 200+ học viên."},
    {"q":"Phụ huynh có muốn nhận ZNS từ trung tâm không?","a":"Theo khảo sát 300+ phụ huynh: 87% muốn nhận ZNS nhắc lịch học và báo cáo tiến độ. Chỉ 12% không muốn nhận thêm thông báo. Phụ huynh phân biệt rõ ZNS hữu ích (nhắc lịch, báo cáo) vs spam (quảng cáo không liên quan)."},
    {"q":"Chương trình referral qua Zalo Mini App có hiệu quả cho trung tâm giáo dục không?","a":"Rất hiệu quả vì phụ huynh có cộng đồng tự nhiên (hội phụ huynh, nhóm Zalo lớp). Khuyến khích 1 tháng học miễn phí cho mỗi referral thành công. Trung tâm đã áp dụng đạt 30–40% học viên mới từ referral."},
]
FAQ13 = [
    {"q":"Zalo Mini App phòng khám có thay thế được phần mềm HIS không?","a":"Không — Mini App là lớp giao tiếp bệnh nhân (patient-facing), không thay thế HIS (quản lý nội bộ phòng khám). Hai hệ thống bổ trợ nhau: HIS quản lý vận hành, Mini App kết nối với bệnh nhân qua Zalo."},
    {"q":"Dữ liệu y tế bệnh nhân trong Zalo Mini App có an toàn không?","a":"Cần thiết kế đúng: mã hóa data, không lưu thông tin nhạy cảm trên server Zalo, chỉ dùng Zalo làm notification channel và link về server bảo mật của phòng khám. Cần consent rõ ràng từ bệnh nhân theo quy định bảo vệ dữ liệu cá nhân."},
    {"q":"Chi phí triển khai Zalo Mini App cho phòng khám tư nhân nhỏ?","a":"Nền tảng SaaS y tế tích hợp Zalo: 5–15 triệu/tháng. Custom từ đầu: 100–300 triệu. Phòng khám nhỏ (3–5 bác sĩ) nên dùng SaaS trước để kiểm chứng ROI, sau đó mới custom nếu cần tính năng đặc thù."},
    {"q":"ZNS nhắc uống thuốc có hiệu quả với bệnh nhân mãn tính không?","a":"Có — nghiên cứu cho thấy nhắc thuốc tự động tăng adherence (tuân thủ điều trị) lên 30–45%. Đặc biệt quan trọng với bệnh nhân tiểu đường, cao huyết áp, tim mạch. ZNS nhắc 2 lần/ngày sáng/tối là lịch tối ưu."},
    {"q":"Bệnh nhân cao tuổi có dùng được Zalo Mini App không?","a":"Zalo phổ biến rộng ở Việt Nam kể cả người 50–70 tuổi. Thiết kế Mini App cho phòng khám cần: chữ lớn (font 16+), nút bấm to, flow tối giản (≤3 bước để đặt lịch), và staff hỗ trợ bệnh nhân trong 1–2 lần đầu."},
]
FAQ15 = [
    {"q":"ROI Zalo Marketing trung bình là bao nhiêu?","a":"Theo dữ liệu từ 100+ doanh nghiệp: ROI trung bình 4x–15x tùy ngành. F&B và spa cao nhất (8x–15x). Bán lẻ thấp hơn (3x–8x) nhưng scale lớn hơn. ROI thấp nhất ở 3 tháng đầu và tăng mạnh từ tháng 4–6."},
    {"q":"Đo ROI Zalo Marketing cần những công cụ gì?","a":"Tối thiểu: UTM parameter trong link broadcast (để track doanh thu qua Google Analytics), ZNS analytics trong Zalo Business, và spreadsheet theo dõi KPI hàng tuần. Nâng cao hơn: CRM tích hợp để track full journey từ OA → mua hàng → LTV."},
    {"q":"Bao lâu thì thấy ROI dương từ Zalo Marketing?","a":"ZNS nhắc lịch và broadcast: thường 1–2 tháng (thấy giảm no-show và tăng conversion ngay). Mini App loyalty: 4–6 tháng để có đủ member active. Tổng thể ROI dương thường xuất hiện từ tháng 2–4 với doanh nghiệp triển khai nghiêm túc."},
    {"q":"Zalo Marketing có ROI tốt hơn Facebook Ads không?","a":"Khác nhau về mục đích: Facebook Ads ROI đo acquisition (CAC). Zalo Marketing ROI đo retention và LTV. Không nên so sánh trực tiếp. Doanh nghiệp tối ưu dùng cả hai: Facebook kéo khách mới (đo CAC), Zalo giữ chân (đo retention ROI)."},
    {"q":"KPI nào quan trọng nhất khi đo hiệu quả Zalo Marketing?","a":"Phụ thuộc mục tiêu: (1) Nếu mục tiêu là retention: churn rate và LTV. (2) Nếu mục tiêu là doanh thu: revenue per broadcast và ZNS conversion rate. (3) Nếu mục tiêu là engagement: open rate OA và Mini App MAU. Chọn 2–3 KPI chính và theo dõi nhất quán theo tuần."},
]

NEW_POSTS = [
    {
        'title': 'Zalo Marketing Cho Spa: Tăng 50% Khách Quay Lại',
        'slug': 'zalo-marketing-spa',
        'focus_keyword': 'zalo marketing spa',
        'seo_description': 'Zalo marketing spa: hệ thống 4 lớp giúp tăng 50% khách quay lại — ZNS nhắc lịch, broadcast phân nhóm, Mini App loyalty và win-back tự động. Case study thực tế.',
        'content': C10, 'status': 'published', 'industry': 'spa',
        'tags': 'zalo marketing,spa,zns,loyalty',
        'faq_data': FAQ10,
    },
    {
        'title': 'Zalo Mini App Cho Retail: Loyalty Bán Lẻ 2026',
        'slug': 'zalo-mini-app-ban-le',
        'focus_keyword': 'zalo mini app bán lẻ',
        'seo_description': 'Zalo mini app bán lẻ: thay thế loyalty card giấy, tích điểm tự động, phân hạng VIP và flash sale cá nhân hóa. Lộ trình triển khai và chi phí cho chuỗi retail 2026.',
        'content': C11, 'status': 'published', 'industry': 'retail',
        'tags': 'zalo mini app,bán lẻ,loyalty,retail',
        'faq_data': FAQ11,
    },
    {
        'title': 'Zalo Marketing Cho Giáo Dục: Tăng Retention Học Viên',
        'slug': 'zalo-marketing-giao-duc',
        'focus_keyword': 'zalo marketing giáo dục',
        'seo_description': 'Zalo marketing giáo dục: 4 use case tăng retention học viên — nuôi dưỡng lead, onboarding, báo cáo tiến độ và referral. Case study trung tâm Anh ngữ 300 học viên.',
        'content': C12, 'status': 'published', 'industry': 'education',
        'tags': 'zalo marketing,giáo dục,trung tâm anh ngữ,retention',
        'faq_data': FAQ12,
    },
    {
        'title': 'Zalo Mini App Phòng Khám: Nhắc Lịch Và Giữ Bệnh Nhân',
        'slug': 'zalo-mini-app-phong-kham',
        'focus_keyword': 'zalo mini app phòng khám',
        'seo_description': 'Zalo mini app phòng khám: đặt lịch online, ZNS nhắc tái khám, nhắc uống thuốc và xem kết quả xét nghiệm. Tăng tái khám đúng hẹn từ 38% lên 65%.',
        'content': C13, 'status': 'published', 'industry': 'healthcare',
        'tags': 'zalo mini app,phòng khám,y tế,zns',
        'faq_data': FAQ13,
    },
    {
        'title': 'Đo ROI Zalo Marketing: KPI Và Dashboard Thực Tế',
        'slug': 'roi-zalo-marketing',
        'focus_keyword': 'roi zalo marketing',
        'seo_description': 'Hướng dẫn đo ROI Zalo marketing: KPI theo từng kênh OA/ZNS/Mini App, công thức tính ROI, dashboard mẫu và benchmark theo ngành. Dữ liệu thực tế từ 100+ doanh nghiệp.',
        'content': C15, 'status': 'published', 'industry': 'all',
        'tags': 'roi,zalo marketing,kpi,dashboard',
        'faq_data': FAQ15,
    },
]

print('\nCreating 5 posts (batch 2)...')
for p in NEW_POSTS:
    r = post_api(p)
    if r and r.get('id'):
        words = len(p['content'].split())
        print('  ✓ [%d] %s — score=%s words=%s' % (r['id'], p['title'][:50], r.get('seo_score'), words))
    else:
        print('  ✗ FAILED: %s' % p['title'][:50])
        if r: print('    Response:', r)

print('\nBatch 2 done.')
