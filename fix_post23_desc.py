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
    resp = opener.open(r, timeout=60)
    return json.loads(resp.read().decode('utf-8'))

p = get_post(23)
NEW_DESC = 'So sánh Zalo OA vs Facebook Page theo 7 tiêu chí: chi phí, reach, data, loyalty. Chiến lược kết hợp 2 kênh tối ưu cho SME Việt Nam 2026.'
print('Desc length: %d' % len(NEW_DESC))
r = put_post(23, {
    'title': p['title'],
    'focus_keyword': p['focus_keyword'],
    'seo_description': NEW_DESC,
    'content': p['content'],
    'status': 'published',
    'excerpt': p.get('excerpt') or '',
    'industry': p.get('industry') or 'all',
    'tags': p.get('tags') or '',
    'faq_data': p.get('faq_data'),
})
print('Post 23: score=%s words=%s' % (r.get('seo_score'), r.get('word_count')))
