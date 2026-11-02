"""Kiểm tra nhanh toàn site trước khi đẩy lên (vai QA trong agent/QUY-TRINH-SAN-PHAM.md).

    python check_site.py

Kiểm: trang trả 200, cú pháp JS inline, cụm từ cấm, số ngành ở form audit khớp báo cáo.
Thoát mã 1 nếu có lỗi. Chỉ đọc, không ghi DB.
"""
import os, re, subprocess, sys, tempfile

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')

PAGES = {
    '/': 'index.html', '/blog': 'blog.html', '/audit': 'audit.html', '/audit-report': 'audit-report.html',
    '/admin': 'admin.html', '/admin/office': 'office.html', '/ai-nhat-ky': 'ai-nhat-ky.html',
}
# Cụm không được xuất hiện trong trang công khai
BANNED = [
    (r'mời tải Mini App|khách tải app|KH tải app', 'Mini App dùng ngay trên Zalo, không cần tải'),
    (r'tel:0901234567', 'link gọi tới số điện thoại giả'),
]
PUBLIC = [f for p, f in PAGES.items() if not p.startswith('/admin')]

errors, notes = [], []

def read(f):
    return open(f, encoding='utf-8').read()

# 1. Trang trả 200
import app as zapp
client = zapp.app.test_client()
for route in PAGES:
    code = client.get(route).status_code
    if code != (302 if route.startswith('/admin') else 200):  # /admin chuyển sang đăng nhập
        errors.append(f'{route} trả {code}')

# 2. Cú pháp JS inline
for f in PAGES.values():
    js = '\n'.join(re.findall(r'<script>(.*?)</script>', read(f), re.S))
    if not js.strip():
        continue
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as t:
        t.write(js)
    r = subprocess.run(['node', '--check', t.name], capture_output=True, text=True)
    os.unlink(t.name)
    if r.returncode:
        errors.append(f'{f}: lỗi cú pháp JS: {r.stderr.strip().splitlines()[0] if r.stderr else "?"}')

# 3. Cụm cấm
for f in PUBLIC:
    text = read(f)
    for pat, why in BANNED:
        for m in re.finditer(pat, text):
            line = text.count('\n', 0, m.start()) + 1
            errors.append(f'{f}:{line} "{m.group(0)}" ({why})')

# 4. Ngành ở form audit phải có đủ trong báo cáo
def keys(text, var):
    m = re.search(r'const %s = \{\n(.*?)\n\};' % var, text, re.S)
    return set(re.findall(r'^  (\w+):', m.group(1), re.M)) if m else set()

audit, report, admin = read('audit.html'), read('audit-report.html'), read('admin.html')
options = set(re.findall(r'<option value="(\w+)"', audit.split('id="f-industry"')[1].split('</select>')[0]))
for var in ('IND_LABELS', 'ROADMAPS', 'PACKAGES'):
    miss = options - keys(report, var)
    if miss:
        errors.append(f'audit-report.html {var} thiếu ngành: {", ".join(sorted(miss))}')
miss = options - keys(audit, 'IND_LABELS')
if miss:
    errors.append(f'audit.html IND_LABELS thiếu ngành: {", ".join(sorted(miss))}')
admin_keys = set(re.findall(r'^  (\w+):\{\n    label:', admin, re.M))
miss = options - admin_keys
if miss:
    notes.append(f'admin.html AUDIT_IND thiếu ngành (rơi về F&B): {", ".join(sorted(miss))}')

for n in notes:
    print('LƯU Ý:', n)
for e in errors:
    print('LỖI:', e)
print(f'{len(errors)} lỗi, {len(notes)} lưu ý')
sys.exit(1 if errors else 0)
