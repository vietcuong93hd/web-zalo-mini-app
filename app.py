"""
ZaloMiniApp.vn — Backend (Flask)
Quản lý: bài viết, leads, SEO keywords, AI phân tích nội dung
"""

from flask import Flask, request, jsonify, send_from_directory, render_template_string, session, redirect
import json, os, re, functools
from datetime import datetime, timedelta
import random  # dùng cho mock data SEO (trước khi tích hợp GSC thật)
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='.')
app.secret_key = os.environ.get('SECRET_KEY', 'zma-dev-key-change-in-prod-2025')

ADMIN_USER = os.environ.get('ADMIN_USERNAME', 'admin')
ADMIN_PASS = os.environ.get('ADMIN_PASSWORD', 'cnv@2025')


# ──────────────────────────────────────────
# AUTH HELPERS
# ──────────────────────────────────────────

def require_admin(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect('/admin/login')
        return f(*args, **kwargs)
    return decorated

_LOGIN_HTML = """<!DOCTYPE html>
<html lang="vi">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Login — ZaloMiniApp</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  background:#0d1b3e;min-height:100vh;display:flex;align-items:center;justify-content:center}
.card{background:#fff;border-radius:16px;padding:40px 36px;width:100%;max-width:380px;box-shadow:0 20px 60px rgba(0,0,0,.4)}
.logo{text-align:center;margin-bottom:28px}
.logo h1{font-size:20px;color:#0d1b3e;font-weight:800}
.logo p{font-size:13px;color:#64748b;margin-top:4px}
label{display:block;font-size:13px;font-weight:600;color:#374151;margin-bottom:6px}
input{width:100%;padding:10px 14px;border:1.5px solid #e5e7eb;border-radius:8px;
  font-size:14px;outline:none;transition:border-color .2s}
input:focus{border-color:#0d1b3e}
.field{margin-bottom:18px}
.btn{width:100%;padding:12px;background:#0d1b3e;color:#fff;border:none;border-radius:8px;
  font-size:15px;font-weight:700;cursor:pointer;margin-top:8px;transition:background .2s}
.btn:hover{background:#1a2f5e}
.error{background:#fef2f2;color:#dc2626;border:1px solid #fecaca;border-radius:8px;
  padding:10px 14px;font-size:13px;margin-bottom:16px}
.robot{text-align:center;font-size:32px;margin-bottom:12px}
</style></head>
<body>
<div class="card">
  <div class="logo">
    <div class="robot">🔐</div>
    <h1>ZaloMiniApp Admin</h1>
    <p>Khu vực quản trị — chỉ dành cho quản trị viên</p>
  </div>
  {% if error %}<div class="error">⚠️ {{ error }}</div>{% endif %}
  <form method="POST">
    <div class="field">
      <label>Tên đăng nhập</label>
      <input type="text" name="username" placeholder="admin" autofocus required>
    </div>
    <div class="field">
      <label>Mật khẩu</label>
      <input type="password" name="password" placeholder="••••••••" required>
    </div>
    <button type="submit" class="btn">Đăng nhập →</button>
  </form>
</div>
</body></html>"""
_DATA_DIR = '/data' if os.path.isdir('/data') else '.'
UPLOAD_FOLDER = os.path.join(_DATA_DIR, 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ──────────────────────────────────────────
# DATABASE ABSTRACTION — SQLite (local) + PostgreSQL (Railway)
# ──────────────────────────────────────────

DATABASE_URL = os.environ.get('DATABASE_URL')
PG_MODE = bool(DATABASE_URL)

if PG_MODE:
    import psycopg2, psycopg2.extras
else:
    import sqlite3
    _DB_PATH = os.path.join(_DATA_DIR, 'zalominiapp.db')


class _Cur:
    """Cursor wrapper — unified interface for SQLite + PostgreSQL"""
    def __init__(self, raw, pg):
        self._raw = raw
        self._pg = pg
        self.lastrowid = None

    def execute(self, sql, params=None):
        if self._pg:
            sql = sql.replace('?', '%s')
            is_insert = sql.strip().upper().startswith('INSERT')
            if is_insert and 'RETURNING' not in sql.upper():
                sql = sql.rstrip('; \n') + ' RETURNING id'
            self._raw.execute(sql, params or ())
            if is_insert:
                row = self._raw.fetchone()
                self.lastrowid = row[0] if row else None
        else:
            self._raw.execute(sql, params or ())
            self.lastrowid = self._raw.lastrowid
        return self

    def fetchone(self):
        return self._raw.fetchone()

    def fetchall(self):
        return self._raw.fetchall()

    def __iter__(self):
        return iter(self._raw.fetchall())


class _Conn:
    """Connection wrapper — unified interface for SQLite + PostgreSQL"""
    def __init__(self):
        if PG_MODE:
            self._conn = psycopg2.connect(DATABASE_URL)
        else:
            self._conn = sqlite3.connect(_DB_PATH)
            self._conn.row_factory = sqlite3.Row

    def cursor(self):
        if PG_MODE:
            return _Cur(self._conn.cursor(cursor_factory=psycopg2.extras.DictCursor), True)
        return _Cur(self._conn.cursor(), False)

    def execute(self, sql, params=None):
        return self.cursor().execute(sql, params)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def get_db():
    return _Conn()

def init_db():
    conn = get_db()
    c = conn.cursor()

    if PG_MODE:
        # PostgreSQL DDL
        tables = [
            """CREATE TABLE IF NOT EXISTS posts (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                content TEXT,
                excerpt TEXT,
                industry TEXT,
                tags TEXT,
                status TEXT DEFAULT 'draft',
                post_type TEXT DEFAULT 'blog',
                kpi_data TEXT,
                focus_keyword TEXT,
                seo_title TEXT,
                seo_description TEXT,
                seo_score INTEGER DEFAULT 0,
                word_count INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                image_url TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW(),
                published_at TIMESTAMPTZ
            )""",
            """CREATE TABLE IF NOT EXISTS leads (
                id SERIAL PRIMARY KEY,
                phone TEXT,
                name TEXT,
                email TEXT,
                industry TEXT,
                source TEXT,
                status TEXT DEFAULT 'new',
                notes TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )""",
            """CREATE TABLE IF NOT EXISTS keywords (
                id SERIAL PRIMARY KEY,
                keyword TEXT NOT NULL,
                position INTEGER,
                prev_position INTEGER,
                search_volume INTEGER DEFAULT 0,
                difficulty TEXT DEFAULT 'medium',
                post_id INTEGER REFERENCES posts(id),
                last_checked TIMESTAMPTZ DEFAULT NOW()
            )""",
            """CREATE TABLE IF NOT EXISTS traffic_daily (
                id SERIAL PRIMARY KEY,
                date TEXT NOT NULL,
                sessions INTEGER DEFAULT 0,
                pageviews INTEGER DEFAULT 0,
                new_users INTEGER DEFAULT 0,
                bounce_rate REAL DEFAULT 0,
                avg_duration INTEGER DEFAULT 0
            )""",
            """CREATE TABLE IF NOT EXISTS ai_analyses (
                id SERIAL PRIMARY KEY,
                post_id INTEGER REFERENCES posts(id),
                analysis TEXT,
                suggestions TEXT,
                score INTEGER,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )""",
        ]
        for sql in tables:
            c._raw.execute(sql)
    else:
        # SQLite DDL
        c._raw.executescript("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            content TEXT, excerpt TEXT, industry TEXT, tags TEXT,
            status TEXT DEFAULT 'draft', post_type TEXT DEFAULT 'blog',
            kpi_data TEXT, focus_keyword TEXT, seo_title TEXT, seo_description TEXT,
            seo_score INTEGER DEFAULT 0, word_count INTEGER DEFAULT 0,
            views INTEGER DEFAULT 0, image_url TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            updated_at TEXT DEFAULT (datetime('now','localtime')), published_at TEXT
        );
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT, name TEXT, email TEXT, industry TEXT, source TEXT,
            status TEXT DEFAULT 'new', notes TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );
        CREATE TABLE IF NOT EXISTS keywords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT NOT NULL, position INTEGER, prev_position INTEGER,
            search_volume INTEGER DEFAULT 0, difficulty TEXT DEFAULT 'medium',
            post_id INTEGER, last_checked TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (post_id) REFERENCES posts(id)
        );
        CREATE TABLE IF NOT EXISTS traffic_daily (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL, sessions INTEGER DEFAULT 0, pageviews INTEGER DEFAULT 0,
            new_users INTEGER DEFAULT 0, bounce_rate REAL DEFAULT 0, avg_duration INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS ai_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER, analysis TEXT, suggestions TEXT, score INTEGER,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (post_id) REFERENCES posts(id)
        );
        """)

    # Seed dữ liệu mẫu nếu chưa có
    existing = c.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    if existing == 0:
        _seed_data(c)

    # Migrate: thêm cột mới nếu chưa có (SQLite only)
    if not PG_MODE:
        for migration in [
            "ALTER TABLE posts ADD COLUMN post_type TEXT DEFAULT 'blog'",
            "ALTER TABLE posts ADD COLUMN kpi_data TEXT",
        ]:
            try:
                c._raw.execute(migration)
            except Exception:
                pass

    conn.commit()
    conn.close()

def _seed_data(c):
    # Bài viết mẫu
    posts = [
        ("Zalo Mini App Cho Ngành F&B: Hướng Dẫn Toàn Diện 2025",
         "zalo-mini-app-fnb",
         """Bài viết đầy đủ về Zalo Mini App ngành F&B — kèm 7 case study thực tế từ Savouré, MaruGame Udon, Chewy Chewy...""",
         "Hướng dẫn toàn diện Zalo Mini App cho nhà hàng, quán café, chuỗi F&B — case study, flow, tips thực chiến.",
         "F&B", "zalo mini app,fnb,nhà hàng,loyalty", "published",
         "zalo mini app fnb", "Zalo Mini App Cho Ngành F&B — Hướng Dẫn 2025",
         "Hướng dẫn toàn diện Zalo Mini App cho F&B: case study Savouré, MaruGame Udon, flow loyalty, tips thực chiến.",
         82, 2500, 0),
        ("5 Cách Thu Data Khách Hàng Trên Zalo Hiệu Quả Nhất",
         "cach-thu-data-zalo",
         "Nội dung đang soạn thảo...",
         "QR code, landing page, minigame — cách nào hiệu quả nhất? Phân tích với số liệu thực tế.",
         "Data & CRM", "data,crm,zalo,qr code", "draft",
         "thu data zalo", "", "", 0, 0, 0),
        ("ZNS Là Gì? Khai Thác ZNS Theo Hành Trình Khách Hàng",
         "khai-thac-zns",
         "Nội dung đang soạn thảo...",
         "ZNS có tỉ lệ mở 85%+. Đây là cách dùng đúng theo hành trình khách hàng để tăng doanh thu.",
         "ZNS", "zns,zalo notification,automation", "draft",
         "khai thác zns", "", "", 0, 0, 0),
    ]
    for p in posts:
        c.execute("""INSERT INTO posts
            (title,slug,content,excerpt,industry,tags,status,focus_keyword,seo_title,seo_description,seo_score,word_count,views)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", p)

    # Keywords mẫu
    keywords = [
        ("zalo mini app fnb", 4, 8, 2400, "medium", 1),
        ("zalo mini app nhà hàng", 7, 12, 1600, "medium", 1),
        ("zalo mini app là gì", 11, 15, 8900, "high", None),
        ("thu data khách hàng zalo", 6, 9, 880, "low", 2),
        ("zns zalo là gì", 9, 14, 3200, "medium", 3),
        ("loyalty app zalo", 5, 7, 1200, "low", 1),
        ("zalo mini app tích điểm", 3, 6, 1800, "medium", 1),
        ("triển khai zalo mini app", 8, 10, 950, "medium", None),
    ]
    for k in keywords:
        c.execute("""INSERT INTO keywords (keyword,position,prev_position,search_volume,difficulty,post_id)
            VALUES (?,?,?,?,?,?)""", k)

    # Leads mẫu
    leads = [
        ("0901234567", "Nguyễn Văn A", "a@company.vn", "F&B", "zalominiapp.vn", "contacted"),
        ("0912345678", "Trần Thị B", "b@spa.com", "Beauty & Spa", "zalominiapp.vn", "new"),
        ("0923456789", "Lê Văn C", "", "Retail", "zalominiapp.vn", "new"),
        ("0934567890", "Phạm Thị D", "d@edu.vn", "Giáo dục", "zalominiapp.vn", "converted"),
    ]
    for l in leads:
        c.execute("INSERT INTO leads (phone,name,email,industry,source,status) VALUES (?,?,?,?,?,?)", l)

    # Traffic 30 ngày gần nhất (mock)
    base_date = datetime.now() - timedelta(days=30)
    for i in range(30):
        date = (base_date + timedelta(days=i)).strftime('%Y-%m-%d')
        sessions = random.randint(40, 280) + (i * 3)
        c.execute("""INSERT INTO traffic_daily (date,sessions,pageviews,new_users,bounce_rate,avg_duration)
            VALUES (?,?,?,?,?,?)""",
            (date, sessions, int(sessions*1.8), int(sessions*0.65),
             round(random.uniform(42,68), 1), random.randint(90, 240)))


