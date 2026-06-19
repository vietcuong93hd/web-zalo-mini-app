import sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')
conn = sqlite3.connect('zalominiapp.db')

CTA = (
    '<div style="background:linear-gradient(135deg,#0D2153 0%,#1A3570 100%);border-radius:16px;padding:28px 32px;margin:40px 0;color:#fff">'
    '<div style="font-size:12px;font-weight:700;color:#E8A020;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px">Miễn phí — chỉ mất 3 phút</div>'
    '<h3 style="font-size:20px;font-weight:800;margin:0 0 10px">Zalo OA của bạn đang bỏ lỡ bao nhiêu doanh thu?</h3>'
    '<p style="font-size:13px;color:rgba(255,255,255,.75);margin:0 0 20px;line-height:1.7">Làm bài kiểm tra 8 câu hỏi — nhận ngay báo cáo 26 tiêu chí sức khoẻ Zalo OA và lộ trình 90 ngày cá nhân hóa theo ngành.</p>'
    '<a href="/audit" style="display:inline-block;background:#E8A020;color:#0D2153;font-weight:800;font-size:14px;padding:12px 28px;border-radius:10px;text-decoration:none">Kiểm tra Zalo OA miễn phí →</a>'
    '</div>'
)

RELATED = (
    '<h2>Bài viết liên quan</h2><ul>'
    '<li><a href="/blog/zalo-mini-app-tich-diem">Zalo Mini App Tích Điểm: Hướng Dẫn Triển Khai Loyalty</a></li>'
    '<li><a href="/blog/zalo-mini-app-fnb">Zalo Mini App Cho Ngành F&B: Hướng Dẫn Toàn Diện</a></li>'
    '<li><a href="/blog/cach-thu-data-zalo">5 Cách Thu Data Khách Hàng Trên Zalo Hiệu Quả Nhất</a></li>'
    '<li><a href="/blog/khai-thac-zns">ZNS Là Gì? Khai Thác ZNS Theo Hành Trình Khách Hàng</a></li>'
    '</ul>'
)

c2 = (
    '<h1>5 Cách Thu Data Khách Hàng Trên Zalo Hiệu Quả Nhất</h1>'
    '<p>Data khách hàng là tài sản quan trọng nhất của doanh nghiệp hiện đại. Trên Zalo — nền tảng với hơn 77 triệu người dùng tại Việt Nam — việc thu thập data đúng cách không chỉ giúp bạn tiếp cận lại khách hàng mà còn tạo nền tảng cho toàn bộ chiến lược CRM và marketing automation.</p>'

    '<h2>1. Thu Data Qua Zalo Mini App Tích Điểm</h2>'
    '<p>Đây là cách bền vững nhất. Khi khách đăng ký thẻ thành viên qua <a href="/blog/zalo-mini-app-tich-diem">Zalo Mini App</a>, họ chủ động cung cấp số điện thoại đã xác thực, tên, ngày sinh và lịch sử giao dịch. Data 1st-party — chất lượng cao nhất, không lo pháp lý.</p>'

    '<h2>2. Thu Data Qua Zalo OA Follow</h2>'
    '<p>Khi người dùng nhấn Quan tâm OA, bạn nhận Zalo UID — định danh duy nhất. Cần kết hợp thêm form để lấy SĐT và thông tin đầy đủ. Mẹo: đặt voucher hoặc tài liệu miễn phí sau nút Quan tâm để tăng tỉ lệ follow 3–5 lần.</p>'

    '<h2>3. Thu Data Qua Form Trong Mini App</h2>'
    '<p>Tạo form đăng ký với ưu đãi hấp dẫn: voucher lần đầu, quà sinh nhật, tư cách VIP. Form native trong Mini App có tỉ lệ hoàn thành cao hơn form web vì giao diện mượt và thông tin Zalo tự điền một phần.</p>'

    '<h2>4. Thu Data Qua QR Code Tại Điểm Bán</h2>'
    '<p>Đặt QR tại quầy thu ngân, bàn ăn, fitting room — dẫn thẳng vào Mini App. Zalo tự nhận diện tài khoản, không cần gõ SĐT thủ công. Tỉ lệ chuyển đổi tại điểm bán đạt 40–60%. Phổ biến nhất tại <a href="/blog/zalo-mini-app-fnb">chuỗi F&B</a>, bán lẻ, spa.</p>'

    '<h2>5. Thu Data Qua ZNS Chăm Sóc</h2>'
    '<p><a href="/blog/khai-thac-zns">ZNS</a> giúp làm giàu data theo thời gian: gửi ZNS xác nhận → khách click vào Mini App → cập nhật thêm thông tin. Biến UID ban đầu thành hồ sơ đầy đủ sau 3–5 lần tương tác.</p>'

    '<h2>Tổng Kết: Kết Hợp 5 Cách Thành Vòng Lặp</h2>'
    '<p>QR điểm bán → thu UID → form Mini App bổ sung thông tin → OA follow mở kênh giao tiếp → ZNS chăm sóc làm giàu data → loyalty tích điểm tạo data giao dịch thực tế. Doanh nghiệp triển khai đầy đủ thường đạt CLV tăng 2–3 lần và chi phí re-marketing giảm 40–60%.</p>'
    + RELATED + CTA
)

