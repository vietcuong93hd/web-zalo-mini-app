"""Chặn lộ file nội bộ qua route tĩnh. Chạy: python test_static_exposure.py"""
import subprocess, sys, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
import app as zapp

c = zapp.app.test_client()
errors = []
def check(name, cond):
    print(('OK  ' if cond else 'LỖI'), name)
    if not cond:
        errors.append(name)

# Mọi file đang được git theo dõi (trừ các file công khai hợp lệ) đều không được tải về qua web.
tracked = subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-files'], capture_output=True, text=True, encoding='utf-8').stdout.splitlines()
check('đọc được danh sách file git (chạy trong repo)', len(tracked) > 50)
allowed_prefix = ('images/',)
allowed_files = {'pet-room.js', 'pet-room.css'}
leaks = []
for f in tracked:
    if f in allowed_files or f.startswith(allowed_prefix):
        continue
    for prefix in ('/', '/./', '/static/'):  # /./ là route tĩnh mặc định của Flask khi static_folder='.'
        r = c.get(prefix + urllib.parse.quote(f))
        if r.status_code == 200:
            leaks.append(prefix + f)
check('không file nào ngoài danh sách cho phép tải về được (%d file đã kiểm)' % len(tracked), not leaks)
for f in leaks[:10]:
    print('   LỘ:', f)

for p in ('/images/img_1.webp', '/pet-room.js', '/pet-room.css'):
    check('vẫn phục vụ ' + p, c.get(p).status_code == 200)
for p in ('/', '/blog', '/audit', '/audit-report', '/ai-nhat-ky', '/robots.txt', '/sitemap.xml', '/thanh-toan'):
    check('trang ' + p + ' hoạt động', c.get(p).status_code == 200)
for p in ('/audit.html', '/ai-nhat-ky.html'):
    check(p + ' chuyển về trang chính', c.get(p).status_code == 301)
for p in ('/admin.html', '/app.py', '/requirements.txt', '/Procfile', '/content/calendar.json', '/../app.py', '/images/../app.py'):
    check('chặn ' + p, c.get(p).status_code in (301, 404, 308) and c.get(p).status_code != 200)

print('\n%d lỗi' % len(errors))
sys.exit(1 if errors else 0)