# ──────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────

def slugify(text):
    text = text.lower()
    text = re.sub(r'[àáạảãâầấậẩẫăằắặẳẵ]', 'a', text)
    text = re.sub(r'[èéẹẻẽêềếệểễ]', 'e', text)
    text = re.sub(r'[ìíịỉĩ]', 'i', text)
    text = re.sub(r'[òóọỏõôồốộổỗơờớợởỡ]', 'o', text)
    text = re.sub(r'[ùúụủũưừứựửữ]', 'u', text)
    text = re.sub(r'[ỳýỵỷỹ]', 'y', text)
    text = re.sub(r'[đ]', 'd', text)
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'\s+', '-', text.strip())
    return text

def calc_seo_score(title, content, focus_kw, seo_desc, word_count):
    score = 0
    if focus_kw:
        kw = focus_kw.lower()
        if title and kw in title.lower(): score += 20
        if content and kw in content.lower()[:300]: score += 15
        if content:
            density = content.lower().count(kw) / max(word_count, 1) * 100
            if 0.5 <= density <= 2.5: score += 15
    if word_count >= 1500: score += 20
    elif word_count >= 800: score += 10
    if seo_desc and 120 <= len(seo_desc) <= 160: score += 15
    if title and 40 <= len(title) <= 65: score += 15
    return min(score, 100)

