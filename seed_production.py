import requests

BASE_URL = "https://www.zalominiapp.com"

content = """<h2>Tại Sao Doanh Nghiệp Cần Zalo Mini App Tích Điểm?</h2>
<p>Bạn đang chi 15–40 triệu đồng mỗi tháng để chạy quảng cáo kéo khách mới — trong khi <strong>khách cũ bỏ đi âm thầm</strong> vì không có lý do quay lại.</p>
<p>Sự thật: <strong>tăng 5% tỉ lệ giữ chân khách hàng có thể tăng lợi nhuận 25–95%</strong> (Harvard Business Review). Nhưng hầu hết doanh nghiệp Việt vẫn đang dùng thẻ loyalty giấy — không đo được, không nhắc được, không scale được.</p>
<p>Zalo Mini App tích điểm giải quyết đúng bài toán này: <strong>chạy trực tiếp trong Zalo, 75 triệu người dùng, không cần tải app</strong>.</p>

<h2>Zalo Mini App Tích Điểm Là Gì?</h2>
<p>Zalo Mini App tích điểm là chương trình loyalty chạy bên trong ứng dụng Zalo. Khách hàng:</p>
<ul>
<li>Mua hàng → tích điểm tự động</li>
<li>Đủ điểm → đổi quà, voucher, ưu đãi</li>
<li>Xem lịch sử điểm real-time trên điện thoại</li>
<li>Nhận thông báo ZNS khi sắp hết hạn điểm, có ưu đãi mới</li>
</ul>
<p>Khác với app loyalty riêng (ít người tải) hay thẻ giấy (dễ mất, không đo được), Zalo Mini App tận dụng <strong>hành vi sẵn có của người dùng</strong> — họ đã dùng Zalo hàng ngày, không cần học thêm gì.</p>

<h2>So Sánh Các Giải Pháp Tích Điểm Trên Zalo</h2>
<table>
<tr><th>Giải pháp</th><th>Chi phí</th><th>Thời gian</th><th>Tính năng</th></tr>
<tr><td>Thẻ giấy truyền thống</td><td>1–3 triệu/đợt in</td><td>1 ngày</td><td>Không đo được, không automation</td></tr>
<tr><td>App loyalty riêng</td><td>150–500 triệu</td><td>6–12 tháng</td><td>Đầy đủ nhưng ít người tải</td></tr>
<tr><td><strong>Zalo Mini App (SaaS)</strong></td><td><strong>10,8–50 triệu/năm</strong></td><td><strong>7–21 ngày</strong></td><td>Loyalty + ZNS + Automation + CRM</td></tr>
<tr><td>Zalo Mini App (tự build)</td><td>150–300 triệu</td><td>3–6 tháng</td><td>Custom hoàn toàn</td></tr>
</table>
<p><strong>Kết luận</strong>: Với 95% doanh nghiệp vừa và nhỏ, giải pháp SaaS như CNV CDP là lựa chọn tối ưu — chi phí thấp, triển khai nhanh, đủ tính năng.</p>

<h2>Tính Năng Tích Điểm Trên Zalo Mini App</h2>

<h3>1. Tích điểm đa kênh</h3>
<p>Khách mua tại quầy, mua online, hay đặt qua Zalo — điểm được cộng tự động vào cùng một tài khoản. Không cần khách nhớ mang thẻ.</p>

<h3>2. Phân hạng thành viên (Membership Tier)</h3>
<p>Bạc → Vàng → Kim cương. Mỗi hạng có ưu đãi riêng, tạo động lực để khách chi nhiều hơn và quay lại thường xuyên hơn.</p>

<h3>3. ZNS tự động theo hành vi</h3>
<p>Kịch bản automation thông minh:</p>
<ul>
<li>Khách tích đủ 500 điểm → ZNS "Bạn đã đủ điểm đổi phần quà trị giá 50.000đ"</li>
<li>Khách 30 ngày chưa quay lại → ZNS "Chúng tôi nhớ bạn — ưu đãi đặc biệt dành riêng"</li>
<li>Điểm sắp hết hạn → ZNS nhắc nhở đổi quà</li>
</ul>

<h3>4. Dashboard CRM real-time</h3>
<p>Admin xem được: ai là khách VIP, ai đang nguy cơ rời đi, sản phẩm nào được mua nhiều nhất, tỉ lệ đổi quà. Từ đó đưa ra quyết định kinh doanh dựa trên data — không phải cảm tính.</p>

<h2>Case Study: Chuỗi F&B Tăng 40% Khách Quay Lại</h2>
<p>Một chuỗi cà phê 5 chi nhánh tại Hà Nội triển khai Zalo Mini App tích điểm:</p>
<ul>
<li>Mỗi 10.000đ = 1 điểm</li>
<li>500 điểm = 1 ly cà phê miễn phí</li>
<li>ZNS tự động gửi vào 9h sáng thứ 6 cho khách chưa quay lại 7 ngày</li>
</ul>
<p><strong>Kết quả sau 3 tháng:</strong></p>
<ul>
<li>Tỉ lệ khách quay lại: <strong>+40%</strong></li>
<li>Chi phí marketing: <strong>-30%</strong></li>
<li>Dữ liệu khách hàng: <strong>x3</strong> (từ 200 lên 600 profile)</li>
</ul>

<h2>Quy Trình Triển Khai Zalo Mini App Tích Điểm</h2>
<ol>
<li><strong>Tuần 1</strong>: Thiết lập Zalo OA chuẩn, kết nối Mini App, cấu hình chương trình điểm</li>
<li><strong>Tuần 2</strong>: Build kịch bản ZNS tự động (chào mừng, tích điểm, win-back)</li>
<li><strong>Tuần 3</strong>: Train nhân viên, test toàn bộ flow, go-live</li>
<li><strong>Tháng 2–3</strong>: Tối ưu dựa trên data thực tế, thêm tính năng nếu cần</li>
</ol>

<h2>Chi Phí Triển Khai Thực Tế 2026</h2>
<table>
<tr><th>Gói</th><th>Giá/năm</th><th>Phù hợp với</th></tr>
<tr><td>Mini App Basic</td><td>10,8 triệu</td><td>1 chi nhánh, mới bắt đầu</td></tr>
<tr><td>Mini App Pro</td><td>30 triệu</td><td>2–5 chi nhánh, cần automation</td></tr>
<tr><td>Combo Mini App + CDP</td><td>từ 20,4 triệu</td><td>Muốn cả loyalty + marketing automation</td></tr>
<tr><td>Enterprise</td><td>50 triệu</td><td>Chuỗi 10+ chi nhánh</td></tr>
</table>

<h2>Khi Nào Nên Triển Khai?</h2>
<p>Bạn nên triển khai Zalo Mini App tích điểm ngay khi:</p>
<ul>
<li>Có ít nhất 200–500 khách hàng thường xuyên</li>
<li>Khách quay lại mua hàng từ 2 lần/tháng trở lên</li>
<li>Đang dùng thẻ giấy hoặc chưa có loyalty nào</li>
<li>Muốn có data khách hàng để remarketing</li>
</ul>

<h2>Bắt Đầu Từ Đâu?</h2>
<p>Bước đầu tiên quan trọng nhất không phải là chọn phần mềm — mà là <strong>audit lại Zalo OA hiện tại</strong> để xem đang thất thoát bao nhiêu cơ hội.</p>
<p>Tôi cung cấp dịch vụ <strong>Soi Khám Zalo OA miễn phí</strong>: phân tích toàn bộ setup hiện tại, chỉ ra đúng 3–5 điểm thất thoát doanh thu, và đề xuất lộ trình triển khai loyalty phù hợp với ngành và quy mô của bạn.</p>"""

