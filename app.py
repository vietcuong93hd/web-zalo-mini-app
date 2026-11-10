"""
ZaloMiniApp.vn — Backend (Flask)
Quản lý: bài viết, leads, SEO keywords, AI phân tích nội dung
"""

from flask import Flask, request, jsonify, send_from_directory, render_template, render_template_string, session, redirect
from seo import SITE_URL, page_context, post_context, post_path, iso_date
import json, os, re, functools
from datetime import datetime, timedelta
from pathlib import Path
from unicodedata import normalize
import random  # dùng cho mock data SEO (trước khi tích hợp GSC thật)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

# Google Search Console API
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    import googleapiclient.discovery
    GSC_AVAILABLE = True
except ImportError:
    GSC_AVAILABLE = False

GSC_CLIENT_ID     = os.environ.get('GOOGLE_CLIENT_ID', '')
GSC_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '')
GSC_REFRESH_TOKEN = os.environ.get('GOOGLE_REFRESH_TOKEN', '')
GSC_SITE_URL      = os.environ.get('GSC_SITE_URL', 'sc-domain:zalominiapp.com')
GSC_REDIRECT_URI  = os.environ.get('GSC_REDIRECT_URI', 'https://www.zalominiapp.com/admin/gsc/callback')

GA4_PROPERTY_ID   = os.environ.get('GA4_PROPERTY_ID', '541653663')
GA4_REFRESH_TOKEN = os.environ.get('GA4_REFRESH_TOKEN', '')
GA4_REDIRECT_URI  = os.environ.get('GA4_REDIRECT_URI', 'https://www.zalominiapp.com/admin/ga4/callback')
GA4_SCOPE         = 'https://www.googleapis.com/auth/analytics.readonly'

app = Flask(__name__, static_folder='.', template_folder='.')
app.secret_key = os.environ.get('SECRET_KEY', 'zma-dev-key-change-in-prod-2025')

@app.before_request
def redirect_to_www():
    host = request.host.split(':')[0]
    if host == 'zalominiapp.com':
        url = request.url.replace('://zalominiapp.com', '://www.zalominiapp.com', 1)
        return redirect(url, code=301)

ADMIN_USER = os.environ.get('ADMIN_USERNAME', 'admin')
ADMIN_PASS = os.environ.get('ADMIN_PASSWORD', 'cnv@2025')


# ──────────────────────────────────────────
# AUTH HELPERS
# ──────────────────────────────────────────

def require_admin(f):
    """Chi admin (role=admin) moi vao duoc."""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect('/admin/login')
        if session.get('user_role') not in ('admin', None):  # None = legacy session
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': 'Forbidden — yeu cau quyen Admin'}), 403
            return redirect('/admin/login?error=forbidden')
        return f(*args, **kwargs)
    return decorated