def analyze_content_ai(title, content, focus_kw, word_count):
    """Phân tích nội dung theo quy tắc (không cần API bên ngoài)"""
    suggestions = []
    score = 0

    if word_count < 800:
        suggestions.append("⚠️ Bài viết quá ngắn (" + str(word_count) + " từ). Cần ít nhất 1.500 từ để rank tốt.")
    elif word_count >= 1500:
        suggestions.append("✅ Độ dài tốt (" + str(word_count) + " từ) — phù hợp SEO.")
        score += 20

    if focus_kw and content:
        kw_count = content.lower().count(focus_kw.lower())
        density = kw_count / max(word_count, 1) * 100
        if density < 0.5:
            suggestions.append(f"⚠️ Từ khóa '{focus_kw}' xuất hiện quá ít ({kw_count} lần). Thêm vào nội dung tự nhiên hơn.")
        elif density > 3:
            suggestions.append(f"⚠️ Keyword stuffing: '{focus_kw}' xuất hiện {kw_count} lần ({density:.1f}%). Giảm xuống.")
        else:
            suggestions.append(f"✅ Mật độ từ khóa tốt: {density:.1f}% ({kw_count} lần).")
            score += 20

    if title:
        if len(title) < 40: suggestions.append("⚠️ Tiêu đề quá ngắn. Nên từ 40–65 ký tự.")
        elif len(title) > 65: suggestions.append("⚠️ Tiêu đề quá dài. Google cắt ở ~65 ký tự.")
        else:
            suggestions.append(f"✅ Độ dài tiêu đề tốt ({len(title)} ký tự).")
            score += 20

    if content:
        has_h2 = '## ' in content or '<h2' in content
        has_list = '- ' in content or '* ' in content or '<ul' in content
        if not has_h2: suggestions.append("⚠️ Thiếu heading H2. Thêm H2 để cấu trúc bài rõ ràng hơn.")
        else:
            suggestions.append("✅ Có sử dụng heading H2 — tốt cho SEO và đọc hiểu.")
            score += 20
        if not has_list: suggestions.append("💡 Thêm danh sách (bullet/numbered) để tăng readability.")
        else: score += 10

    suggestions.append("💡 Gợi ý thêm internal link đến: bài ZNS, bài thu data, trang ngành hàng liên quan.")
    suggestions.append("💡 Thêm CTA cuối bài dẫn về form tư vấn CNV CDP.")

    return {"score": min(score, 100), "suggestions": suggestions}


