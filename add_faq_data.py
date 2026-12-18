# -*- coding: utf-8 -*-
"""Thêm faq_data JSON cho 6 bài blog → kích hoạt FAQPage schema → rich snippet Google + GEO citation."""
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

def get_post(pid):
    r = urllib.request.Request(BASE + '/api/posts/' + str(pid))
    r.add_header('User-Agent', 'Mozilla/5.0')
    return json.loads(opener.open(r, timeout=15).read().decode('utf-8'))

def put_post(pid, data):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    r = urllib.request.Request(BASE + '/api/posts/' + str(pid), data=body, method='PUT')
    r.add_header('Content-Type', 'application/json; charset=utf-8')
    r.add_header('User-Agent', 'Mozilla/5.0')
    try:
        resp = opener.open(r, timeout=60)
        return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print('PUT error %d: %s' % (e.code, e.read().decode('utf-8')[:200]))
        return None

# FAQ data cho từng bài (format: [{q, a}, ...])
FAQS = {
    1: [
        {"q": "Zalo Mini App F&B có cần khách hàng cài app riêng không?",
         "a": "Không. Zalo Mini App F&B chạy hoàn toàn trong ứng dụng Zalo, khách hàng không cần tải thêm app riêng. Đây là lợi thế lớn nhất so với loyalty app truyền thống — tỉ lệ đăng ký thường cao hơn 3–5 lần."},
        {"q": "Zalo Mini App F&B có tích hợp với phần mềm POS không?",
         "a": "Có. Các phần mềm POS phổ biến tại Việt Nam như KiotViet, Sapo, iPOS và MISA đều hỗ trợ tích hợp API với Zalo Mini App F&B. Khi tích hợp, điểm được cộng tự động sau mỗi giao dịch mà không cần nhân viên thao tác thủ công."},
        {"q": "Chi phí triển khai Zalo Mini App F&B là bao nhiêu?",
         "a": "Chi phí Zalo Mini App F&B dao động từ 5–25 triệu đồng/tháng tuỳ quy mô. Startup 1–3 cơ sở nên dùng gói SaaS (8–15 triệu/tháng). Chuỗi 5+ cơ sở nên custom flow để tối ưu trải nghiệm. ROI trung bình đạt 300–800% trong 6 tháng nếu vận hành đúng."},
        {"q": "Mất bao lâu để triển khai Zalo Mini App F&B?",
         "a": "Thông thường mất 2–4 tuần: tuần 1–2 setup OA và Mini App, tuần 3–4 tích hợp POS, tạo template ZNS và launch. Sau 4 tuần đã có thể đo được KPI đầu tiên như tỉ lệ đăng ký thành viên và open rate ZNS welcome."},
        {"q": "Zalo Mini App F&B phù hợp với loại hình nhà hàng nào?",
         "a": "Zalo Mini App F&B phù hợp với hầu hết các mô hình F&B: chuỗi café, nhà hàng, fast food, quán lẩu, tiệm bánh. Hiệu quả nhất khi khách hàng có tần suất quay lại từ 1–2 lần/tháng trở lên. Đơn lẻ 1 cơ sở cũng triển khai được với gói SaaS cơ bản."},
    ],
    2: [
        {"q": "Thu data khách hàng trên Zalo có cần app riêng không?",
         "a": "Không. Cách hiệu quả nhất để thu data khách hàng trên Zalo là dùng Zalo Mini App — chạy ngay trong Zalo, khách không cần tải thêm gì. Khi đăng ký thành viên, số điện thoại được tự động lấy từ tài khoản Zalo đã xác thực, đảm bảo data sạch."},
        {"q": "Cần thu bao nhiêu data Zalo thì đủ để chạy chiến dịch ZNS hiệu quả?",
         "a": "Từ 500 contact có phân nhóm là đủ để chạy chiến dịch ZNS đầu tiên có ý nghĩa. Không cần đợi đủ 10.000 — thực tế 500 data chất lượng (đúng target) hiệu quả hơn 5.000 data random nhiều lần."},
        {"q": "Có thể mua data số điện thoại để gửi ZNS không?",
         "a": "Không nên. Data mua ngoài vi phạm điều khoản sử dụng của Zalo và Luật Bảo vệ Dữ liệu Cá nhân (PDPA). Tỉ lệ bị chặn (block) rất cao, OA có nguy cơ bị khóa. Data tự thu từ khách hàng thực sự mới có giá trị và bền vững lâu dài."},
        {"q": "Phương pháp nào thu data Zalo rẻ nhất cho doanh nghiệp nhỏ?",
         "a": "QR code theo dõi OA là cách rẻ nhất — chi phí gần như bằng 0, chỉ mất công in QR và đặt tại điểm bán. Tuy nhiên, chỉ có follower OA, chưa có số điện thoại. Bước tiếp theo là dẫn khách vào Mini App hoặc form đăng ký để thu thêm thông tin đầy đủ."},
        {"q": "Data Zalo khác data Facebook Ads như thế nào?",
         "a": "Data Zalo thường 'sạch' hơn vì người dùng đăng ký Zalo bằng số điện thoại thật và xác thực SIM. Tỉ lệ số ảo thấp. Ngoài ra, ZNS trên Zalo có tỉ lệ đọc 85–95%, cao hơn nhiều so với email (20%) hay Facebook Messenger (30%)."},
    ],
    3: [
        {"q": "ZNS là gì và khác gì so với tin nhắn OA thông thường?",
         "a": "ZNS (Zalo Notification Service) là dịch vụ thông báo chính thức của Zalo, gửi được đến bất kỳ số điện thoại nào đăng ký Zalo kể cả người chưa follow OA. Tin nhắn OA chỉ gửi được cho follower. ZNS có tỉ lệ đọc 85–95%, cao hơn hẳn tin nhắn OA thông thường."},
        {"q": "Chi phí gửi ZNS là bao nhiêu?",
         "a": "Chi phí ZNS dao động 300–700 VNĐ/tin tuỳ loại template và nhà cung cấp dịch vụ. Với 1.000 khách hàng, chi phí ZNS hàng tháng thường chỉ từ 200.000–500.000 VNĐ — rẻ hơn rất nhiều so với SMS hay Facebook Ads."},
        {"q": "ZNS có thể gửi hình ảnh hoặc video không?",
         "a": "Không. ZNS chỉ gửi text và link, không hỗ trợ ảnh hay video trong tin nhắn chuẩn. Để gửi nội dung hình ảnh, cần dùng broadcast OA (chỉ dành cho follower) hoặc tạo landing page có ảnh và gửi link qua ZNS."},
        {"q": "Mất bao lâu để template ZNS được Zalo duyệt?",
         "a": "ZNS Promotional thường mất 1–3 ngày làm việc để Zalo duyệt template. ZNS Transactional (xác nhận đơn hàng, mã OTP) thường được duyệt trong vài giờ. Cần chuẩn bị và nộp template trước chiến dịch ít nhất 1 tuần để tránh trễ kế hoạch."},
        {"q": "Có thể gửi ZNS cho khách chưa follow Zalo OA không?",
         "a": "Có — đây là điểm mạnh nhất của ZNS. Chỉ cần có số điện thoại đã đăng ký Zalo là có thể gửi ZNS Transactional. Tuy nhiên ZNS Promotional yêu cầu khách đã follow OA hoặc có sự đồng ý nhận thông báo trước."},
    ],
    4: [
        {"q": "Chi phí làm Zalo Mini App hết bao nhiêu tiền?",
         "a": "Chi phí Zalo Mini App dao động từ 8–80 triệu đồng/tháng tuỳ quy mô: gói SaaS cho startup (8–15 triệu), gói SME có customize (15–30 triệu), gói Enterprise cho chuỗi lớn (30–80 triệu). Có thể dùng thử miễn phí 14–30 ngày ở hầu hết các nhà cung cấp."},
        {"q": "Zalo Mini App tốn kém hơn hay rẻ hơn so với app riêng?",
         "a": "Rẻ hơn rất nhiều. App riêng (iOS + Android) tốn 200–500 triệu để phát triển, chưa kể chi phí duy trì và chỉ có 12% khách chịu tải. Zalo Mini App dùng ngay trong Zalo, không cần tải thêm, chi phí chỉ bằng 5–10% so với app riêng."},
        {"q": "Chi phí ZNS hàng tháng tính như thế nào?",
         "a": "Chi phí ZNS tính theo số tin gửi: 300–700 VNĐ/tin tuỳ template. Ví dụ: gửi ZNS sinh nhật cho 100 khách/tháng × 500 VNĐ = 50.000 VNĐ. Doanh nghiệp 1.000 khách chạy đủ 3 loại ZNS tốn khoảng 200.000–500.000 VNĐ/tháng."},
        {"q": "Có phí ẩn nào khi triển khai Zalo Mini App không?",
         "a": "Các khoản chi phí cần tính đủ: phí nền tảng hàng tháng, phí tích hợp POS một lần (2–5 triệu), phí ZNS theo số tin gửi, phí OA chính thức (nếu chưa có). Không có phí ẩn nếu đọc kỹ hợp đồng và hỏi rõ trước khi ký."},
        {"q": "ROI khi đầu tư vào Zalo Mini App thường là bao nhiêu?",
         "a": "ROI trung bình đạt 300–600% trong 6–12 tháng đầu khi triển khai đúng: có đủ ZNS automation, broadcast phân nhóm, và chương trình tích điểm hoạt động. Yếu tố quan trọng nhất là vận hành đều đặn, không bỏ bê sau khi setup xong."},
    ],
    5: [
        {"q": "Zalo Mini App tích điểm có cần khách tải app riêng không?",
         "a": "Không. Zalo Mini App tích điểm chạy hoàn toàn trong Zalo — ứng dụng mà 77 triệu người Việt Nam đã cài sẵn. Khách chỉ cần quét QR hoặc click link để mở Mini App, đăng ký trong 30 giây, và bắt đầu tích điểm ngay."},
        {"q": "Zalo Mini App tích điểm tích hợp được với KiotViet và Sapo không?",
         "a": "Có. Phần lớn nền tảng Zalo Mini App tích điểm hiện nay đều có sẵn module tích hợp với KiotViet, Sapo, iPOS và MISA. Điểm được cộng tự động sau mỗi giao dịch POS, không cần nhân viên thao tác thủ công."},
        {"q": "Bao lâu thì thấy kết quả từ Zalo Mini App tích điểm?",
         "a": "Thường thấy kết quả sau 4–8 tuần kể từ khi có đủ 200+ member đầu tiên và chạy ít nhất 2 chiến dịch ZNS phân nhóm. KPI đo được sớm nhất: tỉ lệ đăng ký và open rate ZNS welcome (trong tuần đầu). Tỉ lệ quay lại và doanh thu cần đo sau 30–60 ngày."},
        {"q": "Tỉ lệ tích điểm hợp lý là bao nhiêu?",
         "a": "Công thức phổ biến: 10.000 VNĐ chi tiêu = 1 điểm, 100 điểm = voucher 20.000 VNĐ (tương đương 2% cashback). Tỉ lệ này đủ hấp dẫn để khuyến khích tích điểm nhưng không gây lỗ cho doanh nghiệp. Điều chỉnh tuỳ biên lợi nhuận ngành."},
        {"q": "Zalo Mini App tích điểm phù hợp với ngành nào?",
         "a": "Phù hợp nhất với các ngành có khách hàng quay lại thường xuyên: F&B (café, nhà hàng, fast food), Retail (thời trang, mỹ phẩm, siêu thị nhỏ), Spa & Beauty, Fitness, Giáo dục và Y tế. Hiệu quả nhất khi tần suất mua trung bình từ 1 lần/tháng trở lên."},
    ],
    6: [
        {"q": "Giải pháp Zalo Marketing vận hành 1 người có thực sự khả thi không?",
         "a": "Hoàn toàn khả thi. Với setup automation đúng (ZNS trigger, phân nhóm tự động, lịch broadcast chuẩn bị trước), 1 người có thể quản lý 5.000–10.000 khách hàng trên Zalo chỉ với 2–3 tiếng/tuần. Hơn 200 doanh nghiệp SME Việt Nam đang áp dụng mô hình này."},
        {"q": "Cần bao lâu để hệ thống Zalo Marketing 1 người chạy ổn định?",
         "a": "Thường mất 4–6 tuần từ lúc setup đến khi automation chạy trơn tru. Tuần 1–2: setup OA và Mini App. Tuần 3–4: cấu hình ZNS trigger và broadcast đầu tiên. Tuần 5–6: đo KPI và tối ưu. Sau đó chỉ cần 2 tiếng/tuần để duy trì."},
        {"q": "Chi phí hàng tháng cho giải pháp Zalo Marketing vận hành 1 người là bao nhiêu?",
         "a": "Tổng chi phí thường dao động 8–16 triệu/tháng: nền tảng Mini App SaaS (8–15 triệu) + ZNS hàng tháng (200.000–500.000 VNĐ). So với thuê 1 nhân viên marketing (12–18 triệu/tháng chưa tính BHXH), chi phí tương đương nhưng hệ thống chạy 24/7, không nghỉ phép."},
        {"q": "Không biết kỹ thuật có tự vận hành Zalo Marketing được không?",
         "a": "Được. Các nền tảng SaaS Zalo Mini App hiện nay đều có giao diện kéo thả, không cần biết code. Mất khoảng 1–2 tuần để làm quen với workflow. Phần cần học nhiều nhất là viết nội dung ZNS và broadcast — đây là kỹ năng marketing, không phải kỹ thuật."},
        {"q": "Sau này muốn mở rộng team thì hệ thống Zalo Marketing 1 người có chuyển giao được không?",
         "a": "Rất dễ chuyển giao vì hệ thống đã có quy trình rõ ràng: lịch broadcast, trigger ZNS, phân nhóm khách hàng đều được document. Onboard nhân viên mới chỉ mất 1–2 ngày. Thực ra xây hệ thống trước khi tuyển người là cách tốt nhất để scale bền vững."},
    ],
}

print('Adding FAQ data to all posts...')
for pid, faqs in FAQS.items():
    p = get_post(pid)
    r = put_post(pid, {
        'title': p.get('title'),
        'focus_keyword': p.get('focus_keyword'),
        'seo_description': p.get('seo_description'),
        'content': p.get('content'),
        'status': 'published',
        'excerpt': p.get('excerpt') or '',
        'industry': p.get('industry') or '',
        'tags': p.get('tags') or '',
        'faq_data': faqs,
    })
    if r:
        print('  Post %d: score=%s faq_count=%d OK' % (pid, r.get('seo_score'), len(faqs)))
    else:
        print('  Post %d: FAILED' % pid)

print('\nVerifying...')
for pid in FAQS:
    p = get_post(pid)
    faq = p.get('faq_data') or ''
    try:
        items = json.loads(faq) if isinstance(faq, str) else faq
        n = len(items) if items else 0
    except:
        n = 0
    print('  Post %d [%s]: %d FAQ items' % (pid, p.get('slug',''), n))

print('\nDone. FAQ schema sẽ kích hoạt rich snippet khi Google crawl lại.')
