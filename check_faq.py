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
for pid in [1, 2, 3, 4, 5, 6]:
    req2 = urllib.request.Request(BASE + '/api/posts/' + str(pid))
    req2.add_header('User-Agent', 'Mozilla/5.0')
    p = json.loads(opener.open(req2, timeout=15).read().decode('utf-8'))
    faq = p.get('faq_data') or ''
    slug = p.get('slug', '')
    print('Post %d [%s]: faq_data=%s' % (pid, slug, repr(faq[:80]) if faq else 'EMPTY'))
