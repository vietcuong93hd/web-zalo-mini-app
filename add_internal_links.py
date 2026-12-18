# -*- coding: utf-8 -*-
"""Thêm internal links (bài viết liên quan) vào cuối mỗi bài blog."""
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
        print('  PUT error %d: %s' % (e.code, e.read().decode('utf-8')[:150]))
        return None

# Map: slug → (title ngắn, anchor text mô tả keyword)
POSTS_META = {
    'zalo-mini-app-fnb':            ('Zalo Mini App F&B',             'Triển khai Zalo Mini App F&B cho nhà hàng'),
    'cach-thu-data-zalo':           ('Thu Data Zalo',                  '5 cách thu data khách hàng trên Zalo'),
    'khai-thac-zns':                ('Khai Thác ZNS',                  'Hướng dẫn khai thác ZNS theo hành trình khách hàng'),
    'chi-phi-lam-zalo-mini-app':    ('Chi Phí Zalo Mini App',          'Bảng giá chi phí Zalo Mini App chi tiết 2026'),
    'zalo-oa-la-gi-huong-dan-setup':('Zalo Mini App Tích Điểm',        'Triển khai Zalo Mini App tích điểm loyalty'),
    'zalo-mini-app-vs-app-native':  ('Zalo Marketing 1 Người',         'Giải pháp Zalo Marketing vận hành 1 người'),
}

# Quan hệ liên quan: pid → [slug1, slug2, slug3]
RELATED = {
    1: ['zalo-oa-la-gi-huong-dan-setup', 'chi-phi-lam-zalo-mini-app', 'cach-thu-data-zalo'],
    2: ['khai-thac-zns', 'zalo-oa-la-gi-huong-dan-setup', 'zalo-mini-app-vs-app-native'],
    3: ['cach-thu-data-zalo', 'zalo-mini-app-fnb', 'zalo-mini-app-vs-app-native'],
    4: ['zalo-mini-app-fnb', 'zalo-oa-la-gi-huong-dan-setup', 'zalo-mini-app-vs-app-native'],
    5: ['zalo-mini-app-fnb', 'chi-phi-lam-zalo-mini-app', 'khai-thac-zns'],
    6: ['khai-thac-zns', 'cach-thu-data-zalo', 'zalo-oa-la-gi-huong-dan-setup'],
}

SENTINEL = '<!-- related-posts -->'

def build_related_block(slugs):
    items = ''
    for slug in slugs:
        meta = POSTS_META.get(slug)
        if not meta:
            continue
        _, anchor = meta
        items += ('<li><a href="/blog/%s">%s</a></li>\n' % (slug, anchor))
    return (
        '\n' + SENTINEL + '\n'
        '<h2>Bài Viết Liên Quan</h2>\n'
        '<ul>\n' + items + '</ul>\n'
    )

print('Adding internal links...')
for pid, related_slugs in RELATED.items():
    p = get_post(pid)
    content = p.get('content') or ''

    # Xóa block cũ nếu đã có (idempotent)
    if SENTINEL in content:
        content = content[:content.index(SENTINEL)].rstrip()

    new_content = content + build_related_block(related_slugs)

    r = put_post(pid, {
        'title': p.get('title'),
        'focus_keyword': p.get('focus_keyword'),
        'seo_description': p.get('seo_description'),
        'content': new_content,
        'status': 'published',
        'excerpt': p.get('excerpt') or '',
        'industry': p.get('industry') or '',
        'tags': p.get('tags') or '',
        'faq_data': p.get('faq_data'),
    })
    if r:
        print('  Post %d: score=%s words=%s — %d related links added' % (
            pid, r.get('seo_score'), r.get('word_count'), len(related_slugs)))
    else:
        print('  Post %d: FAILED' % pid)

print('\nDone. Mỗi bài giờ có 3 internal links đến bài liên quan.')