faq_data = [
    {"q": "Zalo Mini App tích điểm là gì?", "a": "Zalo Mini App tích điểm là chương trình loyalty chạy trực tiếp trong ứng dụng Zalo, cho phép khách hàng tích lũy điểm mỗi khi mua hàng và đổi điểm lấy ưu đãi — không cần tải app riêng."},
    {"q": "Chi phí triển khai Zalo Mini App tích điểm hết bao nhiêu?", "a": "Dùng nền tảng SaaS như CNV CDP: từ 10,8 triệu/năm (Basic) đến 50 triệu/năm (Enterprise). Tự build từ đầu: 150-300 triệu. Với 95% doanh nghiệp vừa và nhỏ, giải pháp SaaS là tối ưu nhất về chi phí và tốc độ triển khai."},
    {"q": "Doanh nghiệp nào phù hợp để triển khai Zalo Mini App tích điểm?", "a": "Phù hợp nhất với: chuỗi F&B, spa & beauty, retail & fashion, phòng gym, nha khoa — bất kỳ doanh nghiệp nào có khách hàng quay lại nhiều lần và muốn tăng retention rate."},
    {"q": "Zalo Mini App tích điểm khác thẻ loyalty giấy như thế nào?", "a": "Thẻ giấy không đo được hiệu quả, dễ mất, không gửi được thông báo tự động. Zalo Mini App tích điểm cho phép: theo dõi real-time, gửi ZNS nhắc đổi quà, phân nhóm khách theo hành vi, broadcast ưu đãi đúng lúc — chi phí thấp hơn và đo được ROI."},
    {"q": "Mất bao lâu để triển khai Zalo Mini App tích điểm?", "a": "Dùng nền tảng CNV CDP: 7-21 ngày làm việc tùy độ phức tạp. Tự build: 3-6 tháng. Gói Basic có thể go-live trong 7 ngày nếu chuẩn bị đủ nội dung và cấu hình OA."}
]

