# -*- coding: utf-8 -*-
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
        print('PUT error %d: %s' % (e.code, e.read().decode('utf-8')[:200]))
        return None

p6 = get_post(6)
c6 = p6.get('content') or ''
print('Words: %s' % len(c6.split()))

# Desc mới <= 160c
NEW_DESC = 'Giải pháp Zalo Marketing vận hành 1 người: tự động hóa broadcast, ZNS và chăm sóc khách hàng chỉ 2 tiếng/tuần — cho 200+ doanh nghiệp SME Việt Nam.'
print('Desc length: %d' % len(NEW_DESC))

# Thêm đoạn ngắn để đủ 1500+ words
TAIL = ('\n<h2>Bắt Đầu Từ Đâu Khi Chưa Có Hệ Thống?</h2>\n'
        '<p>Nếu bạn đang bắt đầu từ con số 0, đừng cố gắng setup tất cả cùng lúc. '
        'Lộ trình được khuyến nghị: tuần 1 — lập Zalo OA chính thức và thu 100 follower đầu tiên; '
        'tuần 2–3 — chạy chiến dịch thu data qua QR hoặc Mini App; '
        'tuần 4 — setup 3 ZNS trigger cơ bản (welcome, nhắc điểm, sinh nhật); '
        'tháng 2 — bắt đầu broadcast định kỳ và đo KPI. '
        'Chỉ sau 60 ngày, <strong>giải pháp Zalo Marketing vận hành 1 người</strong> '
        'của bạn đã có thể chạy ổn định mà không cần can thiệp hàng ngày.</p>\n')

C6_FINAL = c6 + TAIL
print('Final words: %d' % len(C6_FINAL.split()))

r = put_post(6, {
    'title': p6.get('title'),
    'focus_keyword': p6.get('focus_keyword'),
    'seo_description': NEW_DESC,
    'content': C6_FINAL,
    'status': 'published',
    'excerpt': p6.get('excerpt') or '',
    'industry': p6.get('industry') or '',
    'tags': p6.get('tags') or '',
})
if r:
    print('Updated: score=%s word_count=%s' % (r.get('seo_score'), r.get('word_count')))

p6v = get_post(6)
print('Verified: score=%s words=%s desc(%dc)' % (
    p6v.get('seo_score'), p6v.get('word_count'), len(p6v.get('seo_description') or '')))