# ──────────────────────────────────────────
# ROUTES — STATIC FILES
# ──────────────────────────────────────────

@app.route('/')
def public_site():
    return send_from_directory('.', 'index.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect('/admin')
    error = ''
    if request.method == 'POST':
        if (request.form.get('username') == ADMIN_USER and
                request.form.get('password') == ADMIN_PASS):
            session['admin_logged_in'] = True
            return redirect('/admin')
        error = 'Sai tên đăng nhập hoặc mật khẩu'
    return render_template_string(_LOGIN_HTML, error=error)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect('/admin/login')

@app.route('/admin')
@app.route('/admin/')
@require_admin
def admin_dashboard():
    return send_from_directory('.', 'admin.html')

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/case-study/<slug>')
def case_study_page(slug):
    return send_from_directory('.', 'casestudy.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)


# ──────────────────────────────────────────
# API — IMAGE UPLOAD
# ──────────────────────────────────────────

@require_admin
@app.route('/api/upload', methods=['POST'])
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': 'Không tìm thấy file'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Chưa chọn file'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Định dạng không hỗ trợ. Chỉ chấp nhận: PNG, JPG, GIF, WEBP'}), 400

    # Kiểm tra kích thước
    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    if size > MAX_FILE_SIZE:
        return jsonify({'error': 'File quá lớn. Tối đa 5MB.'}), 400

    # Tạo tên file an toàn + unique bằng timestamp
    ext = file.filename.rsplit('.', 1)[1].lower()
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_name = f"{ts}_{secure_filename(file.filename)}"
    filepath = os.path.join(UPLOAD_FOLDER, safe_name)
    file.save(filepath)

    url = f'/uploads/{safe_name}'
    return jsonify({'ok': True, 'url': url, 'filename': safe_name}), 201


@require_admin
@app.route('/api/images', methods=['GET'])
def list_images():
    """Trả về danh sách toàn bộ ảnh đã upload"""
    files = []
    if os.path.isdir(UPLOAD_FOLDER):
        for fname in sorted(os.listdir(UPLOAD_FOLDER), reverse=True):
            if '.' in fname and fname.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS:
                fpath = os.path.join(UPLOAD_FOLDER, fname)
                stat = os.stat(fpath)
                files.append({
                    'filename': fname,
                    'url': f'/uploads/{fname}',
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_mtime).strftime('%d/%m/%Y %H:%M'),
                })
    return jsonify(files)


@require_admin
@app.route('/api/images/<path:filename>', methods=['DELETE'])
def delete_image(filename):
    """Xóa ảnh khỏi thư mục uploads"""
    safe = secure_filename(filename)
    fpath = os.path.join(UPLOAD_FOLDER, safe)
    if not os.path.isfile(fpath):
        return jsonify({'error': 'Không tìm thấy file'}), 404
    os.remove(fpath)
    return jsonify({'ok': True})


@app.route('/api/posts/<int:post_id>/image', methods=['PUT'])
def update_post_image(post_id):
    """Gán image_url cho bài viết sau khi upload"""
    d = request.json or {}
    image_url = d.get('image_url', '')
    conn = get_db()
    conn.execute("UPDATE posts SET image_url=?, updated_at=datetime('now','localtime') WHERE id=?",
                 (image_url, post_id))
    conn.commit()
    conn.close()
    return jsonify({'ok': True, 'image_url': image_url})


# ──────────────────────────────────────────
# API — POSTS
# ──────────────────────────────────────────

@app.route('/api/posts/slug/<slug>', methods=['GET'])
def get_post_by_slug(slug):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE slug=?", (slug,)).fetchone()
    conn.close()
    if not post: return jsonify({'error': 'Not found'}), 404
    p = dict(post)
    # Tăng view count
    conn2 = get_db()
    conn2.execute("UPDATE posts SET views=views+1 WHERE slug=?", (slug,))
    conn2.commit()
    conn2.close()
    return jsonify(p)

@app.route('/api/posts', methods=['GET'])
def get_posts():
    status = request.args.get('status', '')
    industry = request.args.get('industry', '')
    post_type = request.args.get('post_type', '')
    q = request.args.get('q', '')
    conn = get_db()
    query = "SELECT id,title,slug,excerpt,industry,tags,status,post_type,seo_score,word_count,views,image_url,created_at,published_at,focus_keyword FROM posts WHERE 1=1"
    params = []
    if status: query += " AND status=?"; params.append(status)
    if industry: query += " AND industry=?"; params.append(industry)
    if post_type: query += " AND post_type=?"; params.append(post_type)
    if q: query += " AND (title LIKE ? OR tags LIKE ?)"; params += [f'%{q}%', f'%{q}%']
    query += " ORDER BY updated_at DESC"
    posts = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()
    return jsonify(posts)

@app.route('/api/posts/<int:post_id>', methods=['GET'])
def get_post(post_id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    conn.close()
    if not post: return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(post))

@require_admin
@app.route('/api/posts', methods=['POST'])
def create_post():
    d = request.json
    title = d.get('title', '').strip()
    if not title: return jsonify({'error': 'Title required'}), 400
    slug = d.get('slug') or slugify(title)
    content = d.get('content', '')
    word_count = len(content.split()) if content else 0
    seo_score = calc_seo_score(title, content, d.get('focus_keyword',''), d.get('seo_description',''), word_count)
    published_at = datetime.now().isoformat() if d.get('status') == 'published' else None
    conn = get_db()
    try:
        c = conn.execute("""INSERT INTO posts
            (title,slug,content,excerpt,industry,tags,status,post_type,kpi_data,focus_keyword,seo_title,seo_description,seo_score,word_count,published_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (title, slug, content, d.get('excerpt',''), d.get('industry',''),
             d.get('tags',''), d.get('status','draft'),
             d.get('post_type','blog'), d.get('kpi_data',''),
             d.get('focus_keyword',''),
             d.get('seo_title',''), d.get('seo_description',''), seo_score, word_count, published_at))
        conn.commit()
        post_id = c.lastrowid
    except Exception as e:
        if 'unique' in str(e).lower() or 'duplicate' in str(e).lower():
            return jsonify({'error': 'Slug đã tồn tại'}), 409
        raise
    finally:
        conn.close()
    return jsonify({'id': post_id, 'slug': slug, 'seo_score': seo_score}), 201

@require_admin
@app.route('/api/posts/<int:post_id>', methods=['PUT'])
def update_post(post_id):
    d = request.json
    content = d.get('content', '')
    word_count = len(content.split()) if content else 0
    seo_score = calc_seo_score(d.get('title',''), content, d.get('focus_keyword',''), d.get('seo_description',''), word_count)
    published_at = None
    if d.get('status') == 'published':
        conn = get_db()
        existing = conn.execute("SELECT published_at FROM posts WHERE id=?", (post_id,)).fetchone()
        conn.close()
        published_at = existing['published_at'] if existing and existing['published_at'] else datetime.now().isoformat()
    conn = get_db()
    conn.execute("""UPDATE posts SET
        title=?, content=?, excerpt=?, industry=?, tags=?, status=?,
        post_type=?, kpi_data=?,
        focus_keyword=?, seo_title=?, seo_description=?,
        seo_score=?, word_count=?, published_at=?,
        image_url=COALESCE(?, image_url),
        updated_at=datetime('now','localtime')
        WHERE id=?""",
        (d.get('title'), content, d.get('excerpt'), d.get('industry'),
         d.get('tags'), d.get('status'),
         d.get('post_type','blog'), d.get('kpi_data',''),
         d.get('focus_keyword'),
         d.get('seo_title'), d.get('seo_description'),
         seo_score, word_count, published_at,
         d.get('image_url'), post_id))
    conn.commit()
    conn.close()
    return jsonify({'ok': True, 'seo_score': seo_score})

@require_admin
@app.route('/api/posts/<int:post_id>', methods=['DELETE'])
def delete_post(post_id):
    conn = get_db()
    conn.execute("DELETE FROM posts WHERE id=?", (post_id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ──────────────────────────────────────────
# API — AI ANALYSIS
# ──────────────────────────────────────────

@require_admin
@app.route('/api/posts/<int:post_id>/analyze', methods=['POST'])
def analyze_post(post_id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if not post:
        conn.close()
        return jsonify({'error': 'Not found'}), 404
    post = dict(post)
    result = analyze_content_ai(post['title'], post['content'] or '', post['focus_keyword'] or '', post['word_count'])
    conn.execute("""INSERT INTO ai_analyses (post_id, analysis, suggestions, score)
        VALUES (?,?,?,?)""",
        (post_id, json.dumps(result['suggestions']), json.dumps(result['suggestions']), result['score']))
    conn.execute("UPDATE posts SET seo_score=? WHERE id=?", (result['score'], post_id))
    conn.commit()
    conn.close()
    return jsonify(result)


# ──────────────────────────────────────────
# API — LEADS
# ──────────────────────────────────────────

@require_admin
@app.route('/api/leads', methods=['GET'])
def get_leads():
    status = request.args.get('status', '')
    conn = get_db()
    q = "SELECT * FROM leads"
    params = []
    if status: q += " WHERE status=?"; params.append(status)
    q += " ORDER BY created_at DESC"
    leads = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return jsonify(leads)

@require_admin
@app.route('/api/leads', methods=['POST'])
def create_lead():
    d = request.json
    conn = get_db()
    c = conn.execute("INSERT INTO leads (phone,name,email,industry,source,notes) VALUES (?,?,?,?,?,?)",
        (d.get('phone'), d.get('name'), d.get('email'), d.get('industry'), d.get('source','website'), d.get('notes','')))
    conn.commit()
    lead_id = c.lastrowid
    conn.close()
    return jsonify({'id': lead_id}), 201

@require_admin
@app.route('/api/leads/<int:lead_id>', methods=['PUT'])
def update_lead(lead_id):
    d = request.json
    conn = get_db()
    conn.execute("UPDATE leads SET status=?, notes=? WHERE id=?",
        (d.get('status'), d.get('notes'), lead_id))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ──────────────────────────────────────────
# API — KEYWORDS / SEO
# ──────────────────────────────────────────

@require_admin
@app.route('/api/keywords', methods=['GET'])
def get_keywords():
    conn = get_db()
    kws = conn.execute("""
        SELECT k.*, p.title as post_title FROM keywords k
        LEFT JOIN posts p ON k.post_id = p.id
        ORDER BY k.position ASC
    """).fetchall()
    conn.close()
    return jsonify([dict(k) for k in kws])

@app.route('/api/keywords', methods=['POST'])
def add_keyword():
    d = request.json
    conn = get_db()
    c = conn.execute("INSERT INTO keywords (keyword,position,search_volume,difficulty,post_id) VALUES (?,?,?,?,?)",
        (d['keyword'], d.get('position'), d.get('search_volume',0), d.get('difficulty','medium'), d.get('post_id')))
    conn.commit()
    conn.close()
    return jsonify({'id': c.lastrowid}), 201

@require_admin
@app.route('/api/keywords/<int:kw_id>', methods=['DELETE'])
def delete_keyword(kw_id):
    conn = get_db()
    conn.execute("DELETE FROM keywords WHERE id=?", (kw_id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# ──────────────────────────────────────────
# API — TRAFFIC & DASHBOARD
# ──────────────────────────────────────────

@require_admin
@app.route('/api/traffic', methods=['GET'])
def get_traffic():
    days = int(request.args.get('days', 30))
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM traffic_daily ORDER BY date DESC LIMIT ?
    """, (days,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in reversed(rows)])

@require_admin
@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    conn = get_db()
    total_posts = conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    published_posts = conn.execute("SELECT COUNT(*) FROM posts WHERE status='published'").fetchone()[0]
    total_leads = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    new_leads = conn.execute("SELECT COUNT(*) FROM leads WHERE status=?", ('new',)).fetchone()[0]
    converted_leads = conn.execute("SELECT COUNT(*) FROM leads WHERE status=?", ('converted',)).fetchone()[0]
    avg_seo = conn.execute("SELECT AVG(seo_score) FROM posts WHERE status=?", ('published',)).fetchone()[0] or 0
    top_kws = conn.execute("SELECT COUNT(*) FROM keywords WHERE position <= 10").fetchone()[0]
    from datetime import date, timedelta
    today = date.today()
    d7  = (today - timedelta(days=7)).isoformat()
    d14 = (today - timedelta(days=14)).isoformat()
    traffic_7d   = conn.execute("SELECT COALESCE(SUM(sessions),0) FROM traffic_daily WHERE date >= ?", (d7,)).fetchone()[0] or 0
    traffic_prev = conn.execute("SELECT COALESCE(SUM(sessions),0) FROM traffic_daily WHERE date >= ? AND date < ?", (d14, d7)).fetchone()[0] or 0
    traffic_growth = round((traffic_7d - traffic_prev) / max(traffic_prev, 1) * 100, 1)
    conn.close()
    return jsonify({
        'total_posts': total_posts,
        'published_posts': published_posts,
        'draft_posts': total_posts - published_posts,
        'total_leads': total_leads,
        'new_leads': new_leads,
        'converted_leads': converted_leads,
        'avg_seo_score': round(avg_seo),
        'top10_keywords': top_kws,
        'traffic_7d': traffic_7d,
        'traffic_growth': traffic_growth,
    })


@app.route('/sitemap.xml')
def sitemap():
    from flask import Response
    conn = get_db()
    posts = conn.execute("SELECT slug, updated_at FROM posts WHERE status=?", ('published',)).fetchall()
    conn.close()
    urls = ['<url><loc>https://www.zalominiapp.com/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>']
    for p in posts:
        urls.append('<url><loc>https://www.zalominiapp.com/blog/' + p['slug'] + '</loc><changefreq>monthly</changefreq><priority>0.8</priority></url>')
    xml = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(urls) + '</urlset>'
    return Response(xml, mimetype='application/xml')


@app.route('/robots.txt')
def robots():
    from flask import Response
    txt = "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\n\nSitemap: https://www.zalominiapp.com/sitemap.xml\n"
    return Response(txt, mimetype='text/plain')


# Khoi tao DB khi module load (cho gunicorn/Railway)
init_db()

if __name__ == '__main__':
    print("Public site: http://localhost:5000")
    print("Admin:       http://localhost:5000/admin")
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=port)