c3 = (
    '<h1>ZNS Là Gì? Hướng Dẫn Khai Thác ZNS Theo Hành Trình Khách Hàng</h1>'
    '<p>ZNS (Zalo Notification Service) là dịch vụ gửi tin nhắn thông báo chính thức của Zalo — cho phép doanh nghiệp chủ động tiếp cận khách hàng qua số điện thoại với tỉ lệ đọc lên đến 95%. Nếu đang vận hành Zalo OA, ZNS là công cụ không thể bỏ qua.</p>'

    '<h2>ZNS Khác Gì Broadcast Thường?</h2>'
    '<p>Broadcast gửi đến người đã follow OA, tỉ lệ đọc 10–25%, miễn phí nhưng bị giới hạn. ZNS gửi đến bất kỳ SĐT nào có Zalo, tỉ lệ đọc 85–95%, tính phí ~200–500 đồng/tin, nội dung phải là giao dịch hoặc chăm sóc. Hai kênh bổ trợ nhau — không thay thế nhau.</p>'

    '<h2>5 Loại ZNS Quan Trọng Nhất</h2>'
    '<p><strong>1. ZNS xác nhận giao dịch</strong> — gửi ngay sau đặt hàng/đặt lịch. Tỉ lệ đọc 90%+ vì khách đang chờ thông tin.</p>'
    '<p><strong>2. ZNS nhắc lịch hẹn</strong> — gửi trước 24h và 2h. Giảm no-show 30–40% tại spa, clinic, fitness.</p>'
    '<p><strong>3. ZNS chăm sóc sau mua</strong> — gửi 2–3 ngày sau dịch vụ, hỏi trải nghiệm, gợi ý upsell.</p>'
    '<p><strong>4. ZNS sinh nhật</strong> — kèm voucher. Tỉ lệ dùng voucher 25–40%, cao gấp 5 lần broadcast thường.</p>'
    '<p><strong>5. ZNS điểm sắp hết hạn</strong> — tạo urgency tự nhiên, kéo khách quay lại không cần giảm giá thêm.</p>'

    '<h2>ZNS Theo Hành Trình Khách Hàng</h2>'
    '<p><strong>Acquisition:</strong> ZNS chào mừng khi follow OA, tặng voucher lần đầu.<br>'
    '<strong>Activation:</strong> ZNS xác nhận đơn đầu tiên, hướng dẫn dùng <a href="/blog/zalo-mini-app-tich-diem">Mini App loyalty</a>.<br>'
    '<strong>Retention:</strong> ZNS nhắc lịch, sinh nhật, thông báo điểm thưởng.<br>'
    '<strong>Win-back:</strong> ZNS sau 30 ngày không mua, ưu đãi đặc biệt khách lâu không quay lại.</p>'

    '<h2>Chi Phí ZNS 2025</h2>'
    '<p>ZNS thông thường: ~200–350 đồng/tin. ZNS có nút bấm: ~350–500 đồng/tin. Với 500 khách active, chiến dịch sinh nhật hàng tháng (~40 tin) chỉ tốn 14.000–20.000 đồng — trong khi mỗi khách quay lại mang về 200.000–2.000.000 đồng doanh thu.</p>'

    '<h2>Bắt Đầu Triển Khai ZNS</h2>'
    '<ol>'
    '<li>Đăng ký Zalo OA Official (tích vàng) — bắt buộc để dùng ZNS</li>'
    '<li>Tạo và gửi template lên Zalo phê duyệt (1–3 ngày làm việc)</li>'
    '<li>Kết nối API vào CRM/CDP để trigger tự động theo hành trình</li>'
    '<li>Kết hợp với <a href="/blog/cach-thu-data-zalo">chiến lược thu data</a> để tối đa hiệu quả</li>'
    '</ol>'
    + RELATED + CTA
)

conn.execute('UPDATE posts SET content=? WHERE id=2', (c2,))
conn.execute('UPDATE posts SET content=? WHERE id=3', (c3,))

for pid in [1, 4, 5]:
    row = conn.execute('SELECT content FROM posts WHERE id=?', (pid,)).fetchone()
    if row:
        existing = row[0] or ''
        if 'Kiểm tra Zalo OA miễn phí' not in existing:
            conn.execute('UPDATE posts SET content=? WHERE id=?', (existing + RELATED + CTA, pid))

conn.commit()

for p in conn.execute('SELECT id, slug, length(content) len FROM posts ORDER BY id').fetchall():
    print(f'ID {p[0]} | {p[1][:40]} | {p[2]} chars')

conn.close()
print('Done')
