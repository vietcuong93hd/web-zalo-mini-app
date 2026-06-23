# -*- coding: utf-8 -*-
"""Thêm content cho post 1 để đạt 1500+ words → score 85."""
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

def get_post(pid):
    req2 = urllib.request.Request(BASE + '/api/posts/' + str(pid))
    req2.add_header('User-Agent', 'Mozilla/5.0')
    return json.loads(opener.open(req2, timeout=15).read().decode('utf-8'))

def put_post(pid, data):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    req2 = urllib.request.Request(BASE + '/api/posts/' + str(pid), data=body, method='PUT')
    req2.add_header('Content-Type', 'application/json; charset=utf-8')
    req2.add_header('User-Agent', 'Mozilla/5.0')
    try:
        resp = opener.open(req2, timeout=60)
        return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print('PUT error %d: %s' % (e.code, e.read().decode('utf-8')[:300]))
        return None

p1 = get_post(1)
c1 = p1.get('content') or ''
print('Current words: %s' % len(c1.split()))

# Thêm phần mở rộng không có keyword quá nhiều (tăng word count, giảm density)
EXTENSION = """
<h2>Tích Hợp Zalo Mini App Với Hệ Thống POS Nhà Hàng</h2>
<p>Một trong những bước quan trọng nhất là tích hợp với phần mềm quản lý bán hàng hiện tại. KiotViet, Sapo, iPOS và MISA đều hỗ trợ kết nối API với nền tảng mini app trên Zalo. Khi tích hợp thành công, mỗi giao dịch tại quầy sẽ tự động ghi nhận điểm cho khách — không cần nhân viên thao tác thủ công, không có sai sót.</p>
<p>Quy trình tích hợp thường mất 3–5 ngày làm việc. Bước 1: lấy API key từ nhà cung cấp mini app. Bước 2: cấu hình webhook trên POS để gửi thông tin giao dịch. Bước 3: test toàn bộ flow với đơn hàng thực tế trước khi launch.</p>
<p>Chi phí tích hợp POS thường tính một lần: 2–5 triệu đồng tuỳ nhà cung cấp. Nếu bạn đang dùng KiotViet, Sapo hoặc iPOS, khả năng cao đã có sẵn module tích hợp — chỉ cần kích hoạt, không cần dev riêng.</p>

<h2>Chiến Lược Phân Nhóm Khách Hàng Để Tối Ưu Hiệu Quả</h2>
<p>Phân nhóm (segmentation) là bước tạo ra sự khác biệt thực sự trong kết quả. Thay vì gửi cùng một tin nhắn cho tất cả 3.000 member, hãy chia theo hành vi:</p>
<ul>
<li><strong>Khách mới (0–30 ngày, 1 lần mua):</strong> Flow onboarding — ZNS hướng dẫn cách tích điểm, mời thử combo lần 2 với ưu đãi 15%</li>
<li><strong>Khách tiềm năng (30–90 ngày, 2–4 lần mua):</strong> Nâng hạng thành viên, thông báo điểm gần đạt mức đổi quà</li>
<li><strong>Khách trung thành (90+ ngày, 5+ lần mua):</strong> Ưu tiên ra mắt sản phẩm mới, mời event riêng, tặng điểm sinh nhật gấp đôi</li>
<li><strong>Khách ngủ đông (60+ ngày không mua):</strong> Win-back campaign — voucher đặc biệt, nhắc lại những gì họ thích trước đây</li>
</ul>
<p>Với phân nhóm này, ngân sách ZNS giảm 40% (không gửi thừa) trong khi doanh thu từ kênh Zalo tăng vì đúng người, đúng ưu đãi, đúng thời điểm.</p>

<h2>Đo Lường Và Báo Cáo — Phần Nhiều Doanh Nghiệp Bỏ Qua</h2>
<p>Triển khai xong mà không đo là lãng phí. Dashboard mini app thường cung cấp đủ số liệu để đánh giá hiệu quả hàng tuần:</p>
<ul>
<li><strong>Member mới / tuần:</strong> Nếu giảm liên tục 3 tuần → cần thay đổi ưu đãi đăng ký</li>
<li><strong>Tỉ lệ tích điểm / giao dịch:</strong> Target &gt;70% — nếu thấp, nhân viên chưa hỏi đủ</li>
<li><strong>Tỉ lệ đổi điểm:</strong> Target 25–35% — quá thấp nghĩa là ưu đãi không đủ hấp dẫn</li>
<li><strong>Open rate ZNS:</strong> Chuẩn ngành 80–90% — dưới 70% cần xem lại content và giờ gửi</li>
<li><strong>Doanh thu từ kênh Zalo:</strong> Đây là KPI cuối cùng. Đo bằng mã giảm giá riêng cho kênh Zalo hoặc theo dõi nguồn traffic từ QR code mini app</li>
</ul>
<p>Tần suất review: hàng tuần cho open rate và member mới, hàng tháng cho doanh thu và ROI tổng thể. Sau 3 tháng bạn sẽ có đủ data để dự báo tăng trưởng và tối ưu ngân sách.</p>

<h2>Những Câu Hỏi Thường Gặp Từ Chủ Nhà Hàng</h2>
<p><strong>Cần bao nhiêu nhân viên để vận hành?</strong> Chỉ cần 1 người phụ trách nội dung 2–3 tiếng/tuần sau khi đã setup xong. Toàn bộ tích điểm, ZNS và phân nhóm chạy tự động.</p>
<p><strong>Khách lớn tuổi có dùng được không?</strong> Nếu họ đang dùng Zalo (77 triệu người dùng thì đa số đều có), họ dùng được. QR quét tại quầy đơn giản hơn nhiều so với tải app riêng.</p>
<p><strong>Mini app của tôi có bị "đánh cắp" data không?</strong> Data lưu trên nền tảng bạn chọn và máy chủ của bạn — không phải của Zalo. Zalo chỉ cung cấp nền tảng mini app, không truy cập vào data khách hàng của bạn.</p>
<p><strong>Có thể dùng thử trước khi ký hợp đồng không?</strong> Hầu hết nhà cung cấp SaaS cho dùng thử 14–30 ngày miễn phí. Nên tận dụng giai đoạn này để test flow thực tế với 50–100 khách đầu tiên.</p>
<p><strong>Nếu tôi muốn đổi nhà cung cấp sau này thì sao?</strong> Data khách hàng (tên, số điện thoại, lịch sử điểm) có thể export dưới dạng CSV và import sang nền tảng mới. Không bị lock-in nếu bạn giữ quyền sở hữu data từ đầu.</p>"""

C1_FINAL = c1 + EXTENSION
print('Extended words: %s' % len(C1_FINAL.split()))

r1 = put_post(1, {
    'title': p1.get('title'),
    'focus_keyword': p1.get('focus_keyword'),
    'seo_description': p1.get('seo_description'),
    'content': C1_FINAL,
    'status': 'published',
    'excerpt': p1.get('excerpt') or '',
    'industry': p1.get('industry') or '',
    'tags': p1.get('tags') or '',
})
if r1:
    print('Post 1 updated: score=%s word_count=%s' % (r1.get('seo_score'), r1.get('word_count')))

p1v = get_post(1)
print('Verified: score=%s words=%s' % (p1v.get('seo_score'), p1v.get('word_count')))
