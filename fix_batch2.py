# -*- coding: utf-8 -*-
"""Fix posts 24, 25, 26, 28: title exact kw match + desc ≤160c."""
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
        print('  PUT error %d: %s' % (e.code, e.read().decode('utf-8')[:200]))
        return None

# (pid, new_title, new_desc)
FIXES = [
    (24,
     'Zalo Marketing Spa: Tăng 50% Khách Quay Lại',
     'Zalo marketing spa: hệ thống 4 lớp tăng 50% khách quay lại — ZNS nhắc lịch, broadcast phân nhóm, Mini App loyalty và win-back. Case study thực tế.'),
    (25,
     'Zalo Mini App Bán Lẻ: Loyalty Cho Chuỗi Retail 2026',
     'Zalo mini app bán lẻ: thay thế loyalty card giấy, tích điểm tự động, phân hạng VIP và flash sale cá nhân hóa. Lộ trình và chi phí triển khai 2026.'),
    (26,
     'Zalo Marketing Giáo Dục: Tăng Retention Học Viên',
     'Zalo marketing giáo dục: 4 use case tăng retention — nuôi dưỡng lead, onboarding, báo cáo tiến độ, referral. Case study trung tâm Anh ngữ 300 học viên.'),
    (28,
     'Đo ROI Zalo Marketing: KPI Và Dashboard Thực Tế',
     'Đo ROI Zalo marketing: KPI theo kênh OA/ZNS/Mini App, công thức tính ROI, dashboard mẫu và benchmark theo ngành. Dữ liệu từ 100+ doanh nghiệp Việt Nam.'),
]

for pid, new_title, new_desc in FIXES:
    print('Desc len %d: %s' % (len(new_desc), new_desc[:40]))
    p = get_post(pid)
    r = put_post(pid, {
        'title': new_title,
        'focus_keyword': p['focus_keyword'],
        'seo_description': new_desc,
        'content': p['content'],
        'status': 'published',
        'excerpt': p.get('excerpt') or '',
        'industry': p.get('industry') or 'all',
        'tags': p.get('tags') or '',
        'faq_data': p.get('faq_data'),
    })
    if r:
        print('  Post %d: score=%s — %s' % (pid, r.get('seo_score'), new_title))
    else:
        print('  Post %d: FAILED' % pid)