session = requests.Session()

# Login vào production
print("Đang login vào production...")
login = session.post(f"{BASE_URL}/admin/login", data={"username": "admin", "password": "cnv@2025"}, allow_redirects=True)
print(f"Login status: {login.status_code} | URL: {login.url}")

# Kiểm tra đã login chưa
me = session.get(f"{BASE_URL}/api/posts?status=published")
print(f"API check: {me.status_code}")

# Tạo bài viết
print("\nĐang tạo bài viết...")
data = {
    "title": "Zalo Mini App Tích Điểm: Hướng Dẫn Triển Khai Loyalty Cho Doanh Nghiệp 2026",
    "slug": "zalo-mini-app-tich-diem",
    "focus_keyword": "zalo mini app tích điểm",
    "seo_title": "Zalo Mini App Tích Điểm: Hướng Dẫn Triển Khai Loyalty 2026",
    "seo_description": "Hướng dẫn triển khai Zalo Mini App tích điểm cho doanh nghiệp 2026. So sánh giải pháp, chi phí thực tế, case study F&B & Retail đã tăng 40% tỉ lệ khách quay lại.",
    "industry": "Zalo",
    "status": "published",
    "post_type": "blog",
    "tags": "zalo mini app, tích điểm, loyalty, zalo oa, marketing automation",
    "excerpt": "Hướng dẫn đầy đủ cách triển khai chương trình tích điểm trên Zalo Mini App — từ chọn giải pháp, chi phí thực tế đến case study doanh nghiệp đã tăng 40% khách quay lại.",
    "faq_data": faq_data,
    "content": content
}

resp = session.post(f"{BASE_URL}/api/posts", json=data)
print(f"Create post: {resp.status_code}")
try:
    result = resp.json()
    print(f"Result: {result}")
    if resp.status_code == 201:
        print(f"\n✅ Thành công! Bài viết live tại:")
        print(f"   {BASE_URL}/blog/zalo-mini-app-tich-diem")
    elif "Slug đã tồn tại" in str(result):
        print("\n⚠️  Bài đã tồn tại trên production rồi!")
    else:
        print(f"\n❌ Lỗi: {result}")
except Exception as e:
    print(f"Parse error: {e} | Raw: {resp.text[:200]}")
