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
    try:
        p = json.loads(opener.open(req2, timeout=15).read().decode('utf-8'))
        title = p.get('title', '')
        desc = p.get('seo_description') or ''
        kw = p.get('focus_keyword', '')
        words = p.get('word_count', 0)
        score = p.get('seo_score', 0)
        print('Post %d: score=%s words=%s title(%dc) kw=[%s] desc(%dc)' % (pid, score, words, len(title), kw, len(desc)))
    except Exception as e:
        print('Post %d: ERROR %s' % (pid, e))