def require_editor(f):
    """Admin hoac Editor deu vao duoc."""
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

    def rollback(self):
        self._conn.rollback()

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
            """CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'editor',
                full_name TEXT,
                active INTEGER DEFAULT 1,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )""",
            """CREATE TABLE IF NOT EXISTS ai_analyses (
                id SERIAL PRIMARY KEY,
                post_id INTEGER REFERENCES posts(id),
                analysis TEXT,
                suggestions TEXT,
                score INTEGER,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )""",
            """CREATE TABLE IF NOT EXISTS audit_leads (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT,
                company TEXT,
                industry TEXT,
                industry_label TEXT,
                branches TEXT,
                score INTEGER,
                answers JSONB,
                note TEXT,
                status TEXT DEFAULT 'new',
                notes TEXT,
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
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'editor',
            full_name TEXT,
            active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );
        CREATE TABLE IF NOT EXISTS ai_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER, analysis TEXT, suggestions TEXT, score INTEGER,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (post_id) REFERENCES posts(id)
        );
        CREATE TABLE IF NOT EXISTS audit_leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            company TEXT,
            industry TEXT,
            industry_label TEXT,
            branches TEXT,
            score INTEGER,
            answers TEXT,
            note TEXT,
            status TEXT DEFAULT 'new',
            notes TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );
        """)

    # Seed dữ liệu mẫu nếu chưa có
    existing = c.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    if existing == 0:
        _seed_data(c)

    # Migrate: thêm cột mới nếu chưa có
    migrations = [
        "ALTER TABLE posts ADD COLUMN post_type TEXT DEFAULT 'blog'",
        "ALTER TABLE posts ADD COLUMN kpi_data TEXT",
        "ALTER TABLE keywords ADD COLUMN clicks INTEGER DEFAULT 0",
        "ALTER TABLE keywords ADD COLUMN impressions INTEGER DEFAULT 0",
        "ALTER TABLE keywords ADD COLUMN ctr REAL DEFAULT 0",
        "ALTER TABLE keywords ADD COLUMN updated_at TEXT",
        "ALTER TABLE posts ADD COLUMN faq_data TEXT",
        "ALTER TABLE posts ADD COLUMN schema_type TEXT DEFAULT 'Article'",
        "ALTER TABLE leads ADD COLUMN landing_page TEXT",
        "ALTER TABLE leads ADD COLUMN utm_source TEXT",
        "ALTER TABLE leads ADD COLUMN utm_medium TEXT",
        "ALTER TABLE leads ADD COLUMN referrer TEXT",
        "ALTER TABLE audit_leads ADD COLUMN note TEXT",
        """CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'editor',
            full_name TEXT,
            active INTEGER DEFAULT 1,
            created_at TIMESTAMPTZ DEFAULT NOW()
        )""",
        """CREATE TABLE IF NOT EXISTS audit_leads (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            company TEXT,
            industry TEXT,
            industry_label TEXT,
            branches TEXT,
            score INTEGER,
            answers JSONB,
            status TEXT DEFAULT 'new',
            notes TEXT,
            created_at TIMESTAMPTZ DEFAULT NOW()
        )""",
    ]
    for migration in migrations:
        try:
            if PG_MODE:
                c.execute(migration)
                conn.commit()  # commit tung buoc
            else:
                c._raw.execute(migration)
        except Exception:
            if PG_MODE:
                conn.rollback()  # reset ABORTED state truoc khi chay tiep
            pass  # Cot da ton tai

    # Seed admin user neu chua co
    try:
        from werkzeug.security import generate_password_hash
        conn2 = get_db()
        existing = conn2.execute("SELECT id FROM users WHERE username=?", (ADMIN_USER,)).fetchone()
        if not existing:
            conn2.execute(
                "INSERT INTO users (username, password_hash, role, full_name) VALUES (?,?,?,?)",
                (ADMIN_USER, generate_password_hash(ADMIN_PASS), 'admin', 'Admin')
            )
            conn2.commit()
        conn2.close()
    except Exception as e:
        pass  # users table chua ton tai o db cu — se duoc tao o lan deploy tiep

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
    text = re.sub(r'-+', '-', text).strip('-')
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
    return render_template('index.html', posts=_public_posts(limit=3), seo=page_context(
        'Tư vấn Zalo Mini App, Zalo OA & Loyalty | Nguyễn Viết Cường',
        'Tư vấn Zalo OA, Zalo Mini App và loyalty cho doanh nghiệp. Kiểm tra hiệu quả hiện tại, xây kế hoạch triển khai và đo lường khách hàng quay lại.', '/'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect('/admin')
    error = ''
    if request.method == 'POST':
        uname = request.form.get('username', '').strip()
        upass = request.form.get('password', '')
        logged_in = False
        role = 'admin'
        full_name = uname
        # Kiem tra DB truoc
        conn = get_db()
        row = conn.execute("SELECT * FROM users WHERE username=? AND active=1", (uname,)).fetchone()
        conn.close()
        if row:
            if check_password_hash(row['password_hash'], upass):
                logged_in = True
                role = row['role']
                full_name = row['full_name'] or uname
        elif uname == ADMIN_USER and upass == ADMIN_PASS:
            # Fallback: env var admin
            logged_in = True
            role = 'admin'
            full_name = 'Admin'
        if logged_in:
            session['admin_logged_in'] = True
            session['user_role'] = role
            session['user_name'] = full_name
            session['user_username'] = uname
            return redirect('/admin')
        error = 'Sai tên đăng nhập hoặc mật khẩu'
    return render_template_string(_LOGIN_HTML, error=error)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect('/admin/login')

@app.route('/api/me', methods=['GET'])
@require_editor
def get_current_user():
    return jsonify({
        'username': session.get('user_username', ADMIN_USER),
        'name': session.get('user_name', 'Admin'),
        'role': session.get('user_role', 'admin'),
    })

@app.route('/admin')
@app.route('/admin/')
@require_editor
def admin_dashboard():
    return send_from_directory('.', 'admin.html')

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/audit')
def audit_page():
    return send_from_directory('.', 'audit.html')

@app.route('/audit.html')
def audit_legacy_url():
    return redirect('/audit' + ('?' + request.query_string.decode('utf-8', errors='replace') if request.query_string else ''), code=301)

@app.route('/audit-report')
def audit_report_page():
    return send_from_directory('.', 'audit-report.html')

@app.route('/blog')
def blog_listing():
    return render_template('blog.html', posts=_public_posts(), seo=page_context(
        'Blog Zalo OA, Mini App & Loyalty | Nguyễn Viết Cường',
        'Hướng dẫn và phân tích về Zalo OA, Zalo Mini App, loyalty và chăm sóc khách hàng tự động cho doanh nghiệp.', '/blog'))


def _public_posts(limit=None):
    conn = get_db()
    try:
        sql = "SELECT * FROM posts WHERE status=? ORDER BY updated_at DESC, id DESC"
        params = ['published']
        if limit is not None:
            sql += ' LIMIT ?'
            params.append(limit)
        return [post_context(row)[0] for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _public_post_page(slug, case_study=False):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM posts WHERE slug=? AND status=?", (slug, 'published')).fetchone()
        if not row:
            return render_template('not-found.html'), 404
        post, seo = post_context(row)
        if (post.get('post_type') == 'case_study') != case_study:
            return redirect(post['public_path'], code=301)
        # Giữ số lượt xem khi chuyển từ tải bằng API sang render máy chủ.
        if request.method == 'GET':
            conn.execute("UPDATE posts SET views=COALESCE(views,0)+1 WHERE id=?", (post['id'],))
            conn.commit()
    finally:
        conn.close()
    related = [item for item in _public_posts(limit=6) if item['id'] != post['id']][:5]
    return render_template('casestudy.html' if case_study else 'blog-post.html', post=post, seo=seo, related=related)

@app.route('/blog/<slug>')
def blog_post(slug):
    return _public_post_page(slug)

@app.route('/case-study/<slug>')
def case_study_page(slug):
    return _public_post_page(slug, case_study=True)

_PRIVATE_EXT = ('.py', '.pyc', '.db', '.sqlite', '.md', '.env', '.log')

@app.route('/<path:filename>')
def static_files(filename):
    # Các template chỉ phục vụ qua route đã render; tránh tạo bản HTML trùng lặp.
    aliases = {'index.html': '/', 'blog.html': '/blog', 'blog-post.html': '/blog', 'casestudy.html': '/blog'}
    if filename in aliases:
        return redirect(aliases[filename], code=301)
    if filename in ('seo-head.html', 'post-cards.html', 'not-found.html'):
        return jsonify({'error': 'Not found'}), 404
    # Không public mã nguồn, database, ghi chú nội bộ của agent
    lower = filename.lower()
    if lower.endswith(_PRIVATE_EXT) or lower.startswith(('agent/', 'zalo-tool/', '.')) or '/.' in lower or lower == 'procfile':
        return jsonify({'error': 'Not found'}), 404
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


@require_admin
@app.route('/api/posts/<int:post_id>/image', methods=['PUT'])
def update_post_image(post_id):
    """Gán image_url cho bài viết sau khi upload"""
    d = request.json or {}
    image_url = d.get('image_url', '')
    conn = get_db()
    conn.execute("UPDATE posts SET image_url=?, updated_at=? WHERE id=?",
                 (image_url, datetime.now().isoformat(), post_id))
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
        faq_raw = d.get('faq_data')
        faq_data = json.dumps(faq_raw, ensure_ascii=False) if isinstance(faq_raw, list) else (faq_raw or '')
        c = conn.execute("""INSERT INTO posts
            (title,slug,content,excerpt,industry,tags,status,post_type,kpi_data,focus_keyword,seo_title,seo_description,seo_score,word_count,published_at,faq_data)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (title, slug, content, d.get('excerpt',''), d.get('industry',''),
             d.get('tags',''), d.get('status','draft'),
             d.get('post_type','blog'), d.get('kpi_data',''),
             d.get('focus_keyword',''),
             d.get('seo_title',''), d.get('seo_description',''), seo_score, word_count, published_at, faq_data))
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
    updated_at = datetime.now().isoformat()
    conn = get_db()
    faq_raw = d.get('faq_data')
    faq_data = json.dumps(faq_raw, ensure_ascii=False) if isinstance(faq_raw, list) else (faq_raw or '')
    conn.execute("""UPDATE posts SET
        title=?, content=?, excerpt=?, industry=?, tags=?, status=?,
        post_type=?, kpi_data=?,
        focus_keyword=?, seo_title=?, seo_description=?,
        seo_score=?, word_count=?, published_at=?,
        image_url=COALESCE(?, image_url),
        faq_data=?,
        updated_at=?
        WHERE id=?""",
        (d.get('title'), content, d.get('excerpt'), d.get('industry'),
         d.get('tags'), d.get('status'),
         d.get('post_type','blog'), d.get('kpi_data',''),
         d.get('focus_keyword'),
         d.get('seo_title'), d.get('seo_description'),
         seo_score, word_count, published_at,
         d.get('image_url'), faq_data, updated_at, post_id))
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

@app.route('/api/leads', methods=['POST'])
def create_lead():
    d = request.json
    conn = get_db()
    # Hỗ trợ cả 'notes' và 'note' (audit tool gửi 'note')
    notes = d.get('notes') or d.get('note', '')
    brand = d.get('brand', '')
    if brand:
        notes = f"[Brand: {brand}] {notes}" if notes else f"[Brand: {brand}]"
    source = d.get('source', 'website')
    # Audit tool tự set source trong note — detect từ notes
    if 'Audit Tool' in notes and source == 'website':
        source = 'audit_tool'
    c = conn.execute("INSERT INTO leads (phone,name,email,industry,source,notes,landing_page,utm_source,utm_medium,referrer) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (d.get('phone'), d.get('name'), d.get('email'), d.get('industry'), source, notes,
         d.get('landing_page',''), d.get('utm_source',''), d.get('utm_medium',''), d.get('referrer','')))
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
# API — AUDIT LEADS (public, no auth)
# ──────────────────────────────────────────

_AUDIT_INDUSTRIES = {'spa', 'fnb', 'retail', 'appliance', 'auto', 'fmcg', 'fitness', 'healthcare', 'manufacturing', 'other'}


@app.route('/api/audit/submit', methods=['POST'])
def audit_submit():
    d = request.json or {}
    name           = (d.get('name') or '').strip()
    phone          = (d.get('phone') or '').strip()
    email          = (d.get('email') or '').strip()
    company        = (d.get('company') or '').strip()
    industry       = (d.get('industry') or '').strip()
    industry_label = (d.get('industry_label') or '').strip()
    branches       = (d.get('branches') or '').strip()
    score          = d.get('score', 0)
    answers        = d.get('answers', {})
    note           = (d.get('note') or '').strip()   # loại lead: audit_pro_3tr, audit_pro_paid_confirm, lead_early, lead_scored

    if not name or not phone:
        return jsonify({'error': 'Thiếu tên hoặc SĐT'}), 400
    if not 9 <= len(re.sub(r'\D', '', phone)) <= 13:
        return jsonify({'error': 'Số điện thoại chưa đúng'}), 400

    # Giới hạn độ dài, chuẩn hoá điểm và ngành (dữ liệu từ trang công khai, không tin client)
    name, company, email = name[:80], company[:120], email[:120]
    phone, branches, industry_label = phone[:20], branches[:20], industry_label[:80]
    if industry not in _AUDIT_INDUSTRIES:
        industry = 'other'
    try:
        score = max(0, min(100, int(float(score))))
    except (TypeError, ValueError):
        score = 0
    answers_str = json.dumps(answers, ensure_ascii=False)
    if len(answers_str) > 20000:
        return jsonify({'error': 'Dữ liệu quá lớn'}), 400

    # Xác định status ban đầu theo note
    init_status = 'pending' if note in ('audit_pro_3tr', 'audit_pro_paid_confirm') else 'new'

    conn = get_db()

    # Upsert: nếu cùng phone đã có lead trong 2 giờ qua → UPDATE thay vì INSERT
    if PG_MODE:
        existing = conn.execute(
            """SELECT id, note, status FROM audit_leads
               WHERE phone=%s AND created_at >= NOW() - INTERVAL '2 hours'
               ORDER BY created_at DESC LIMIT 1""",
            (phone,)
        ).fetchone()
    else:
        existing = conn.execute(
            """SELECT id, note, status FROM audit_leads
               WHERE phone=? AND created_at >= datetime('now', '-2 hours')
               ORDER BY created_at DESC LIMIT 1""",
            (phone,)
        ).fetchone()

    lead_id = None
    try:
        if existing:
            lead_id = existing['id']
            # Chỉ nâng cấp status nếu note mới quan trọng hơn (payment > scored > early)
            weight = {'audit_pro_paid_confirm': 3, 'audit_pro_3tr': 2, 'audit_report_299k': 1.5, 'lead_scored': 1, 'lead_early': 0, '': 0}
            old_note   = existing['note'] or ''
            new_weight = weight.get(note, 0)
            old_weight = weight.get(old_note, 0)
            merged_note   = note if new_weight >= old_weight else old_note
            merged_status = init_status if new_weight >= old_weight else existing['status']

            if PG_MODE:
                conn.execute(
                    """UPDATE audit_leads
                       SET name=%s, email=%s, company=%s, industry=%s, industry_label=%s,
                           branches=%s, score=%s, answers=%s, note=%s, status=%s
                       WHERE id=%s""",
                    (name, email, company, industry, industry_label, branches, score, answers_str,
                     merged_note, merged_status, lead_id)
                )
            else:
                conn.execute(
                    """UPDATE audit_leads
                       SET name=?, email=?, company=?, industry=?, industry_label=?,
                           branches=?, score=?, answers=?, note=?, status=?
                       WHERE id=?""",
                    (name, email, company, industry, industry_label, branches, score, answers_str,
                     merged_note, merged_status, lead_id)
                )
        else:
            # Dùng ? cho cả hai DB — _Cur.execute() tự convert sang %s cho PG
            # và tự fetch RETURNING id, đặt vào c.lastrowid (KHÔNG gọi c.fetchone() thêm)
            c = conn.execute(
                """INSERT INTO audit_leads (name,phone,email,company,industry,industry_label,branches,score,answers,note,status)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (name, phone, email, company, industry, industry_label, branches, score, answers_str, note, init_status)
            )
            lead_id = c.lastrowid

        # Cross-save vào bảng leads chính — chạy cả khi INSERT lẫn UPDATE audit_leads
        try:
            notes_str = f'[Audit Tool] Ngành: {industry_label or industry}'
            if branches and branches not in ('1', ''):
                notes_str += f' | Chi nhánh: {branches}'
            if score:
                notes_str += f' | Score: {score}/100'
            existing_lead = conn.execute(
                "SELECT id FROM leads WHERE phone=?" if not PG_MODE else "SELECT id FROM leads WHERE phone=%s",
                (phone,)
            ).fetchone()
            if existing_lead:
                conn.execute(
                    "UPDATE leads SET name=?, industry=?, source=?, notes=? WHERE phone=?" if not PG_MODE
                    else "UPDATE leads SET name=%s, industry=%s, source=%s, notes=%s WHERE phone=%s",
                    (name, industry, 'audit_tool', notes_str, phone)
                )
            else:
                conn.execute(
                    "INSERT INTO leads (phone,name,industry,source,notes) VALUES (?,?,?,?,?)" if not PG_MODE
                    else "INSERT INTO leads (phone,name,industry,source,notes) VALUES (%s,%s,%s,%s,%s)",
                    (phone, name, industry, 'audit_tool', notes_str)
                )
        except Exception:
            pass  # Không để lỗi leads làm hỏng audit submit

        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True, 'id': lead_id}), 201

@app.route('/api/audit/leads', methods=['GET'])
@require_admin
def get_audit_leads():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM audit_leads ORDER BY created_at DESC LIMIT 200"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/audit/leads/<int:lead_id>', methods=['GET'])
@require_editor
def get_audit_lead(lead_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM audit_leads WHERE id=?", (lead_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(row))

@app.route('/api/audit/leads/<int:lead_id>', methods=['PUT'])
@require_admin
def update_audit_lead(lead_id):
    d = request.json or {}
    conn = get_db()
    conn.execute(
        "UPDATE audit_leads SET status=?, notes=? WHERE id=?",
        (d.get('status','new'), d.get('notes',''), lead_id)
    )
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/api/audit/leads/<int:lead_id>', methods=['DELETE'])
@require_admin
def delete_audit_lead(lead_id):
    conn = get_db()
    conn.execute("DELETE FROM audit_leads WHERE id=?", (lead_id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/api/audit/leads/bulk-delete', methods=['POST'])
@require_admin
def bulk_delete_audit_leads():
    d = request.json or {}
    ids = d.get('ids', [])
    if not ids:
        # Xóa tất cả lead rác (score = 0 hoặc null)
        conn = get_db()
        conn.execute("DELETE FROM audit_leads WHERE score IS NULL OR score = 0")
        conn.commit()
        conn.close()
        return jsonify({'ok': True, 'deleted': 'all_zero_score'})
    if not isinstance(ids, list):
        return jsonify({'error': 'ids không hợp lệ'}), 400
    try:
        ids = [int(i) for i in ids]
    except (TypeError, ValueError):
        return jsonify({'error': 'ids không hợp lệ'}), 400
    conn = get_db()
    conn.execute("DELETE FROM audit_leads WHERE id IN (" + ','.join('?' * len(ids)) + ")", ids)
    conn.commit()
    conn.close()
    return jsonify({'ok': True, 'deleted': len(ids)})


# ──────────────────────────────────────────
# API — KEYWORDS / SEO
# ──────────────────────────────────────────

KEYWORD_TARGETS_FILE = Path(__file__).resolve().parent / 'content' / 'keyword-targets.json'


def _keyword_key(value):
    return ' '.join(normalize('NFC', value or '').casefold().split())


@app.route('/api/keywords', methods=['GET'])
@require_admin
def get_keywords():
    targets = json.loads(KEYWORD_TARGETS_FILE.read_text(encoding='utf-8'))
    conn = get_db()
    try:
        keywords = conn.execute("""
            SELECT k.*, p.title as post_title FROM keywords k
            LEFT JOIN posts p ON k.post_id = p.id
            ORDER BY k.position ASC
        """).fetchall()
        posts = [dict(row) for row in conn.execute("""
            SELECT id, title, slug, post_type, focus_keyword FROM posts WHERE status=?
        """, ('published',)).fetchall()]
    finally:
        conn.close()
    by_slug = {post['slug']: post for post in posts}
    by_id = {post['id']: post for post in posts}
    by_focus = {}
    for post in posts:
        focus = _keyword_key(post['focus_keyword'])
        if focus:
            by_focus.setdefault(focus, []).append(post)

    results = []
    for row in keywords:
        keyword = dict(row)
        key = _keyword_key(keyword['keyword'])
        target = by_slug.get(targets.get(key)) or by_id.get(keyword['post_id'])
        matches = by_focus.get(key, [])
        if target is None and len(matches) == 1:
            target = matches[0]
        keyword['target_post_title'] = target['title'] if target else None
        keyword['target_post_url'] = post_path(target) if target else None
        results.append(keyword)
    return jsonify(results)

@app.route('/api/keywords', methods=['POST'])
@require_admin
def add_keyword():
    d = request.json
    conn = get_db()
    c = conn.execute("INSERT INTO keywords (keyword,position,search_volume,difficulty,post_id) VALUES (?,?,?,?,?)",
        (d['keyword'], d.get('position'), d.get('search_volume',0), d.get('difficulty','medium'), d.get('post_id')))
    conn.commit()
    conn.close()
    return jsonify({'id': c.lastrowid}), 201

@app.route('/api/keywords/<int:kw_id>', methods=['DELETE'])
@require_admin
def delete_keyword(kw_id):
    conn = get_db()
    conn.execute("DELETE FROM keywords WHERE id=?", (kw_id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})



# ──────────────────────────────────────────
# GOOGLE SEARCH CONSOLE INTEGRATION
# ──────────────────────────────────────────

@app.route('/admin/gsc/auth')
@require_admin
def gsc_auth():
    if not GSC_CLIENT_ID:
        return """<html><body style="font-family:sans-serif;padding:40px;background:#fef2f2">
        <h2>Chua cau hinh GOOGLE_CLIENT_ID</h2>
        <p>Vao Railway Variables them: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET</p>
        <a href="/admin">Ve Admin</a></body></html>"""
    scope = 'https://www.googleapis.com/auth/webmasters.readonly'
    auth_url = (
        'https://accounts.google.com/o/oauth2/v2/auth'
        f'?client_id={GSC_CLIENT_ID}'
        f'&redirect_uri={GSC_REDIRECT_URI}'
        '&response_type=code'
        f'&scope={scope}'
        '&access_type=offline'
        '&prompt=consent'
    )
    return redirect(auth_url)


@app.route('/admin/gsc/callback')
@require_admin
def gsc_callback():
    code = request.args.get('code')
    error = request.args.get('error')
    if error or not code:
        return f"<html><body style=\"font-family:sans-serif;padding:40px\"><h2>Loi OAuth: {error}</h2></body></html>"
    import urllib.request, urllib.parse
    data = urllib.parse.urlencode({
        'code': code, 'client_id': GSC_CLIENT_ID, 'client_secret': GSC_CLIENT_SECRET,
        'redirect_uri': GSC_REDIRECT_URI, 'grant_type': 'authorization_code'
    }).encode()
    req = urllib.request.Request('https://oauth2.googleapis.com/token', data=data)
    try:
        with urllib.request.urlopen(req) as resp:
            token_data = json.loads(resp.read())
    except Exception as e:
        return f"<html><body style=\"padding:40px\"><h2>Loi lay token: {e}</h2></body></html>"
    refresh_token = token_data.get('refresh_token', '')
    return f"""<html><body style="font-family:sans-serif;padding:40px;background:#f0fdf4">
    <h2>Ket noi Google Search Console thanh cong!</h2>
    <p>Copy Refresh Token va them vao Railway Variables:</p>
    <div style="background:#1e293b;color:#4ade80;padding:16px;border-radius:10px;font-family:monospace;margin:16px 0;word-break:break-all">
      GOOGLE_REFRESH_TOKEN={refresh_token}
    </div>
    <ol style="line-height:2">
      <li>Vao railway.app - project - Variables</li>
      <li>Them: GOOGLE_REFRESH_TOKEN = (paste token tren)</li>
      <li>Railway tu redeploy</li>
      <li>Quay lai Admin - SEO Keywords - nhan "Sync GSC"</li>
    </ol>
    <a href="/admin" style="display:inline-block;margin-top:16px;padding:10px 20px;background:#0d1b3e;color:#fff;border-radius:8px;text-decoration:none">Ve Admin</a>
    </body></html>"""


def _gsc_get_credentials():
    if not GSC_AVAILABLE or not GSC_REFRESH_TOKEN or not GSC_CLIENT_ID:
        return None
    creds = Credentials(
        token=None, refresh_token=GSC_REFRESH_TOKEN,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=GSC_CLIENT_ID, client_secret=GSC_CLIENT_SECRET
    )
    creds.refresh(Request())
    return creds


@app.route('/api/gsc/sync', methods=['POST'])
@require_admin
def gsc_sync():
    if not GSC_REFRESH_TOKEN:
        return jsonify({'error': 'Chua cau hinh GOOGLE_REFRESH_TOKEN. Vao /admin/gsc/auth de setup.'}), 400
    try:
        creds = _gsc_get_credentials()
        if not creds:
            return jsonify({'error': 'Khong lay duoc credentials'}), 500
        service = googleapiclient.discovery.build('searchconsole', 'v1', credentials=creds, cache_discovery=False)
        body = {
            'startDate': (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d'),
            'endDate': datetime.now().strftime('%Y-%m-%d'),
            'dimensions': ['query'], 'rowLimit': 50
        }
        resp = service.searchanalytics().query(siteUrl=GSC_SITE_URL, body=body).execute()
        rows = resp.get('rows', [])
        if not rows:
            return jsonify({'ok': True, 'updated': 0, 'inserted': 0, 'message': 'GSC chua co data'})
        conn = get_db()
        updated, inserted = 0, 0
        for row in rows:
            kw   = row['keys'][0]
            pos  = round(row.get('position', 0))
            clicks = row.get('clicks', 0)
            imps   = row.get('impressions', 0)
            ctr    = round(row.get('ctr', 0) * 100, 1)
            existing = conn.execute("SELECT id, position FROM keywords WHERE keyword=?", (kw,)).fetchone()
            if existing:
                prev_pos = existing['position'] or pos
                conn.execute(
                    "UPDATE keywords SET position=?, prev_position=?, clicks=?, impressions=?, ctr=?, updated_at=? WHERE id=?",
                    (pos, prev_pos, clicks, imps, ctr, datetime.now().isoformat(), existing['id']))
                updated += 1
            else:
                conn.execute(
                    "INSERT INTO keywords (keyword,position,prev_position,clicks,impressions,ctr,search_volume,difficulty) VALUES (?,?,?,?,?,?,?,?)",
                    (kw, pos, pos, clicks, imps, ctr, 0, 'medium'))
                inserted += 1
        conn.commit()
        conn.close()
        return jsonify({'ok': True, 'updated': updated, 'inserted': inserted, 'total_rows': len(rows)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/gsc/status', methods=['GET'])
@require_admin
def gsc_status():
    return jsonify({
        'configured': bool(GSC_REFRESH_TOKEN and GSC_CLIENT_ID),
        'site_url': GSC_SITE_URL,
        'has_client_id': bool(GSC_CLIENT_ID),
        'has_refresh_token': bool(GSC_REFRESH_TOKEN),
        'gsc_available': GSC_AVAILABLE
    })

# ──────────────────────────────────────────
# API — TRAFFIC & DASHBOARD
# ──────────────────────────────────────────

# ──────────────────────────────────────────
# API — USER MANAGEMENT
# ──────────────────────────────────────────

@app.route('/api/users', methods=['GET'])
@require_admin
def list_users():
    try:
        conn = get_db()
        rows = conn.execute("SELECT id,username,role,full_name,active,created_at FROM users ORDER BY id").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
    except Exception as e:
        return jsonify({'error': str(e), 'type': type(e).__name__}), 500

@app.route('/api/users', methods=['POST'])
@require_admin
def create_user():
    d = request.json or {}
    username = d.get('username','').strip()
    password = d.get('password','').strip()
    role = d.get('role','editor')
    full_name = d.get('full_name','').strip()
    if not username or not password:
        return jsonify({'error': 'Thieu username hoac password'}), 400
    if role not in ('admin','editor'):
        return jsonify({'error': 'Role khong hop le'}), 400
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (username,password_hash,role,full_name,active) VALUES (?,?,?,?,1)",
            (username, generate_password_hash(password), role, full_name)
        )
        conn.commit()
        conn.close()
        return jsonify({'ok': True}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/users/<int:uid>', methods=['PUT'])
@require_admin
def update_user(uid):
    d = request.json or {}
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Khong tim thay user'}), 404
    full_name = d.get('full_name', row['full_name'])
    role = d.get('role', row['role'])
    active = d.get('active', row['active'])
    if role not in ('admin','editor'):
        conn.close()
        return jsonify({'error': 'Role khong hop le'}), 400
    if 'password' in d and d['password']:
        new_hash = generate_password_hash(d['password'])
        conn.execute("UPDATE users SET full_name=?,role=?,active=?,password_hash=? WHERE id=?",
                     (full_name, role, active, new_hash, uid))
    else:
        conn.execute("UPDATE users SET full_name=?,role=?,active=? WHERE id=?",
                     (full_name, role, active, uid))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/users/<int:uid>', methods=['DELETE'])
@require_admin
def delete_user(uid):
    # Khong cho xoa chinh minh
    conn = get_db()
    row = conn.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Khong tim thay user'}), 404
    if row['username'] == session.get('user_username'):
        conn.close()
        return jsonify({'error': 'Khong the xoa chinh minh'}), 400
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


# GA4 ENDPOINTS
@app.route('/admin/ga4/auth')
@require_admin
def ga4_auth():
    if not GSC_CLIENT_ID:
        return "Chua cau hinh GOOGLE_CLIENT_ID", 400
    from urllib.parse import urlencode
    params = {
        'client_id': GSC_CLIENT_ID,
        'redirect_uri': GA4_REDIRECT_URI,
        'response_type': 'code',
        'scope': GA4_SCOPE,
        'access_type': 'offline',
        'prompt': 'consent',
    }
    return redirect('https://accounts.google.com/o/oauth2/auth?' + urlencode(params))

@app.route('/admin/ga4/callback')
@require_admin
def ga4_callback():
    code = request.args.get('code')
    if not code:
        return "Loi: khong co code", 400
    import urllib.request as _ur, urllib.parse as _up, json as _js
    data = _up.urlencode({
        'code': code,
        'client_id': GSC_CLIENT_ID,
        'client_secret': GSC_CLIENT_SECRET,
        'redirect_uri': GA4_REDIRECT_URI,
        'grant_type': 'authorization_code',
    }).encode()
    try:
        req = _ur.urlopen('https://oauth2.googleapis.com/token', data)
        tokens = _js.loads(req.read().decode())
        rt = tokens.get('refresh_token', '')
        if not rt:
            return "Loi: khong lay duoc refresh_token. Thu lai.", 400
        html = (
            "<!DOCTYPE html><html><head><meta charset=UTF-8><style>"
            "body{font-family:sans-serif;max-width:600px;margin:60px auto;padding:20px}"
            ".box{background:#f0fdf4;border:1px solid #10b981;border-radius:12px;padding:24px}"
            "code{background:#1e293b;color:#10b981;padding:12px 16px;border-radius:8px;"
            "display:block;word-break:break-all;margin:12px 0;font-size:13px}"
            "</style></head><body><div class=box>"
            "<h2>Ket noi GA4 thanh cong!</h2>"
            "<p>Copy GA4 Refresh Token va them vao Railway Variables:</p>"
            "<code>GA4_REFRESH_TOKEN=" + rt + "</code>"
            "<ol><li>Vao railway.app - project - Variables</li>"
            "<li>Them: GA4_REFRESH_TOKEN = (paste token tren)</li>"
            "<li>Railway tu redeploy</li>"
            "<li>Quay lai Admin - Traffic - nhan Sync GA4</li></ol>"
            "<a href=/admin style=background:#0d1b3e;color:#fff;padding:10px 20px;"
            "border-radius:8px;text-decoration:none>Ve Admin</a>"
            "</div></body></html>"
        )
        return html
    except Exception as e:
        return "Loi: " + str(e), 500

@app.route('/api/ga4/status', methods=['GET'])
@require_admin
def ga4_status():
    return jsonify({
        'configured': bool(GA4_REFRESH_TOKEN),
        'property_id': GA4_PROPERTY_ID,
        'has_refresh_token': bool(GA4_REFRESH_TOKEN),
    })

@app.route('/api/ga4/sync', methods=['POST'])
@require_admin
def ga4_sync():
    if not GA4_REFRESH_TOKEN:
        return jsonify({'error': 'Chua cau hinh GA4_REFRESH_TOKEN. Vao /admin/ga4/auth de setup.'}), 400
    if not GSC_AVAILABLE:
        return jsonify({'error': 'Thieu google-api-python-client package'}), 500
    try:
        creds = Credentials(
            token=None,
            refresh_token=GA4_REFRESH_TOKEN,
            token_uri='https://oauth2.googleapis.com/token',
            client_id=GSC_CLIENT_ID,
            client_secret=GSC_CLIENT_SECRET,
            scopes=[GA4_SCOPE]
        )
        creds.refresh(Request())
        service = googleapiclient.discovery.build('analyticsdata', 'v1beta', credentials=creds)
        body = {
            'dateRanges': [{'startDate': '30daysAgo', 'endDate': 'yesterday'}],
            'dimensions': [{'name': 'date'}],
            'metrics': [
                {'name': 'sessions'},
                {'name': 'screenPageViews'},
                {'name': 'newUsers'},
                {'name': 'bounceRate'},
                {'name': 'averageSessionDuration'},
            ],
            'orderBys': [{'dimension': {'dimensionName': 'date'}}],
        }
        resp = service.properties().runReport(
            property='properties/' + GA4_PROPERTY_ID, body=body).execute()
        rows = resp.get('rows', [])
        if not rows:
            return jsonify({'ok': True, 'synced': 0, 'message': 'GA4 chua co data'})
        conn = get_db()
        synced = 0
        for row in rows:
            raw_date = row['dimensionValues'][0]['value']
            date = raw_date[:4] + '-' + raw_date[4:6] + '-' + raw_date[6:]
            vals = row['metricValues']
            sessions  = int(float(vals[0]['value']))
            pageviews = int(float(vals[1]['value']))
            new_users = int(float(vals[2]['value']))
            bounce    = round(float(vals[3]['value']) * 100, 1)
            duration  = int(float(vals[4]['value']))
            existing = conn.execute("SELECT id FROM traffic_daily WHERE date=?", (date,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE traffic_daily SET sessions=?,pageviews=?,new_users=?,bounce_rate=?,avg_duration=? WHERE date=?",
                    (sessions, pageviews, new_users, bounce, duration, date))
            else:
                conn.execute(
                    "INSERT INTO traffic_daily (date,sessions,pageviews,new_users,bounce_rate,avg_duration) VALUES (?,?,?,?,?,?)",
                    (date, sessions, pageviews, new_users, bounce, duration))
            synced += 1
        conn.commit()
        conn.close()
        return jsonify({'ok': True, 'synced': synced})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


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


@app.route('/api/dashboard/detail', methods=['GET'])
@require_editor
def dashboard_detail():
    conn = get_db()
    from datetime import date, timedelta
    today = date.today()

    # 5 leads mới nhất
    recent_leads = [dict(r) for r in conn.execute(
        "SELECT id,name,phone,industry,status,source,created_at FROM leads ORDER BY created_at DESC LIMIT 5"
    ).fetchall()]

    # Top 5 bài viết theo SEO score
    top_posts = [dict(r) for r in conn.execute(
        "SELECT id,title,seo_score,status,word_count,slug FROM posts WHERE status='published' ORDER BY seo_score DESC LIMIT 5"
    ).fetchall()]

    # Top 5 keywords vị trí tốt nhất
    top_keywords = [dict(r) for r in conn.execute(
        "SELECT keyword,position,prev_position FROM keywords WHERE position IS NOT NULL ORDER BY position ASC LIMIT 5"
    ).fetchall()]

    # Leads theo tuần (4 tuần gần nhất)
    leads_weekly = []
    for i in range(3, -1, -1):
        wstart = (today - timedelta(days=(i+1)*7)).isoformat()
        wend   = (today - timedelta(days=i*7)).isoformat()
        count  = conn.execute(
            "SELECT COUNT(*) FROM leads WHERE created_at >= ? AND created_at < ?", (wstart, wend)
        ).fetchone()[0]
        leads_weekly.append({'week': f'T-{i}' if i > 0 else 'Tuần này', 'count': count})

    # Funnel
    contacted = conn.execute("SELECT COUNT(*) FROM leads WHERE status='contacted'").fetchone()[0]
    new_l     = conn.execute("SELECT COUNT(*) FROM leads WHERE status='new'").fetchone()[0]
    converted = conn.execute("SELECT COUNT(*) FROM leads WHERE status='converted'").fetchone()[0]

    # Leads theo ngành
    by_industry = [dict(r) for r in conn.execute(
        "SELECT industry, COUNT(*) as cnt FROM leads WHERE industry IS NOT NULL AND industry != '' GROUP BY industry ORDER BY cnt DESC LIMIT 5"
    ).fetchall()]

    conn.close()
    return jsonify({
        'recent_leads': recent_leads,
        'top_posts': top_posts,
        'top_keywords': top_keywords,
        'leads_weekly': leads_weekly,
        'funnel': {'new': new_l, 'contacted': contacted, 'converted': converted},
        'by_industry': by_industry,
    })


@app.route('/sitemap.xml')
def sitemap():
    from flask import Response
    from xml.etree import ElementTree as ET
    conn = get_db()
    try:
        posts = conn.execute("SELECT slug, post_type, updated_at, published_at FROM posts WHERE status=? ORDER BY id", ('published',)).fetchall()
    finally:
        conn.close()
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in ('/', '/blog', '/audit'):
        entry = ET.SubElement(root, 'url')
        ET.SubElement(entry, 'loc').text = SITE_URL + path
        # Không thay lastmod của trang tĩnh bằng ngày mỗi lần crawler gọi.
    for row in posts:
        post = dict(row)
        entry = ET.SubElement(root, 'url')
        ET.SubElement(entry, 'loc').text = SITE_URL + post_path(post)
        mod = iso_date(post['updated_at'] or post['published_at'])
        if mod:
            ET.SubElement(entry, 'lastmod').text = mod[:10]
    return Response(ET.tostring(root, encoding='utf-8', xml_declaration=True), mimetype='application/xml')


@app.route('/robots.txt')
def robots():
    from flask import Response
    txt = "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\n\nSitemap: https://www.zalominiapp.com/sitemap.xml\n"
    return Response(txt, mimetype='text/plain')


# ──────────────────────────────────────────
# ONE-TIME SEED: 5 bài blog SEO
# ──────────────────────────────────────────
_SEED_POSTS = [
    {
        "title": "Chi Phí Làm Zalo Mini App Hết Bao Nhiêu Tiền? [Bảng Giá Thực Tế 2025]",
        "slug": "chi-phi-lam-zalo-mini-app",
        "focus_keyword": "chi phí zalo mini app",
        "seo_description": "Bảng giá chi phí làm Zalo Mini App 2025 từ gói Basic đến Enterprise. So sánh thực tế, chi phí ẩn cần biết và khi nào nên đầu tư Mini App cho doanh nghiệp.",
        "seo_title": "Chi Phí Làm Zalo Mini App Hết Bao Nhiêu Tiền? [Bảng Giá Thực Tế 2025]",
        "industry": "Zalo", "status": "draft", "post_type": "blog", "word_count": 582,
        "content": """<h2>Chi Phí Làm Zalo Mini App Hết Bao Nhiêu Tiền? [Bảng Giá Thực Tế 2025]</h2>
<p>"Làm Zalo Mini App tốn bao nhiêu?" — Đây là câu tôi nhận được nhiều nhất từ các giám đốc kinh doanh, chủ chuỗi F&B và quản lý marketing trong 2 năm qua.</p>
<p>Câu trả lời không đơn giản vì chi phí phụ thuộc vào quy mô, tính năng và đơn vị triển khai. Bài viết này sẽ đưa ra con số thực tế — không vẽ vời, không giấu phí ẩn.</p>
<h2>Zalo Mini App là gì? Tóm tắt nhanh</h2>
<p>Zalo Mini App là ứng dụng chạy <strong>trực tiếp trong Zalo</strong>, không cần tải về từ App Store hay Google Play. Người dùng mở Zalo lên là dùng được ngay.</p>
<p>Với 75 triệu người dùng Zalo tại Việt Nam, đây là kênh để doanh nghiệp tiếp cận khách hàng trực tiếp — không qua trung gian, không tốn phí quảng cáo mỗi lần remarketing.</p>
<h2>Bảng Giá Zalo Mini App 2025</h2>
<p>Hiện nay có 3 hướng để có Zalo Mini App:</p>
<h3>1. Tự build (thuê lập trình viên hoặc agency)</h3>
<table><tr><th>Hạng mục</th><th>Chi phí ước tính</th></tr>
<tr><td>Thiết kế UI/UX</td><td>20 – 50 triệu</td></tr>
<tr><td>Lập trình frontend</td><td>30 – 80 triệu</td></tr>
<tr><td>Backend + Database</td><td>40 – 100 triệu</td></tr>
<tr><td>Tích hợp POS, CRM</td><td>20 – 50 triệu</td></tr>
<tr><td>Bảo trì hàng năm</td><td>20 – 40 triệu/năm</td></tr>
<tr><td><strong>Tổng</strong></td><td><strong>110 – 320 triệu</strong></td></tr></table>
<h3>2. Dùng nền tảng SaaS có sẵn (CNV CDP)</h3>
<table><tr><th>Gói</th><th>Giá/năm</th><th>Hỗ trợ</th></tr>
<tr><td>Basic</td><td>10,8 triệu</td><td>14 ngày</td></tr>
<tr><td>Pro</td><td>30 triệu</td><td>3 tháng</td></tr>
<tr><td>Enterprise</td><td>50 triệu</td><td>6 tháng</td></tr></table>
<p><strong>Combo Mini App + CDP</strong>: từ <strong>20,4 triệu/năm</strong></p>
<h2>Chi Phí Phát Sinh Cần Biết Trước</h2>
<ul><li><strong>ZNS:</strong> ~100 – 300đ/tin</li>
<li><strong>ZCA:</strong> Phí nâng cấp OA tích vàng</li>
<li><strong>Kết nối POS/CRM:</strong> Miễn phí với Sapo; 8,4 triệu với hệ thống khác</li></ul>
<h2>Tóm Lại: Nên Chọn Hướng Nào?</h2>
<p>Nếu doanh nghiệp chưa có hệ thống loyalty và muốn triển khai nhanh trong <strong>21 ngày</strong>, gói SaaS kết hợp CDP là lựa chọn tối ưu về chi phí và thời gian.</p>"""
    },
    {
        "title": "Zalo OA là gì? Hướng Dẫn Setup Zalo Official Account Cho Doanh Nghiệp 2025",
        "slug": "zalo-oa-la-gi-huong-dan-setup",
        "focus_keyword": "zalo oa là gì",
        "seo_description": "Zalo OA là gì, cách tạo tài khoản, lợi ích cho doanh nghiệp và cách dùng Broadcast để tăng doanh thu. Hướng dẫn thực tế từ chuyên gia 11 năm.",
        "seo_title": "Zalo OA là gì? Hướng Dẫn Setup Zalo Official Account 2025",
        "industry": "Zalo", "status": "draft", "post_type": "blog", "word_count": 569,
        "content": """<h2>Zalo OA là gì? Hướng Dẫn Setup Zalo Official Account Cho Doanh Nghiệp 2025</h2>
<p>Nếu bạn đang kinh doanh tại Việt Nam mà chưa có Zalo OA, bạn đang bỏ qua kênh tiếp cận <strong>75 triệu người dùng miễn phí</strong> mỗi tháng.</p>
<h2>Zalo OA là gì?</h2>
<p><strong>Zalo Official Account (Zalo OA)</strong> là tài khoản Zalo chính thức dành cho tổ chức, doanh nghiệp và thương hiệu — tương tự Fanpage Facebook nhưng hoạt động trong môi trường Zalo.</p>
<h2>Sự Khác Biệt Giữa Zalo OA và Zalo Cá Nhân</h2>
<table><tr><th>Tiêu chí</th><th>Zalo Cá Nhân</th><th>Zalo OA</th></tr>
<tr><td>Giới hạn kết bạn</td><td>2.000 người</td><td>Không giới hạn</td></tr>
<tr><td>Gửi tin hàng loạt</td><td>Không</td><td>Có (Broadcast)</td></tr>
<tr><td>Kết nối Mini App</td><td>Không</td><td>Có</td></tr>
<tr><td>Chạy Zalo Ads</td><td>Không</td><td>Có</td></tr></table>
<h2>Tính Năng Vàng: Broadcast Miễn Phí</h2>
<p>Mỗi tháng, bạn được gửi <strong>4 tin Broadcast miễn phí cho mỗi follower</strong>. Nếu bạn có 10.000 người follow OA, mỗi tháng bạn có thể gửi 40.000 tin hoàn toàn miễn phí.</p>
<p>Tin nhắn Zalo đạt tỷ lệ mở <strong>70 – 80%</strong> — cao hơn email (15 – 20%) vì hiển thị như tin nhắn thông thường.</p>
<h2>Cách Tạo Zalo OA — Từng Bước</h2>
<ol><li>Truy cập <strong>oa.zalo.me</strong> → Đăng nhập → Chọn "Tạo tài khoản OA mới"</li>
<li>Chọn loại OA: Doanh nghiệp (cần giấy phép) hoặc Cá nhân</li>
<li>Điền thông tin, upload logo và tài liệu</li>
<li>Chờ xét duyệt 3 – 7 ngày làm việc</li>
<li>Setup menu, tin chào mừng, webhook CRM/POS</li></ol>
<h2>Zalo OA + Mini App = Private Traffic Hoàn Chỉnh</h2>
<p>Kết hợp với Zalo Mini App, Zalo OA trở thành hệ sinh thái khép kín: khách follow OA → nhận broadcast → vào Mini App mua sắm, tích điểm → ZNS nhắc lịch → CDP ghi nhận toàn bộ hành vi → remarketing đúng tệp. Toàn bộ vòng lặp chạy tự động.</p>"""
    },
    {
        "title": "Zalo Mini App vs App Native: Doanh Nghiệp Nên Chọn Cái Nào?",
        "slug": "zalo-mini-app-vs-app-native",
        "focus_keyword": "zalo mini app vs app native",
        "seo_description": "So sánh chi tiết Zalo Mini App và App Native về chi phí, thời gian, tỷ lệ dùng thực tế. Giúp doanh nghiệp chọn đúng giải pháp theo bài toán cụ thể.",
        "seo_title": "Zalo Mini App vs App Native: Doanh Nghiệp Nên Chọn Cái Nào?",
        "industry": "Zalo", "status": "draft", "post_type": "blog", "word_count": 505,
        "content": """<h2>Zalo Mini App vs App Native: Doanh Nghiệp Nên Chọn Cái Nào?</h2>
<p>Nhiều doanh nghiệp đang cân nhắc giữa làm App riêng (App Native) và Zalo Mini App. Cả hai đều có thể làm được tích điểm, loyalty, đặt hàng — nhưng chi phí, thời gian và tỷ lệ sử dụng thực tế chênh nhau rất lớn.</p>
<h2>So Sánh Chi Tiết 7 Tiêu Chí</h2>
<table><tr><th>Tiêu chí</th><th>App Native</th><th>Zalo Mini App</th></tr>
<tr><td>Chi phí triển khai</td><td>110 – 320 triệu</td><td>10,8 – 50 triệu/năm</td></tr>
<tr><td>Thời gian ra mắt</td><td>3 – 6 tháng</td><td>21 ngày</td></tr>
<tr><td>Người dùng cần tải về</td><td>Có (rào cản lớn)</td><td>Không</td></tr>
<tr><td>Tỷ lệ cài đặt thực tế</td><td>3 – 8% khách hàng</td><td>40 – 70%</td></tr>
<tr><td>Chi phí bảo trì</td><td>20 – 40 triệu/năm</td><td>Bao gồm trong gói</td></tr>
<tr><td>Tích hợp marketing</td><td>Cần build riêng</td><td>Sẵn có: ZNS, Broadcast, Flow</td></tr></table>
<h2>Vấn Đề Lớn Nhất Của App Native: Tỷ Lệ Cài Đặt</h2>
<p>Trung bình chỉ <strong>3 – 8% khách hàng</strong> của một chuỗi bán lẻ chịu cài App riêng. Trong khi đó, Zalo đã sẵn có trong máy của <strong>75 triệu người Việt Nam</strong>.</p>
<h2>Khi Nào Nên Chọn Zalo Mini App?</h2>
<ul><li>Doanh nghiệp F&B, Retail, Spa, Gym, Bất động sản có tệp KH người Việt</li>
<li>Muốn ra mắt nhanh trong vòng 1 tháng</li>
<li>Ngân sách dưới 50 triệu/năm</li>
<li>Không có team kỹ thuật nội bộ</li></ul>
<h2>Khi Nào Nên Chọn App Native?</h2>
<ul><li>Sản phẩm phức tạp cần AR, camera, GPS chuyên sâu</li>
<li>Có tệp KH quốc tế (không dùng Zalo)</li>
<li>Ngân sách trên 200 triệu và có team tech sẵn</li></ul>
<h2>Kết Luận</h2>
<p>Với 95% doanh nghiệp vừa và nhỏ tại Việt Nam — Zalo Mini App là lựa chọn tối ưu hơn về chi phí, tốc độ và tỷ lệ tiếp cận khách hàng thực tế.</p>"""
    },
    {
        "title": "ZNS Zalo là gì? Giá ZNS 2025 và Cách Triển Khai Hiệu Quả Theo Ngành",
        "slug": "zns-zalo-la-gi-gia-2025",
        "focus_keyword": "zns zalo là gì",
        "seo_description": "ZNS Zalo là gì, bảng giá ZNS 2025, so sánh ZNS với Broadcast và hướng dẫn triển khai ZNS hiệu quả cho F&B, Spa, Retail, Auto theo từng ngành.",
        "seo_title": "ZNS Zalo là gì? Giá ZNS 2025 và Cách Triển Khai Theo Ngành",
        "industry": "Zalo", "status": "draft", "post_type": "blog", "word_count": 633,
        "content": """<h2>ZNS Zalo là gì? Giá ZNS 2025 và Cách Triển Khai Hiệu Quả Theo Ngành</h2>
<p>ZNS (Zalo Notification Service) là tính năng nhiều doanh nghiệp hỏi tôi nhất — nhưng cũng là tính năng bị dùng sai nhiều nhất.</p>
<h2>ZNS là gì?</h2>
<p><strong>Zalo Notification Service (ZNS)</strong> là dịch vụ gửi tin nhắn thông báo chính thức từ doanh nghiệp đến số điện thoại Zalo của khách hàng — <strong>kể cả khi khách chưa follow OA</strong>.</p>
<h2>ZNS vs Broadcast Zalo</h2>
<table><tr><th>Tiêu chí</th><th>ZNS</th><th>Broadcast OA</th></tr>
<tr><td>Gửi KH chưa follow OA</td><td>✅ Có</td><td>❌ Không</td></tr>
<tr><td>Chi phí</td><td>Tính phí theo tin</td><td>4 tin/follower/tháng miễn phí</td></tr>
<tr><td>Tỷ lệ mở</td><td>85 – 95%</td><td>70 – 80%</td></tr></table>
<h2>Giá ZNS Zalo 2025</h2>
<table><tr><th>Loại ZNS</th><th>Giá tham khảo/tin</th></tr>
<tr><td>ZNS Thông báo giao dịch</td><td>~100 – 200đ</td></tr>
<tr><td>ZNS Chăm sóc KH</td><td>~200 – 350đ</td></tr>
<tr><td>ZNS Xác thực OTP</td><td>~100đ</td></tr></table>
<h2>5 Use Case ZNS Hiệu Quả Nhất</h2>
<h3>F&B — Nhắc lịch đặt bàn</h3>
<p>Gửi ZNS 2 giờ trước giờ đặt bàn. Giảm no-show 30 – 50%.</p>
<h3>Spa — Nhắc liệu trình</h3>
<p>Gửi ZNS trước ngày tái khám 3 ngày. Tăng completion rate liệu trình 20 – 35%.</p>
<h3>Bán lẻ — Xác nhận đơn hàng</h3>
<p>Gửi ngay khi đơn được tạo. Giảm cuộc gọi hỏi thăm đơn 60%.</p>
<h3>Auto — Nhắc bảo dưỡng</h3>
<p>Gửi khi xe gần đến ngày bảo dưỡng. Tăng tỷ lệ quay lại đúng hạn 40%.</p>
<h3>Fitness — Nhắc gia hạn gói tập</h3>
<p>Gửi trước 7 ngày khi gói hết hạn. Tăng renewal rate 25 – 40%.</p>
<h2>ZNS + CDP = Tự Động Hoàn Toàn</h2>
<p>Khi tích hợp ZNS với CNV CDP, toàn bộ quy trình chạy tự động 100%: hệ thống tự theo dõi điều kiện và kích hoạt gửi ZNS đúng thời điểm — không cần nhân viên gửi thủ công.</p>"""
    },
    {
        "title": "Zalo Marketing cho F&B: 5 Flow Automation Tăng Doanh Thu Thực Tế",
        "slug": "zalo-marketing-fnb-flow-automation",
        "focus_keyword": "zalo marketing fnb",
        "seo_description": "5 flow Zalo Marketing automation thực tế cho ngành F&B: chào mừng KH mới, nhắc đặt bàn, sinh nhật, win-back và upsell theo phân khúc. Kết quả đo được, triển khai ngay.",
        "seo_title": "Zalo Marketing cho F&B: 5 Flow Automation Tăng Doanh Thu",
        "industry": "F&B", "status": "draft", "post_type": "blog", "word_count": 828,
        "content": """<h2>Zalo Marketing cho F&B: 5 Flow Automation Tăng Doanh Thu Thực Tế</h2>
<p>Chuỗi F&B đang đối mặt với 3 bài toán giống nhau: chi phí quảng cáo tăng cao, khách mới không quay lại và nhân viên mất thời gian làm thủ công những việc lẽ ra máy làm được.</p>
<h2>Tại Sao F&B Cần Zalo Marketing?</h2>
<ul><li>Chi phí kéo 1 khách mới qua Facebook Ads: <strong>80.000 – 200.000đ</strong></li>
<li>Chi phí giữ 1 khách cũ qua Zalo Broadcast: <strong>0 – 5.000đ</strong></li>
<li>Tỷ lệ mở tin Zalo: <strong>70 – 80%</strong></li></ul>
<h2>Flow 1: Chào Mừng Khách Hàng Mới</h2>
<p>Kích hoạt ngay khi follow OA. Gửi voucher 15%, nhắc ngày 3 và nhắc hết hạn ngày 6. <strong>Kết quả: tỷ lệ dùng voucher 35 – 50%.</strong></p>
<h2>Flow 2: Nhắc Lịch Đặt Bàn</h2>
<p>ZNS xác nhận ngay → nhắc 24h trước → nhắc 2h trước → follow-up nếu no-show. <strong>Kết quả: giảm no-show từ 25% xuống 8 – 12%.</strong></p>
<h2>Flow 3: Sinh Nhật Khách Hàng</h2>
<p>Broadcast 7 ngày trước → ZNS voucher đúng ngày → nhắc nếu chưa dùng. <strong>Kết quả: tỷ lệ dùng ưu đãi 60 – 75%.</strong></p>
<h2>Flow 4: Win-back Khách Lâu Không Quay Lại</h2>
<p>Kích hoạt khi không có giao dịch 45 ngày. 3 tin với ưu đãi tăng dần. <strong>Kết quả: win-back rate 15 – 25%.</strong></p>
<h2>Flow 5: Upsell Theo Phân Khúc</h2>
<p>CDP tự phân nhóm KH theo chi tiêu → gửi đúng tin cho đúng nhóm (Vàng, Bạc, Mới). <strong>Kết quả: tăng AOV 18 – 25%.</strong></p>
<h2>Kết Quả Sau 3 Tháng</h2>
<ul><li>Tỷ lệ khách quay lại tăng từ 22% lên 38%</li>
<li>Chi phí marketing/khách giảm 40 – 60%</li>
<li>Doanh thu từ kênh Zalo chiếm 15 – 30% tổng doanh thu</li>
<li>Nhân viên tiết kiệm 8 – 12 giờ/tuần</li></ul>"""
    },
]

@app.route('/admin/seed-blog-posts')
@require_admin
def seed_blog_posts():
    conn = get_db()
    inserted, skipped = 0, 0
    for p in _SEED_POSTS:
        existing = conn.execute("SELECT id FROM posts WHERE slug=?", (p['slug'],)).fetchone()
        if existing:
            skipped += 1
            continue
        wc = p.get('word_count', 0)
        conn.execute("""INSERT INTO posts
            (title,slug,content,industry,status,post_type,focus_keyword,seo_title,seo_description,word_count)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (p['title'], p['slug'], p['content'], p['industry'], p['status'],
             p['post_type'], p['focus_keyword'], p['seo_title'], p['seo_description'], wc))
        inserted += 1
    conn.commit()
    conn.close()
    return f"""<html><body style="font-family:sans-serif;padding:40px;background:#f0fdf4">
    <h2>✅ Seed hoàn tất</h2>
    <p>Đã thêm: <strong>{inserted} bài</strong> | Bỏ qua (đã có): <strong>{skipped} bài</strong></p>
    <a href="/admin" style="display:inline-block;margin-top:16px;padding:10px 20px;background:#0d1b3e;color:#fff;border-radius:8px;text-decoration:none">← Về Admin Dashboard</a>
    </body></html>"""



@app.route('/admin/publish-blog-posts')
@require_admin
def publish_blog_posts():
    """Publish tất cả bài blog đang draft để homepage hiện được"""
    conn = get_db()
    now = datetime.now().isoformat()
    result = conn.execute(
        "UPDATE posts SET status='published', published_at=? WHERE status='draft' AND post_type='blog'",
        (now,)
    )
    count = result.rowcount if hasattr(result, 'rowcount') else '?'
    conn.commit()
    conn.close()
    return f"""<html><body style="font-family:sans-serif;padding:40px;background:#f0fdf4">
    <h2>✅ Đã publish {count} bài blog</h2>
    <p>Tất cả bài viết blog đang draft đã được chuyển sang <strong>published</strong>.</p>
    <p>Trang chủ (<a href="/">/</a>) sẽ hiển thị tối đa 3 bài mới nhất.</p>
    <a href="/admin" style="display:inline-block;margin-top:16px;padding:10px 20px;background:#0d1b3e;color:#fff;border-radius:8px;text-decoration:none">← Về Admin Dashboard</a>
    </body></html>"""


# ──────────────────────────────────────────
# ONE-TIME SEED: 5 Case Studies
# ──────────────────────────────────────────
_SEED_CASE_STUDIES = [
    {
        "title": "Chuỗi Thời Trang Retail — Tăng 340% Tần Suất Mua Lại Với Zalo Mini App",
        "slug": "chuoi-thoi-trang-retail",
        "industry": "Retail",
        "post_type": "case_study",
        "status": "published",
        "focus_keyword": "zalo mini app thời trang retail",
        "seo_title": "Case Study: Chuỗi Thời Trang Tăng 340% Tần Suất Mua Lại Với Zalo Mini App",
        "seo_description": "Chuỗi thời trang 45 cửa hàng tăng tần suất mua lại 340%, tiết kiệm 60% chi phí SMS nhờ triển khai Zalo Mini App + CDP với CNV.",
        "word_count": 620,
        "kpi_data": '[{"value":"340%","label":"Tần suất mua lại","color":"","dir":"up"},{"value":"60%","label":"Giảm chi phí SMS","color":"green","dir":"down"},{"value":"45","label":"Cửa hàng tích hợp","color":"gold","dir":""},{"value":"3.2x","label":"ROI Campaign","color":"","dir":"up"}]',
        "excerpt": "Chuỗi 45 cửa hàng thời trang triển khai Zalo Mini App để thay thế SMS marketing — kết quả tần suất mua lại tăng 340% chỉ sau 6 tháng.",
        "content": """<h2>Bối Cảnh & Thách Thức</h2>
<p>Khách hàng là chuỗi thời trang nữ với <strong>45 cửa hàng</strong> tại Hà Nội và TP.HCM. Trước khi triển khai, họ đang gặp 3 vấn đề lớn:</p>
<ul>
<li>Chi phí SMS marketing hơn <strong>80 triệu/tháng</strong>, tỷ lệ đọc chỉ 15–20%</li>
<li>Không có dữ liệu khách hàng tập trung — mỗi cửa hàng dùng sổ tay hoặc Excel riêng</li>
<li>Chương trình tích điểm cũ (thẻ nhựa vật lý) khách hàng thường xuyên quên hoặc mất thẻ</li>
</ul>
<h2>Giải Pháp CNV CDP Triển Khai</h2>
<h3>1. Zalo Mini App — Thẻ thành viên số</h3>
<p>Thay thế hoàn toàn thẻ nhựa bằng Mini App tích hợp trong Zalo. Khách hàng mở Zalo, quét QR tại quầy là check-in và tích điểm ngay. Không cần tải thêm app.</p>
<h3>2. CDP — Hợp nhất dữ liệu 45 cửa hàng</h3>
<p>Toàn bộ lịch sử giao dịch từ 45 POS được đồng bộ về một hồ dữ liệu trung tâm. Đội marketing nhìn được: khách mua gì, ở cửa hàng nào, tần suất ra sao, giá trị đơn trung bình bao nhiêu.</p>
<h3>3. Automation — Kịch bản tự động theo hành vi</h3>
<ul>
<li><strong>Win-back flow:</strong> Khách không mua trong 45 ngày → tự động gửi ZNS voucher 10%</li>
<li><strong>Birthday flow:</strong> Sinh nhật khách hàng → tặng điểm bonus + thiệp cá nhân hóa</li>
<li><strong>Upsell flow:</strong> Sau khi mua áo → 3 ngày sau gợi ý quần/phụ kiện phối hợp</li>
</ul>
<h2>Kết Quả Sau 6 Tháng</h2>
<p>Sau 6 tháng triển khai với CNV CDP, chuỗi thời trang ghi nhận:</p>
<ul>
<li>Tần suất mua lại tăng <strong>340%</strong> — từ 1.2 lần/năm lên 4.1 lần/năm</li>
<li>Chi phí truyền thông giảm <strong>60%</strong> — từ 80 triệu/tháng xuống còn 32 triệu/tháng</li>
<li>Tỷ lệ mở ZNS đạt <strong>68%</strong> so với 17% của SMS trước đây</li>
<li>ROI campaign đạt <strong>3.2x</strong> — cứ 1 đồng bỏ vào thu về 3.2 đồng</li>
</ul>
<h2>Bài Học Rút Ra</h2>
<p>Điều làm nên sự khác biệt không phải công nghệ — mà là <strong>kịch bản hành vi</strong>. Khi bạn biết chính xác khách hàng đã mua gì, khi nào, và bao lâu chưa quay lại — bạn có thể nói đúng điều họ cần nghe vào đúng thời điểm họ sẵn sàng mua.</p>
<p>Zalo Mini App + CDP của CNV tạo ra vòng lặp đó — tự động, đo đếm được, và có thể nhân rộng cho bất kỳ chuỗi bán lẻ nào.</p>"""
    },
    {
        "title": "Chuỗi F&B Đa Chi Nhánh — Từ 0 Lên 120,000 Thành Viên Zalo Trong 4 Tháng",
        "slug": "chuoi-fnb-da-chi-nhanh",
        "industry": "F&B",
        "post_type": "case_study",
        "status": "published",
        "focus_keyword": "zalo mini app fnb chuỗi nhà hàng",
        "seo_title": "Case Study F&B: 0 → 120,000 Thành Viên Zalo Chỉ Trong 4 Tháng",
        "seo_description": "Chuỗi 28 nhà hàng đạt 120,000 thành viên Zalo và tăng 45% tỷ lệ đặt bàn online nhờ chiến lược gamification trên Zalo Mini App.",
        "word_count": 580,
        "kpi_data": '[{"value":"120K","label":"Thành viên Zalo","color":"","dir":"up"},{"value":"45%","label":"Đặt bàn online tăng","color":"green","dir":"up"},{"value":"4 tháng","label":"Thời gian đạt KPI","color":"gold","dir":""},{"value":"28","label":"Chi nhánh tích hợp","color":"","dir":""}]',
        "excerpt": "Chuỗi 28 nhà hàng đi từ 0 lên 120,000 thành viên Zalo trong 4 tháng bằng chiến lược gamification và tích hợp đặt bàn trực tiếp trên Mini App.",
        "content": """<h2>Bối Cảnh</h2>
<p>Khách hàng là chuỗi nhà hàng ẩm thực Việt với <strong>28 chi nhánh</strong> tại 5 tỉnh thành. Họ đang phụ thuộc hoàn toàn vào các nền tảng third-party (GrabFood, ShopeeFood) để có đơn hàng — dẫn đến chiết khấu 25–30% mỗi đơn và không có data khách hàng.</p>
<h2>Mục Tiêu</h2>
<ul>
<li>Xây dựng kênh đặt bàn/đặt món trực tiếp không qua trung gian</li>
<li>Thu thập data khách hàng thực (SĐT + hành vi) để remarketing</li>
<li>Tạo loyalty program thúc đẩy khách quay lại</li>
</ul>
<h2>Chiến Lược Triển Khai</h2>
<h3>Tháng 1–2: Thu hút thành viên qua Gamification</h3>
<p>Mỗi hoá đơn tại quán → quét QR → nhận "Spin the wheel" trên Mini App. Phần thưởng: điểm tích lũy, voucher món tráng miệng, hoặc giảm giá lần sau. <strong>Tỷ lệ quét QR đạt 73%</strong> — cao hơn kỳ vọng ban đầu (50%).</p>
<h3>Tháng 3–4: Bật kênh đặt bàn online</h3>
<p>Tích hợp tính năng đặt bàn trực tiếp vào Mini App. Khách đặt bàn = nhận điểm bonus ngay. Kết quả: <strong>45% lượt đặt bàn</strong> chuyển sang kênh Zalo trong vòng 6 tuần.</p>
<h2>Kết Quả</h2>
<ul>
<li><strong>120,000 thành viên</strong> Zalo Mini App sau 4 tháng (zero chi phí quảng cáo)</li>
<li>Tỷ lệ đặt bàn online qua Zalo tăng <strong>45%</strong></li>
<li>Tiết kiệm ước tính <strong>400–600 triệu đồng/tháng</strong> chiết khấu nền tảng third-party</li>
<li>Database 120K khách hàng có SĐT và hành vi — sẵn sàng cho chiến dịch CRM tiếp theo</li>
</ul>
<h2>Key Insight</h2>
<p>Gamification không phải là "trò chơi cho vui" — đó là cơ chế <strong>đổi trải nghiệm lấy data</strong>. Khi khách hàng thấy việc quét QR mang lại giá trị thực (quà, điểm, ưu đãi), họ sẵn sàng cho phép thương hiệu tiếp cận lại. Đây là foundation của CRM hiện đại trong ngành F&B.</p>"""
    },
    {
        "title": "Chuỗi Spa & Nha Khoa — Giảm 70% Tỷ Lệ No-Show Với Nhắc Lịch Tự Động",
        "slug": "chuoi-spa-nha-khoa",
        "industry": "Beauty",
        "post_type": "case_study",
        "status": "published",
        "focus_keyword": "zalo mini app spa nha khoa đặt lịch",
        "seo_title": "Case Study Spa & Nha Khoa: Giảm 70% No-Show Với Zalo Mini App + Nhắc Lịch Tự Động",
        "seo_description": "Chuỗi 15 cơ sở spa và nha khoa triển khai đặt lịch online + nhắc lịch tự động qua Zalo, giảm tỷ lệ no-show từ 35% xuống còn 10%.",
        "word_count": 540,
        "kpi_data": '[{"value":"70%","label":"Giảm tỷ lệ No-Show","color":"green","dir":"down"},{"value":"35%→10%","label":"No-show rate","color":"","dir":"down"},{"value":"2.4x","label":"Công suất phòng máy","color":"","dir":"up"},{"value":"15","label":"Cơ sở tích hợp","color":"gold","dir":""}]',
        "excerpt": "15 cơ sở spa và nha khoa giảm tỷ lệ no-show từ 35% xuống 10% bằng cách tích hợp đặt lịch + nhắc hẹn tự động qua Zalo Mini App.",
        "content": """<h2>Vấn Đề Cốt Lõi: No-Show</h2>
<p>Với chuỗi spa và nha khoa, <strong>mỗi ca no-show = doanh thu bị mất</strong>. Một phòng trị liệu có thể phục vụ 4–6 ca/ngày. Khi tỷ lệ no-show ở mức 35%, nghĩa là hơn 1/3 công suất bị lãng phí.</p>
<p>Khách hàng của CNV là chuỗi <strong>15 cơ sở</strong> spa và phòng khám nha khoa, với tổng 80+ kỹ thuật viên. Chi phí "khách không đến" ước tính 200–350 triệu đồng/tháng.</p>
<h2>Giải Pháp</h2>
<h3>Đặt lịch Online qua Zalo Mini App</h3>
<p>Khách đặt lịch trực tiếp trên Mini App — chọn dịch vụ, chọn cơ sở, chọn giờ, xác nhận. Không cần gọi điện. Không cần nhân viên xử lý thủ công. Toàn bộ lịch đồng bộ real-time về hệ thống quản lý trung tâm.</p>
<h3>Nhắc hẹn tự động 3 lớp</h3>
<ul>
<li><strong>T-24h:</strong> ZNS nhắc lịch hẹn ngày mai kèm thông tin cơ sở + bản đồ</li>
<li><strong>T-2h:</strong> ZNS nhắc lần 2 với nút "Xác nhận" hoặc "Đổi lịch"</li>
<li><strong>Sau dịch vụ:</strong> Tự động gửi form đánh giá + đề xuất lịch tiếp theo</li>
</ul>
<h3>Chính sách đặt cọc tích điểm</h3>
<p>Khách đặt lịch qua Mini App được tặng 50 điểm. Nếu hủy dưới 2 giờ → mất điểm. Cơ chế này tạo "cam kết mềm" mà không gây phản ứng tiêu cực.</p>
<h2>Kết Quả</h2>
<ul>
<li>Tỷ lệ no-show giảm từ <strong>35% xuống 10%</strong> — giảm 70% tuyệt đối</li>
<li>Công suất phòng máy tăng <strong>2.4 lần</strong></li>
<li>Nhân viên tiếp tân tiết kiệm trung bình <strong>3 giờ/ngày</strong> không phải gọi xác nhận thủ công</li>
<li>NPS (điểm hài lòng khách hàng) tăng 18 điểm nhờ trải nghiệm đặt lịch mượt mà hơn</li>
</ul>"""
    },
    {
        "title": "FMCG & Sản Xuất — Xây Hệ Thống Nhà Phân Phối Trên Zalo Mini App",
        "slug": "fmcg-manufacturing",
        "industry": "FMCG",
        "post_type": "case_study",
        "status": "published",
        "focus_keyword": "zalo mini app npp nhà phân phối fmcg",
        "seo_title": "Case Study FMCG: Xây Hệ Thống Nhà Phân Phối B2B Trên Zalo Mini App",
        "seo_description": "Doanh nghiệp sản xuất FMCG số hóa 650 nhà phân phối qua Zalo Mini App — đặt hàng, xem chiết khấu, tra cứu tồn kho real-time. Giảm 40% thời gian xử lý đơn.",
        "word_count": 560,
        "kpi_data": '[{"value":"650","label":"NPP số hóa","color":"","dir":"up"},{"value":"40%","label":"Giảm thời gian xử lý đơn","color":"green","dir":"down"},{"value":"0 app","label":"Không cần tải thêm app","color":"gold","dir":""},{"value":"98%","label":"NPP dùng hàng ngày","color":"","dir":"up"}]',
        "excerpt": "Doanh nghiệp FMCG số hóa toàn bộ 650 nhà phân phối bằng Zalo Mini App — đặt hàng, chiết khấu, tồn kho real-time — mà không cần NPP tải thêm bất kỳ app nào.",
        "content": """<h2>Thách Thức B2B: 650 NPP, 0 Dữ Liệu Tập Trung</h2>
<p>Khách hàng là doanh nghiệp sản xuất hàng tiêu dùng với <strong>650 nhà phân phối (NPP)</strong> trên toàn quốc. Trước khi triển khai, quy trình đặt hàng hoàn toàn thủ công:</p>
<ul>
<li>NPP gọi điện hoặc nhắn tin Zalo cho nhân viên kinh doanh → ghi sổ → báo về kho</li>
<li>Không có cổng tra cứu tồn kho real-time → NPP thường đặt nhầm mã hàng hoặc thiếu hàng</li>
<li>Chính sách chiết khấu theo từng tier NPP không minh bạch → hay phát sinh khiếu nại</li>
</ul>
<h2>Giải Pháp: B2B Portal trên Zalo Mini App</h2>
<h3>Không cần tải app — chỉ cần Zalo</h3>
<p>Đây là insight quan trọng nhất: <strong>98% NPP đã có Zalo</strong>. Thay vì bắt họ tải thêm app B2B riêng (thường thất bại do tỷ lệ adopt thấp), CNV xây portal đặt hàng ngay trên Zalo Mini App.</p>
<h3>Tính năng core của B2B Mini App</h3>
<ul>
<li>Danh mục sản phẩm + giá chiết khấu theo tier NPP (tự động hiển thị đúng giá của từng NPP)</li>
<li>Tra cứu tồn kho real-time từ hệ thống ERP</li>
<li>Đặt hàng → xác nhận → theo dõi trạng thái giao hàng</li>
<li>Lịch sử đơn hàng 12 tháng + xuất Excel</li>
<li>Thông báo khi có hàng mới hoặc chương trình khuyến mãi theo tier</li>
</ul>
<h2>Kết Quả Sau 5 Tháng</h2>
<ul>
<li><strong>650/650 NPP</strong> đã kích hoạt tài khoản trên Mini App (tỷ lệ adopt 100%)</li>
<li>Thời gian xử lý đơn hàng giảm <strong>40%</strong> — từ 4 giờ xuống còn 2.4 giờ/đơn</li>
<li>Nhân viên kinh doanh tiết kiệm <strong>2.5 giờ/ngày</strong> xử lý đơn thủ công → dành thêm thời gian phát triển NPP mới</li>
<li><strong>98%</strong> NPP dùng Mini App hàng ngày để tra cứu và đặt hàng</li>
</ul>
<h2>Bài Học</h2>
<p>B2B số hóa không phải về công nghệ — mà về <strong>friction reduction</strong>. Khi NPP có thể đặt hàng, tra tồn kho và xem chiết khấu ngay trên Zalo mà không cần học tool mới, tỷ lệ adopt tự nhiên đạt gần 100%.</p>"""
    },
    {
        "title": "Enterprise & Telco — CDP Hợp Nhất 2 Triệu Hồ Sơ Khách Hàng",
        "slug": "enterprise-telco",
        "industry": "Enterprise",
        "post_type": "case_study",
        "status": "published",
        "focus_keyword": "cdp hợp nhất dữ liệu khách hàng enterprise",
        "seo_title": "Case Study Enterprise: CDP Hợp Nhất 2 Triệu Hồ Sơ Khách Hàng — Tăng 28% Doanh Thu Cross-sell",
        "seo_description": "Tập đoàn Telco hợp nhất 2 triệu hồ sơ từ 7 nguồn dữ liệu khác nhau vào CDP — tăng 28% doanh thu từ cross-sell và giảm 55% chi phí acquisition.",
        "word_count": 590,
        "kpi_data": '[{"value":"2M","label":"Hồ sơ khách hàng hợp nhất","color":"","dir":"up"},{"value":"28%","label":"Tăng doanh thu cross-sell","color":"green","dir":"up"},{"value":"55%","label":"Giảm chi phí acquisition","color":"","dir":"down"},{"value":"7","label":"Nguồn dữ liệu tích hợp","color":"gold","dir":""}]',
        "excerpt": "Tập đoàn viễn thông hợp nhất 2 triệu hồ sơ khách hàng từ 7 nguồn dữ liệu rời rạc vào một CDP — kết quả tăng 28% doanh thu cross-sell và giảm 55% chi phí tìm kiếm khách mới.",
        "content": """<h2>Bài Toán Data Silos</h2>
<p>Khách hàng là một tập đoàn viễn thông lớn với <strong>2 triệu khách hàng đang hoạt động</strong>. Dữ liệu khách hàng nằm rải rác ở 7 hệ thống khác nhau:</p>
<ul>
<li>CRM cũ (Oracle Siebel) — thông tin hợp đồng</li>
<li>Billing system — lịch sử thanh toán</li>
<li>App mobile — hành vi sử dụng dữ liệu</li>
<li>Call center — lịch sử khiếu nại</li>
<li>Zalo OA — tương tác nội dung</li>
<li>Website — hành vi browse dịch vụ</li>
<li>POS cửa hàng — giao dịch mua gói trực tiếp</li>
</ul>
<p>Hậu quả: không ai trong tổ chức có cái nhìn đầy đủ về một khách hàng. Marketing chạy campaign dựa trên segment thô. Cross-sell "mù" — không biết khách nào đang cần gì.</p>
<h2>Giải Pháp CNV CDP</h2>
<h3>Identity Resolution — 7 nguồn, 1 hồ sơ</h3>
<p>CNV CDP tích hợp cả 7 nguồn dữ liệu qua API connector. Thuật toán identity resolution khớp dữ liệu theo SĐT, email, device ID, cookie — tạo ra <strong>Single Customer View</strong> cho từng khách hàng.</p>
<h3>Segmentation thông minh theo hành vi</h3>
<p>Với CDP, đội marketing có thể tạo segment như: "Khách dùng gói cơ bản, đã truy cập trang gói Pro 3+ lần trong 30 ngày, chưa có khiếu nại nào — tiềm năng upsell cao". Segment này trước đây không thể xây dựng vì data nằm ở 3 hệ thống khác nhau.</p>
<h3>Zalo OA — Kênh activation</h3>
<p>Sau khi có segment chính xác, chiến dịch cross-sell và upsell được kích hoạt qua Zalo OA với ZNS cá nhân hóa theo từng nhóm khách hàng.</p>
<h2>Kết Quả</h2>
<ul>
<li><strong>2 triệu hồ sơ</strong> được hợp nhất thành công từ 7 nguồn (trong 3 tháng triển khai)</li>
<li>Doanh thu từ cross-sell/upsell tăng <strong>28%</strong> trong quý đầu sau khi CDP live</li>
<li>Chi phí acquisition khách mới giảm <strong>55%</strong> nhờ tái kích hoạt khách cũ chính xác hơn</li>
<li>Thời gian tạo một campaign từ 2 tuần xuống còn <strong>2 ngày</strong></li>
</ul>
<h2>Takeaway</h2>
<p>Data không có giá trị khi nằm trong silos. <strong>CDP biến data rời rạc thành intelligence có thể hành động được</strong>. Với enterprise, đây không phải là dự án IT — đây là dự án doanh thu.</p>"""
    },
]


@app.route('/admin/seed-case-studies')
@require_admin
def seed_case_studies():
    conn = get_db()
    inserted, skipped = 0, 0
    now = datetime.now().isoformat()
    for p in _SEED_CASE_STUDIES:
        existing = conn.execute("SELECT id FROM posts WHERE slug=?", (p['slug'],)).fetchone()
        if existing:
            skipped += 1
            continue
        conn.execute("""INSERT INTO posts
            (title,slug,content,excerpt,industry,status,post_type,kpi_data,
             focus_keyword,seo_title,seo_description,word_count,published_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (p['title'], p['slug'], p['content'], p.get('excerpt',''),
             p['industry'], p['status'], p['post_type'], p.get('kpi_data','[]'),
             p['focus_keyword'], p['seo_title'], p['seo_description'],
             p['word_count'], now))
        inserted += 1
    conn.commit()
    conn.close()
    return f"""<html><body style="font-family:sans-serif;padding:40px;background:#f0fdf4">
    <h2>✅ Seed Case Studies hoàn tất</h2>
    <p>Đã thêm: <strong>{inserted} case study</strong> | Bỏ qua (đã có): <strong>{skipped}</strong></p>
    <p>Các case study đã được publish tự động và có thể xem tại:</p>
    <ul style="margin:12px 0 0 20px;line-height:2">
      <li><a href="/case-study/chuoi-thoi-trang-retail">/case-study/chuoi-thoi-trang-retail</a></li>
      <li><a href="/case-study/chuoi-fnb-da-chi-nhanh">/case-study/chuoi-fnb-da-chi-nhanh</a></li>
      <li><a href="/case-study/chuoi-spa-nha-khoa">/case-study/chuoi-spa-nha-khoa</a></li>
      <li><a href="/case-study/fmcg-manufacturing">/case-study/fmcg-manufacturing</a></li>
      <li><a href="/case-study/enterprise-telco">/case-study/enterprise-telco</a></li>
    </ul>
    <a href="/admin" style="display:inline-block;margin-top:20px;padding:10px 20px;background:#0d1b3e;color:#fff;border-radius:8px;text-decoration:none">← Về Admin Dashboard</a>
    </body></html>"""


# ──────────────────────────────────────────
# AI SALES AGENT — nhật ký công khai + hàng chờ duyệt
# Agent chạy trên máy local, gọi API bằng header X-Agent-Token (env AGENT_TOKEN).
# Admin đăng nhập cũng gọi được các API này.
# ──────────────────────────────────────────

# Bỏ dấu cách/dấu nháy thừa khi dán giá trị vào Railway Variables
AGENT_TOKEN = os.environ.get('AGENT_TOKEN', '').strip().strip('"\'').strip()

_AGENT_TABLES = {
    'agent_tasks': "title TEXT NOT NULL, detail TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 50, "
                   "result TEXT, created_at TEXT, started_at TEXT, done_at TEXT, assignee TEXT, created_by TEXT",
    'agent_runs': "desk TEXT NOT NULL, status TEXT DEFAULT 'running', note TEXT, started_at TEXT, ended_at TEXT, "
                  "tokens_in INTEGER DEFAULT 0, tokens_out INTEGER DEFAULT 0",
    'agent_chats': "desk TEXT NOT NULL, title TEXT NOT NULL, status TEXT DEFAULT 'queued', session_id TEXT, task_id INTEGER, "
                   "tokens_in INTEGER DEFAULT 0, tokens_out INTEGER DEFAULT 0, created_at TEXT, updated_at TEXT",
    'agent_chat_messages': "chat_id INTEGER NOT NULL, role TEXT NOT NULL, text TEXT, file_id INTEGER, handled INTEGER DEFAULT 1, created_at TEXT",
    'agent_chat_files': "chat_id INTEGER NOT NULL, version INTEGER NOT NULL, kind TEXT, name TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT",
    'agent_log': "day TEXT, kind TEXT DEFAULT 'work', text TEXT NOT NULL, public INTEGER DEFAULT 1, created_at TEXT",
    'agent_ledger': "kind TEXT NOT NULL, amount INTEGER NOT NULL, note TEXT, verified INTEGER DEFAULT 0, created_at TEXT",
    'agent_approvals': "kind TEXT DEFAULT 'message', channel TEXT, target_name TEXT, target_url TEXT, "
                       "content TEXT NOT NULL, context TEXT, status TEXT DEFAULT 'pending', admin_note TEXT, "
                       "created_at TEXT, decided_at TEXT, sent_at TEXT",
    'agent_suggestions': "name TEXT, content TEXT NOT NULL, status TEXT DEFAULT 'new', reply TEXT, "
                         "created_at TEXT, replied_at TEXT",
    'agent_kv': "k TEXT UNIQUE NOT NULL, v TEXT",
    # Thanh toán tự động (SePay): đơn hàng + log mọi giao dịch webhook gửi về
    'pay_orders': "code TEXT UNIQUE NOT NULL, token TEXT UNIQUE NOT NULL, product TEXT NOT NULL, amount INTEGER NOT NULL, "
                  "audit_lead_id INTEGER, name TEXT, phone TEXT, company TEXT, status TEXT DEFAULT 'pending', "
                  "paid_amount INTEGER, sepay_id TEXT, client_key TEXT, created_at TEXT, claimed_at TEXT, paid_at TEXT",
    'pay_events': "sepay_id TEXT UNIQUE, amount INTEGER, content TEXT, order_code TEXT, result TEXT, payload TEXT, created_at TEXT",
}

# Các loại tiền trong sổ: sale = bán hàng thật, other_income = thu khác, spend = chi tiền mặt, ai_cost = chi phí AI quy đổi
_LEDGER_KINDS = ('sale', 'other_income', 'spend', 'ai_cost')
_TASK_STATUS = ('todo', 'doing', 'done', 'dropped')
_APPROVAL_STATUS = ('pending', 'approved', 'rejected', 'sent', 'failed')
_SUGGESTION_STATUS = ('new', 'doing', 'considering', 'done', 'rejected')

_AGENT_DEFAULT_KV = {
    'start_date': None,  # gán ngày khởi tạo đầu tiên
    'agent_name': 'Trợ lý AI của Cường',
    'run_every_hours': '4',
    'ai_monthly_cost_vnd': '',  # phí gói Claude/tháng (VNĐ) — agent chia 30 để ghi chi phí AI mỗi ngày
    'next_run': '',
    'status_line': 'Đang chuẩn bị lượt chạy đầu tiên',
    'products': json.dumps([
        {'name': 'Kiểm tra sức khoẻ Zalo OA', 'price': 'Miễn phí', 'url': '/audit', 'status': 'Đang chạy'},
        {'name': 'Báo cáo Audit chi tiết — nhận ngay sau khi thanh toán', 'price': '299.000đ', 'url': '/audit-report', 'status': 'Đang bán', 'pay': 'report'},
        {'name': 'Audit Pro — chuyên gia soi OA + lộ trình 90 ngày', 'price': '3.000.000đ', 'url': '/audit', 'status': 'Đang bán', 'pay': 'audit_pro'},
        {'name': 'Khởi tạo Zalo OA — setup chiến lược, bàn giao trong 10 ngày', 'price': '2.000.000đ', 'url': '/#services', 'status': 'Đang bán', 'pay': 'oa_setup', 'emo': '📣'},
        {'name': 'Zalo Mini App / CNV CDP — tư vấn triển khai', 'price': 'Theo báo giá', 'url': '/', 'status': 'Anh Cường chốt trực tiếp', 'emo': '📱'},
    ], ensure_ascii=False),
}


def _vn_now():
    return datetime.utcnow() + timedelta(hours=7)

def _vn_iso():
    return _vn_now().strftime('%Y-%m-%dT%H:%M:%S+07:00')


def _init_agent_tables(conn):
    id_col = 'id SERIAL PRIMARY KEY' if PG_MODE else 'id INTEGER PRIMARY KEY AUTOINCREMENT'
    for name, cols in _AGENT_TABLES.items():
        try:
            conn.execute(f"CREATE TABLE IF NOT EXISTS {name} ({id_col}, {cols})")
            conn.commit()
        except Exception:
            conn.rollback()
    for table, col in (('agent_tasks', 'assignee TEXT'), ('agent_tasks', 'created_by TEXT'),
                       ('agent_runs', 'tokens_in INTEGER DEFAULT 0'), ('agent_runs', 'tokens_out INTEGER DEFAULT 0')):
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col}")
            conn.commit()
        except Exception:
            conn.rollback()
    for k, v in _AGENT_DEFAULT_KV.items():
        try:
            if not conn.execute("SELECT id FROM agent_kv WHERE k=?", (k,)).fetchone():
                if k == 'start_date':
                    v = _vn_now().strftime('%Y-%m-%d')
                conn.execute("INSERT INTO agent_kv (k, v) VALUES (?,?)", (k, v))
                conn.commit()
        except Exception:
            conn.rollback()


def require_agent(f):
    """Agent (X-Agent-Token) hoặc admin đã đăng nhập."""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('X-Agent-Token', '').strip()
        if AGENT_TOKEN and token and token == AGENT_TOKEN:
            return f(*args, **kwargs)
        if session.get('admin_logged_in') and session.get('user_role') in ('admin', None):
            return f(*args, **kwargs)
        return jsonify({'error': 'Unauthorized'}), 401
    return decorated


def _rows(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]

def _kv_all(conn):
    return {r['k']: r['v'] for r in _rows(conn, "SELECT k, v FROM agent_kv")}

def _ledger_totals(conn):
    """Tiền thu chỉ tính dòng đã xác minh (tiền về tài khoản thật); chi phí tính hết."""
    totals = {k: 0 for k in _LEDGER_KINDS}
    totals['unverified_income'] = 0
    for r in _rows(conn, "SELECT kind, verified, SUM(amount) AS total FROM agent_ledger GROUP BY kind, verified"):
        amount = int(r['total'] or 0)
        if r['kind'] in ('sale', 'other_income') and not r['verified']:
            totals['unverified_income'] += amount
        elif r['kind'] in totals:
            totals[r['kind']] += amount
    return totals


@app.route('/ai-nhat-ky')
def agent_diary_page():
    return send_from_directory('.', 'ai-nhat-ky.html')


@app.route('/api/agent/public', methods=['GET'])
def agent_public():
    """Dữ liệu cho trang nhật ký công khai — không trả hàng chờ duyệt, không trả log riêng tư."""
    conn = get_db()
    try:
        kv = _kv_all(conn)
        try:
            start = datetime.strptime(kv.get('start_date') or '', '%Y-%m-%d')
            day_no = (_vn_now().date() - start.date()).days + 1
        except ValueError:
            day_no = 1
        try:
            products = json.loads(kv.get('products') or '[]')
        except ValueError:
            products = []
        data = {
            'agent_name': kv.get('agent_name'),
            'start_date': kv.get('start_date'),
            'day_no': day_no,
            'run_every_hours': kv.get('run_every_hours'),
            'next_run': kv.get('next_run'),
            'status_line': kv.get('status_line'),
            'products': products,
            'money': _ledger_totals(conn),
            'tasks_doing': _rows(conn, "SELECT id, title, started_at FROM agent_tasks WHERE status='doing' ORDER BY priority DESC, id"),
            'tasks_todo': _rows(conn, "SELECT id, title FROM agent_tasks WHERE status='todo' ORDER BY priority DESC, id LIMIT 20"),
            'tasks_done': _rows(conn, "SELECT id, title, result, done_at FROM agent_tasks WHERE status='done' ORDER BY done_at DESC LIMIT 10"),
            'log': _rows(conn, "SELECT id, day, kind, text, created_at FROM agent_log WHERE public=1 ORDER BY id DESC LIMIT 300"),
            'suggestions': _rows(conn, "SELECT id, name, content, status, reply, replied_at FROM agent_suggestions "
                                       "WHERE status <> 'new' ORDER BY replied_at DESC LIMIT 100"),
            'suggestions_waiting': conn.execute("SELECT COUNT(*) FROM agent_suggestions WHERE status='new'").fetchone()[0],
        }
    finally:
        conn.close()
    return jsonify(data)


@app.route('/api/agent/suggestions', methods=['POST'])
def agent_suggest():
    """Người xem gửi gợi ý (công khai)."""
    d = request.json or {}
    content = (d.get('content') or '').strip()[:1000]
    name = (d.get('name') or '').strip()[:60]
    if len(content) < 5:
        return jsonify({'error': 'Gợi ý quá ngắn'}), 400
    conn = get_db()
    try:
        conn.execute("INSERT INTO agent_suggestions (name, content, status, created_at) VALUES (?,?,?,?)",
                     (name, content, 'new', _vn_iso()))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True}), 201


@app.route('/api/agent/state', methods=['GET'])
@require_agent
def agent_state():
    """Toàn bộ trạng thái cho agent đọc đầu mỗi lượt (kể cả phễu lead của web)."""
    conn = get_db()
    try:
        since = (_vn_now() - timedelta(days=7)).strftime('%Y-%m-%d')
        data = {
            'now': _vn_iso(),
            'kv': _kv_all(conn),
            'money': _ledger_totals(conn),
            'tasks': _rows(conn, "SELECT * FROM agent_tasks WHERE status IN ('todo','doing') ORDER BY priority DESC, id"),
            'tasks_recent_done': _rows(conn, "SELECT * FROM agent_tasks WHERE status IN ('done','dropped') ORDER BY id DESC LIMIT 15"),
            'approvals': _rows(conn, "SELECT * FROM agent_approvals WHERE status IN ('pending','approved','failed') ORDER BY id"),
            'suggestions_new': _rows(conn, "SELECT * FROM agent_suggestions WHERE status='new' ORDER BY id"),
            'log_recent': _rows(conn, "SELECT * FROM agent_log ORDER BY id DESC LIMIT 40"),
            'funnel_7d': {
                'audit_leads': conn.execute("SELECT COUNT(*) FROM audit_leads WHERE CAST(created_at AS TEXT) >= ?", (since,)).fetchone()[0],
                'audit_pro': conn.execute("SELECT COUNT(*) FROM audit_leads WHERE CAST(created_at AS TEXT) >= ? AND note IN ('audit_pro_3tr','audit_pro_paid_confirm')", (since,)).fetchone()[0],
                'leads': conn.execute("SELECT COUNT(*) FROM leads WHERE CAST(created_at AS TEXT) >= ?", (since,)).fetchone()[0],
            },
        }
    finally:
        conn.close()
    return jsonify(data)


@app.route('/api/agent/leads', methods=['GET'])
@require_agent
def agent_leads():
    """Lead mới từ web để agent soạn tin chăm sóc (chỉ đọc)."""
    conn = get_db()
    try:
        data = {
            'audit_leads': _rows(conn, "SELECT id, name, phone, company, industry_label, branches, score, note, status, notes, created_at "
                                       "FROM audit_leads ORDER BY id DESC LIMIT 50"),
            'leads': _rows(conn, "SELECT id, name, phone, industry, source, status, notes, created_at FROM leads ORDER BY id DESC LIMIT 50"),
        }
    finally:
        conn.close()
    return jsonify(data)


@app.route('/api/agent/log', methods=['POST'])
@require_agent
def agent_add_log():
    d = request.json or {}
    text = (d.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'Thiếu text'}), 400
    conn = get_db()
    try:
        cur = conn.execute("INSERT INTO agent_log (day, kind, text, public, created_at) VALUES (?,?,?,?,?)",
                           (_vn_now().strftime('%Y-%m-%d'), d.get('kind') or 'work', text,
                            0 if d.get('public') is False else 1, _vn_iso()))
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()
    return jsonify({'ok': True, 'id': new_id}), 201


@app.route('/api/agent/tasks', methods=['POST'])
@require_agent
def agent_add_task():
    d = request.json or {}
    title = (d.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'Thiếu title'}), 400
    conn = get_db()
    try:
        cur = conn.execute("INSERT INTO agent_tasks (title, detail, status, priority, created_at) VALUES (?,?,?,?,?)",
                           (title, d.get('detail') or '', 'todo', int(d.get('priority') or 50), _vn_iso()))
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()
    return jsonify({'ok': True, 'id': new_id}), 201


@app.route('/api/agent/tasks/<int:task_id>', methods=['PUT'])
@require_agent
def agent_update_task(task_id):
    d = request.json or {}
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM agent_tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Not found'}), 404
        t = dict(row)
        status = d.get('status', t['status'])
        if status not in _TASK_STATUS:
            return jsonify({'error': 'status không hợp lệ'}), 400
        started_at = t['started_at'] or (_vn_iso() if status == 'doing' else None)
        done_at = _vn_iso() if status in ('done', 'dropped') and t['status'] not in ('done', 'dropped') else t['done_at']
        conn.execute("UPDATE agent_tasks SET title=?, detail=?, status=?, priority=?, result=?, started_at=?, done_at=? WHERE id=?",
                     (d.get('title', t['title']), d.get('detail', t['detail']), status,
                      int(d.get('priority', t['priority']) or 50), d.get('result', t['result']),
                      started_at, done_at, task_id))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/agent/ledger', methods=['GET'])
@require_agent
def agent_get_ledger():
    conn = get_db()
    try:
        rows = _rows(conn, "SELECT * FROM agent_ledger ORDER BY id DESC LIMIT 200")
    finally:
        conn.close()
    return jsonify(rows)


@app.route('/api/agent/ledger', methods=['POST'])
@require_agent
def agent_add_ledger():
    d = request.json or {}
    kind = d.get('kind')
    try:
        amount = int(d.get('amount'))
    except (TypeError, ValueError):
        return jsonify({'error': 'amount phải là số nguyên (VNĐ)'}), 400
    if kind not in _LEDGER_KINDS:
        return jsonify({'error': f'kind phải là một trong {_LEDGER_KINDS}'}), 400
    # Chỉ admin mới được ghi tiền bán hàng đã xác minh; agent ghi thì verified=0 chờ anh Cường xác nhận
    verified = 1 if (session.get('admin_logged_in') and d.get('verified')) else 0
    conn = get_db()
    try:
        cur = conn.execute("INSERT INTO agent_ledger (kind, amount, note, verified, created_at) VALUES (?,?,?,?,?)",
                           (kind, amount, d.get('note') or '', verified, _vn_iso()))
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()
    return jsonify({'ok': True, 'id': new_id}), 201


@app.route('/api/agent/ledger/<int:entry_id>', methods=['PUT'])
@require_admin
def agent_verify_ledger(entry_id):
    d = request.json or {}
    conn = get_db()
    try:
        conn.execute("UPDATE agent_ledger SET verified=? WHERE id=?", (1 if d.get('verified') else 0, entry_id))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/agent/approvals', methods=['GET'])
@require_agent
def agent_list_approvals():
    status = request.args.get('status')
    conn = get_db()
    try:
        if status:
            rows = _rows(conn, "SELECT * FROM agent_approvals WHERE status=? ORDER BY id DESC LIMIT 200", (status,))
        else:
            rows = _rows(conn, "SELECT * FROM agent_approvals ORDER BY id DESC LIMIT 200")
    finally:
        conn.close()
    return jsonify(rows)


@app.route('/api/agent/approvals', methods=['POST'])
@require_agent
def agent_add_approval():
    d = request.json or {}
    content = (d.get('content') or '').strip()
    if not content:
        return jsonify({'error': 'Thiếu content'}), 400
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO agent_approvals (kind, channel, target_name, target_url, content, context, status, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (d.get('kind') or 'message', d.get('channel') or '', d.get('target_name') or '',
             d.get('target_url') or '', content, d.get('context') or '', 'pending', _vn_iso()))
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()
    _tg.notify_new_approval(new_id)
    return jsonify({'ok': True, 'id': new_id}), 201


@app.route('/api/agent/approvals/<int:item_id>', methods=['PUT'])
@require_agent
def agent_update_approval(item_id):
    """Admin: pending → approved/rejected (được sửa content). Agent: approved → sent/failed."""
    d = request.json or {}
    status = d.get('status')
    if status not in _APPROVAL_STATUS:
        return jsonify({'error': 'status không hợp lệ'}), 400
    is_admin = bool(session.get('admin_logged_in'))
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM agent_approvals WHERE id=?", (item_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Not found'}), 404
        a = dict(row)
        if status in ('approved', 'rejected', 'pending') and not is_admin:
            return jsonify({'error': 'Chỉ anh Cường mới duyệt được'}), 403
        if status in ('sent', 'failed') and a['status'] != 'approved':
            return jsonify({'error': 'Chỉ gửi được việc đã duyệt'}), 409
        content = d.get('content', a['content']) if is_admin else a['content']
        decided_at = _vn_iso() if status in ('approved', 'rejected') else a['decided_at']
        sent_at = _vn_iso() if status == 'sent' else a['sent_at']
        conn.execute("UPDATE agent_approvals SET status=?, content=?, admin_note=?, decided_at=?, sent_at=? WHERE id=?",
                     (status, content, d.get('admin_note', a['admin_note']), decided_at, sent_at, item_id))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/agent/suggestions/<int:sid>', methods=['PUT'])
@require_agent
def agent_reply_suggestion(sid):
    d = request.json or {}
    status = d.get('status')
    if status not in _SUGGESTION_STATUS:
        return jsonify({'error': 'status không hợp lệ'}), 400
    conn = get_db()
    try:
        conn.execute("UPDATE agent_suggestions SET status=?, reply=?, replied_at=? WHERE id=?",
                     (status, d.get('reply') or '', _vn_iso(), sid))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/agent/kv', methods=['PUT'])
@require_agent
def agent_set_kv():
    d = request.json or {}
    conn = get_db()
    try:
        for k, v in d.items():
            v = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            if conn.execute("SELECT id FROM agent_kv WHERE k=?", (k,)).fetchone():
                conn.execute("UPDATE agent_kv SET v=? WHERE k=?", (v, k))
            else:
                conn.execute("INSERT INTO agent_kv (k, v) VALUES (?,?)", (k, v))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/agent/<table>/<int:item_id>', methods=['DELETE'])
@require_admin
def agent_delete_item(table, item_id):
    allowed = {'tasks': 'agent_tasks', 'log': 'agent_log', 'ledger': 'agent_ledger',
               'approvals': 'agent_approvals', 'suggestions': 'agent_suggestions'}
    if table not in allowed:
        return jsonify({'error': 'Not found'}), 404
    conn = get_db()
    try:
        conn.execute(f"DELETE FROM {allowed[table]} WHERE id=?", (item_id,))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


# ──────────────────────────────────────────
# THANH TOÁN TỰ ĐỘNG — VietQR + webhook SePay
# Khách quét QR có nội dung = mã đơn (CNVxxxxxx). Tiền về tài khoản → SePay gọi
# /api/pay/sepay → đơn chuyển "paid", ghi sổ agent (đã xác nhận), mở khoá báo cáo.
# Chưa đặt SEPAY_API_KEY → chế độ xác nhận tay: khách bấm "đã chuyển khoản",
# anh Cường kiểm tra ngân hàng rồi bấm "Xác nhận tay" trong admin.
# ──────────────────────────────────────────

import secrets as _secrets

SEPAY_API_KEY = os.environ.get('SEPAY_API_KEY', '')
BANK_ID = os.environ.get('BANK_ID', 'TCB')
BANK_ACCOUNT = os.environ.get('BANK_ACCOUNT', '999591888888')
BANK_ACCOUNT_NAME = os.environ.get('BANK_ACCOUNT_NAME', 'NGUYEN VIET CUONG')

PAY_PRODUCTS = {
    'report': {'name': 'Báo cáo Audit Zalo OA chi tiết', 'amount': 299000, 'lead_note': 'audit_report_299k'},
    'audit_pro': {'name': 'Audit Zalo OA Chuyên Nghiệp', 'amount': 3000000, 'lead_note': 'audit_pro_3tr'},
    # Dịch vụ không cần làm bài kiểm tra trước: khách tự điền tên + SĐT + công ty
    'oa_setup': {'name': 'Khởi tạo Zalo OA', 'amount': 2000000, 'lead_note': '', 'needs_audit': False},
    'miniapp_plan': {'name': 'Tư vấn kế hoạch triển khai Mini App', 'amount': 5000000, 'lead_note': '', 'needs_audit': False},
    'care_5tr': {'name': 'Gói Vận hành Mini App Cơ bản 5 triệu/tháng', 'amount': 5000000, 'lead_note': '', 'needs_audit': False},
    'care_10tr': {'name': 'Gói Vận hành Mini App Nâng cao 10 triệu/tháng', 'amount': 10000000, 'lead_note': '', 'needs_audit': False},
}
_CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'  # bỏ O/0/I/1 cho khỏi gõ nhầm
_CODE_RE = re.compile(r'CNV[A-HJ-NP-Z2-9]{6}')


def _new_order_code(conn):
    while True:
        code = 'CNV' + ''.join(_secrets.choice(_CODE_ALPHABET) for _ in range(6))
        if not conn.execute("SELECT id FROM pay_orders WHERE code=?", (code,)).fetchone():
            return code


def _qr_url(amount, code):
    from urllib.parse import quote
    return (f"https://img.vietqr.io/image/{BANK_ID}-{BANK_ACCOUNT}-compact2.png"
            f"?amount={amount}&addInfo={code}&accountName={quote(BANK_ACCOUNT_NAME)}")


def _order_public(o):
    o = dict(o)
    p = PAY_PRODUCTS.get(o['product'], {})
    out = {'code': o['code'], 'token': o['token'], 'product': o['product'], 'product_name': p.get('name', o['product']),
           'amount': o['amount'], 'status': o['status'], 'paid_at': o['paid_at'], 'claimed_at': o.get('claimed_at'),
           'auto_confirm': bool(SEPAY_API_KEY),
           'qr_url': _qr_url(o['amount'], o['code']),
           'bank': {'bank_id': BANK_ID, 'account': BANK_ACCOUNT, 'name': BANK_ACCOUNT_NAME}}
    if o['status'] == 'paid' and o['audit_lead_id']:  # đơn dịch vụ không có báo cáo audit
        out['report_url'] = f"/audit-report?t={o['token']}"
    return out


@app.route('/api/pay/create', methods=['POST'])
def pay_create():
    """Tạo (hoặc dùng lại) đơn chờ thanh toán cho lead audit theo SĐT."""
    d = request.json or {}
    product = d.get('product')
    phone = (d.get('phone') or '').strip()
    client_key = (d.get('client_key') or '').strip()[:64]  # chuỗi ngẫu nhiên lưu ở trình duyệt người mua
    if product not in PAY_PRODUCTS:
        return jsonify({'error': 'Sản phẩm không hợp lệ'}), 400
    if not phone:
        return jsonify({'error': 'Thiếu SĐT'}), 400
    if not PAY_PRODUCTS[product].get('needs_audit', True):
        return _pay_create_service(product, phone, client_key, d)
    conn = get_db()
    try:
        lead = conn.execute("SELECT id, name, company FROM audit_leads WHERE phone=? ORDER BY id DESC LIMIT 1", (phone,)).fetchone()
        if not lead:
            return jsonify({'error': 'Chưa có kết quả audit cho SĐT này'}), 404
        # Chỉ dùng lại đơn đang chờ khi cùng trình duyệt (client_key) — ai biết SĐT cũng gọi được API này,
        # nên không được trả token đơn của người khác.
        if len(client_key) >= 16:
            existing = conn.execute(
                "SELECT * FROM pay_orders WHERE client_key=? AND product=? AND status='pending' AND audit_lead_id=? ORDER BY id DESC LIMIT 1",
                (client_key, product, lead['id'])).fetchone()
            if existing:
                return jsonify(_order_public(existing))
        amount = PAY_PRODUCTS[product]['amount']
        # Đã mua báo cáo 299k thì Audit Pro được trừ lại tiền báo cáo
        if product == 'audit_pro':
            paid_report = conn.execute("SELECT amount FROM pay_orders WHERE phone=? AND product='report' AND status='paid'",
                                       (phone,)).fetchone()
            if paid_report:
                amount -= int(paid_report['amount'])
        code, token = _new_order_code(conn), _secrets.token_urlsafe(16)
        conn.execute("INSERT INTO pay_orders (code, token, product, amount, audit_lead_id, name, phone, company, status, client_key, created_at) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (code, token, product, amount, lead['id'], lead['name'], phone, lead['company'], 'pending', client_key, _vn_iso()))
        conn.commit()
        row = conn.execute("SELECT * FROM pay_orders WHERE code=?", (code,)).fetchone()
    finally:
        conn.close()
    return jsonify(_order_public(row)), 201


def _pay_create_service(product, phone, client_key, d):
    """Đơn dịch vụ (vd Khởi tạo Zalo OA): không gắn lead audit, lưu thêm vào bảng leads để anh Cường gọi."""
    name = (d.get('name') or '').strip()[:80]
    company = (d.get('company') or '').strip()[:120]
    if not name or not company:
        return jsonify({'error': 'Thiếu tên hoặc tên doanh nghiệp'}), 400
    phone = phone.replace(' ', '').replace('.', '')
    if not re.fullmatch(r'(\+?84|0)\d{9,10}', phone):
        return jsonify({'error': 'Số điện thoại chưa đúng'}), 400
    p = PAY_PRODUCTS[product]
    conn = get_db()
    try:
        if len(client_key) >= 16:
            existing = conn.execute(
                "SELECT * FROM pay_orders WHERE client_key=? AND product=? AND phone=? AND status='pending' ORDER BY id DESC LIMIT 1",
                (client_key, product, phone)).fetchone()
            if existing:
                return jsonify(_order_public(existing))
        code, token = _new_order_code(conn), _secrets.token_urlsafe(16)
        conn.execute("INSERT INTO pay_orders (code, token, product, amount, audit_lead_id, name, phone, company, status, client_key, created_at) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (code, token, product, p['amount'], None, name, phone, company, 'pending', client_key, _vn_iso()))
        conn.execute("INSERT INTO leads (phone, name, source, notes, landing_page) VALUES (?,?,?,?,?)",
                     (phone, name, 'website', f"[Brand: {company}] Đặt {p['name']} · đơn {code}",
                      (d.get('landing_page') or '/ai-nhat-ky')[:100]))
        conn.commit()
        row = conn.execute("SELECT * FROM pay_orders WHERE code=?", (code,)).fetchone()
    finally:
        conn.close()
    return jsonify(_order_public(row)), 201


@app.route('/api/pay/status/<token>', methods=['GET'])
def pay_status(token):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM pay_orders WHERE token=?", (token,)).fetchone()
    finally:
        conn.close()
    if not row:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(_order_public(row))


@app.route('/api/pay/claim/<token>', methods=['POST'])
def pay_claim(token):
    """Khách bấm "Tôi đã chuyển khoản" → báo anh Cường đối soát (chế độ xác nhận tay)."""
    conn = get_db()
    try:
        o = conn.execute("SELECT * FROM pay_orders WHERE token=?", (token,)).fetchone()
        if not o:
            return jsonify({'error': 'Not found'}), 404
        if o['status'] == 'pending' and not o['claimed_at']:
            now = _vn_iso()
            p = PAY_PRODUCTS.get(o['product'], {'name': o['product']})
            conn.execute("UPDATE pay_orders SET claimed_at=? WHERE id=?", (now, o['id']))
            conn.execute("INSERT INTO agent_approvals (kind, channel, target_name, content, context, status, created_at) VALUES (?,?,?,?,?,?,?)",
                         ('other', 'bank', o['name'] or o['phone'],
                          f"ĐỐI SOÁT: khách báo đã chuyển {o['amount']:,}đ cho đơn {o['code']} ({p['name']}). ".replace(',', '.') +
                          "Kiểm tra tài khoản Techcombank → admin → Thanh toán → Xác nhận tay.",
                          f"{o['phone']} · {o['company'] or ''}" + (f" · lead #{o['audit_lead_id']}" if o['audit_lead_id'] else ''), 'pending', now))
            conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


def _mark_order_paid(conn, order, paid_amount, sepay_id, source):
    """Đơn đã nhận tiền: cập nhật đơn, lead, sổ tiền agent, nhật ký, bàn giao anh Cường."""
    o = dict(order)
    p = PAY_PRODUCTS.get(o['product'], {'name': o['product'], 'lead_note': ''})
    now = _vn_iso()
    money = f"{paid_amount:,}đ".replace(',', '.')
    conn.execute("UPDATE pay_orders SET status='paid', paid_amount=?, sepay_id=?, paid_at=? WHERE id=?",
                 (paid_amount, sepay_id, now, o['id']))
    if o['audit_lead_id']:
        if o['product'] == 'audit_pro':
            conn.execute("UPDATE audit_leads SET note=?, status='confirmed' WHERE id=?", (p['lead_note'], o['audit_lead_id']))
        else:  # không hạ cấp lead đã mua Audit Pro
            conn.execute("UPDATE audit_leads SET note=?, status='done' WHERE id=? AND COALESCE(note,'') NOT IN ('audit_pro_3tr','audit_pro_paid_confirm')",
                         (p['lead_note'], o['audit_lead_id']))
    conn.execute("INSERT INTO agent_ledger (kind, amount, note, verified, created_at) VALUES (?,?,?,?,?)",
                 ('sale', paid_amount, f"{p['name']} — đơn {o['code']} ({source})", 1, now))
    conn.execute("INSERT INTO agent_log (day, kind, text, public, created_at) VALUES (?,?,?,?,?)",
                 (_vn_now().strftime('%Y-%m-%d'), 'money',
                  f"Có 1 đơn {p['name']} {money}, tiền đã về tài khoản", 1, now))
    if o['product'] != 'report':  # dịch vụ làm tay → bàn giao anh Cường gọi khách
        todo = 'chốt lịch audit' if o['product'] == 'audit_pro' else 'bắt đầu dự án'
        conn.execute("INSERT INTO agent_approvals (kind, channel, target_name, content, context, status, created_at) VALUES (?,?,?,?,?,?,?)",
                     ('other', 'phone', o['name'] or o['phone'],
                      f"BÀN GIAO: khách đã thanh toán {p['name']} {money} — gọi {o['phone']} để {todo}.",
                      f"Đơn {o['code']} · {o['company'] or ''}" + (f" · lead #{o['audit_lead_id']}" if o['audit_lead_id'] else ''), 'pending', now))
    billing.on_paid(conn, o)  # gói Vận hành: tạo/lùi kỳ thu hằng tháng


@app.route('/api/pay/sepay', methods=['POST'])
def pay_sepay_webhook():
    """Webhook SePay — cấu hình Authorization: Apikey <SEPAY_API_KEY>."""
    if not SEPAY_API_KEY:
        return jsonify({'success': False, 'error': 'SEPAY_API_KEY chưa cấu hình'}), 503
    if request.headers.get('Authorization', '').strip() != f'Apikey {SEPAY_API_KEY}':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    d = request.json or {}
    if d.get('transferType') != 'in':
        return jsonify({'success': True})
    sepay_id = str(d.get('id') or '')
    try:
        amount = int(d.get('transferAmount') or 0)
    except (TypeError, ValueError):
        amount = 0
    text = f"{d.get('code') or ''} {d.get('content') or ''} {d.get('description') or ''}".upper().replace(' ', '').replace('-', '')
    m = _CODE_RE.search(text)
    code = m.group(0) if m else ''
    conn = get_db()
    try:
        if sepay_id and conn.execute("SELECT id FROM pay_events WHERE sepay_id=?", (sepay_id,)).fetchone():
            return jsonify({'success': True})  # SePay gửi lại — đã xử lý rồi
        result = 'no_code'
        if code:
            order = conn.execute("SELECT * FROM pay_orders WHERE code=?", (code,)).fetchone()
            if not order:
                result = 'unknown_code'
            elif order['status'] == 'paid':
                result = 'already_paid'
            elif amount < order['amount']:
                result = 'underpaid'
            else:
                _mark_order_paid(conn, order, amount, sepay_id, 'SePay')
                result = 'paid'
        conn.execute("INSERT INTO pay_events (sepay_id, amount, content, order_code, result, payload, created_at) VALUES (?,?,?,?,?,?,?)",
                     (sepay_id or None, amount, d.get('content') or '', code, result,
                      json.dumps(d, ensure_ascii=False)[:4000], _vn_iso()))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'success': True})


@app.route('/api/pay/orders', methods=['GET'])
@require_admin
def pay_list_orders():
    conn = get_db()
    try:
        data = {
            'orders': _rows(conn, "SELECT * FROM pay_orders ORDER BY id DESC LIMIT 200"),
            'events': _rows(conn, "SELECT id, sepay_id, amount, content, order_code, result, created_at FROM pay_events ORDER BY id DESC LIMIT 100"),
        }
    finally:
        conn.close()
    return jsonify(data)


@app.route('/api/pay/orders/<int:order_id>/mark-paid', methods=['POST'])
@require_admin
def pay_mark_paid(order_id):
    """Khách ghi sai nội dung CK → anh Cường kiểm tra ngân hàng rồi xác nhận tay."""
    conn = get_db()
    try:
        order = conn.execute("SELECT * FROM pay_orders WHERE id=?", (order_id,)).fetchone()
        if not order:
            return jsonify({'error': 'Not found'}), 404
        if order['status'] == 'paid':
            return jsonify({'ok': True})
        _mark_order_paid(conn, order, order['amount'], 'manual', 'xác nhận tay')
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/pay/orders/<int:order_id>/cancel', methods=['POST'])
@require_admin
def pay_cancel_order(order_id):
    """Huỷ đơn test / đơn khách bỏ ngang. Đơn đã nhận tiền thì không huỷ được."""
    conn = get_db()
    try:
        order = conn.execute("SELECT * FROM pay_orders WHERE id=?", (order_id,)).fetchone()
        if not order:
            return jsonify({'error': 'Not found'}), 404
        if order['status'] == 'paid':
            return jsonify({'error': 'Đơn đã nhận tiền, không huỷ được'}), 409
        conn.execute("UPDATE pay_orders SET status='cancelled' WHERE id=?", (order_id,))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'ok': True})


@app.route('/api/audit/report/<token>', methods=['GET'])
def audit_report_by_token(token):
    """Dữ liệu báo cáo chi tiết — chỉ trả khi đơn đã thanh toán."""
    conn = get_db()
    try:
        order = conn.execute("SELECT * FROM pay_orders WHERE token=?", (token,)).fetchone()
        if not order or order['status'] != 'paid':
            return jsonify({'error': 'Đơn chưa thanh toán'}), 402
        row = conn.execute("SELECT name, company, industry, industry_label, branches, score, answers, created_at "
                           "FROM audit_leads WHERE id=?", (order['audit_lead_id'],)).fetchone()
    finally:
        conn.close()
    if not row:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(row))


def _init_agent():
    conn = get_db()
    try:
        _init_agent_tables(conn)
    finally:
        conn.close()


# Khoi tao DB khi module load (cho gunicorn/Railway)
from agent_office import register_office
register_office(app, get_db, require_agent, require_admin, _vn_now, _vn_iso, _ledger_totals)
init_db()
from repository_posts import sync_repository_posts
_repository_post_sync = sync_repository_posts(get_db, app.root_path, pg_mode=PG_MODE)
_init_agent()

import telegram_bot as _tg
_tg.init(app, get_db, _vn_iso, require_agent=require_agent)

import billing
billing.init(app, get_db, _vn_now, _vn_iso, PAY_PRODUCTS, _new_order_code, _tg.notify_text, PG_MODE)  # thu phí hằng tháng gói Vận hành  # báo thẻ cần duyệt + nhận lệnh duyệt/giao việc qua Telegram (cần TELEGRAM_BOT_TOKEN)

def _start_zalo_tool():
    """Chạy cục bộ: bật luôn zalo-tool (Node, thư mục zalo-tool/) cùng web, để bật một cái là chạy cả hai.
    Bỏ qua trên Railway (có DATABASE_URL), khi ZALO_TOOL_AUTOSTART=0, hoặc khi tool đã chạy sẵn."""
    import shutil, socket, subprocess
    tool_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zalo-tool')
    if os.environ.get('ZALO_TOOL_AUTOSTART', '1') == '0' or DATABASE_URL or not os.path.isdir(tool_dir):
        return
    node = shutil.which('node')
    if not node:
        print("Zalo tool: Node.js not installed, not auto-started")
        return
    port = 3005
    try:
        for line in open(os.path.join(tool_dir, '.env'), encoding='utf-8'):
            if line.startswith('PORT='):
                port = int(line.split('=', 1)[1].strip() or port)
    except (OSError, ValueError):
        pass
    with socket.socket() as s:
        s.settimeout(0.5)
        if s.connect_ex(('127.0.0.1', port)) == 0:
            print(f"Zalo tool: already running at http://localhost:{port}")
            return
    os.makedirs(os.path.join(tool_dir, 'data'), exist_ok=True)
    # Cấu hình của tool nằm trong zalo-tool/.env: không để PORT/SECRET_KEY... của web đè lên (SECRET_KEY sai sẽ không giải mã được phiên Zalo)
    env = {k: v for k, v in os.environ.items() if k not in ('PORT', 'SECRET_KEY', 'APP_USER', 'APP_PASSWORD', 'DIRECT_DAILY_LIMIT')}
    log = open(os.path.join(tool_dir, 'data', 'server.log'), 'ab')
    flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0
    subprocess.Popen([node, '--env-file-if-exists=.env', '--disable-warning=ExperimentalWarning', 'src/server.js'],
                     cwd=tool_dir, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                     creationflags=flags, start_new_session=(os.name != 'nt'))
    print(f"Zalo tool: started at http://localhost:{port}")


def _start_office_runner():
    """Chạy cục bộ: bật luôn office_runner (cầu nối chat Văn phòng AI và Telegram với Claude trên máy này).
    Bỏ qua trên Railway, khi OFFICE_RUNNER_AUTOSTART=0, khi thiếu agent/.env, hoặc khi runner đã chạy (pid trong agent/private)."""
    import subprocess
    base = os.path.dirname(os.path.abspath(__file__))
    bat = os.path.join(base, 'agent', 'chay-office-runner.bat')
    if os.environ.get('OFFICE_RUNNER_AUTOSTART', '1') == '0' or DATABASE_URL or os.name != 'nt' \
            or not os.path.exists(bat) or not os.path.exists(os.path.join(base, 'agent', '.env')):
        return
    pid_file = os.path.join(base, 'agent', 'private', 'office-runner.pid')
    try:
        pid = int(open(pid_file).read().strip())
        out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True).stdout
        if str(pid) in out:
            print("Office runner: already running")
            return
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(pid_file), exist_ok=True)
    p = subprocess.Popen(['cmd', '/c', bat], cwd=os.path.join(base, 'agent'), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    open(pid_file, 'w').write(str(p.pid))
    print("Office runner: started")


if __name__ == '__main__':
    print("Public site: http://localhost:5000")
    print("Admin:       http://localhost:5000/admin")
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    if not debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':  # debug reloader chạy file 2 lần, chỉ bật tool 1 lần
        _start_zalo_tool()
        _start_office_runner()
    app.run(debug=debug, host='0.0.0.0', port=port)


