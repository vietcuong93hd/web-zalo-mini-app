"""Mọi route /api/* và /admin/* phải chặn người chưa đăng nhập, trừ danh sách công khai bên dưới.
Bắt lỗi kiểu @require_admin đặt TRÊN @app.route (Flask đăng ký hàm gốc, không kiểm tra đăng nhập).
Chạy: python test_auth_required.py"""
import os, re, sys, tempfile
sys.stdout.reconfigure(encoding='utf-8')
os.environ.pop('DATABASE_URL', None)
os.environ['AGENT_TOKEN'] = 'test-token-khong-dung-that'
tmp = tempfile.mkdtemp()
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import app as zapp

# Công khai có chủ đích: (method, rule)
PUBLIC = {
    ('GET', '/api/posts'), ('GET', '/api/posts/<int:post_id>'), ('GET', '/api/posts/slug/<slug>'),
    ('POST', '/api/leads'), ('POST', '/api/audit/submit'), ('GET', '/api/audit/report/<token>'),
    ('POST', '/api/pay/create'), ('GET', '/api/pay/status/<token>'), ('POST', '/api/pay/claim/<token>'),
    ('POST', '/api/pay/sepay'),            # tự kiểm tra API key của SePay
    ('POST', '/api/telegram/webhook'),     # tự kiểm tra secret header của Telegram
    ('GET', '/api/agent/public'), ('POST', '/api/agent/suggestions'),
    ('GET', '/api/me'),
    ('GET', '/admin/login'), ('POST', '/admin/login'), ('GET', '/admin/logout'),
    ('GET', '/admin/gsc/callback'), ('GET', '/admin/ga4/callback'),  # OAuth redirect, tự kiểm tra state/code
}

c = zapp.app.test_client()
open_routes = []
checked = 0
for rule in zapp.app.url_map.iter_rules():
    path = rule.rule
    if not path.startswith(('/api/', '/admin')):
        continue
    for method in sorted(rule.methods - {'HEAD', 'OPTIONS'}):
        if (method, path) in PUBLIC:
            continue
        url = re.sub(r'<(?:int:)?[^>]+>', lambda m: '1' if 'int:' in m.group(0) else 'x', path)
        r = c.open(url, method=method, json={} if method in ('POST', 'PUT', 'PATCH') else None)
        checked += 1
        if r.status_code not in (301, 302, 401, 403):
            open_routes.append(f'{method} {path} -> {r.status_code}')

print(f'Đã kiểm {checked} route cần đăng nhập')
for x in open_routes:
    print('  MỞ CÔNG KHAI:', x)
print('OK' if not open_routes else f'LỖI: {len(open_routes)} route không chặn người lạ')
sys.exit(1 if open_routes else 0)
