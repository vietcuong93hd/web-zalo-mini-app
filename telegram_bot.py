"""Cầu nối Telegram: báo thẻ cần duyệt và nhận lệnh duyệt / giao việc từ điện thoại anh Cường.

Chạy trong chính web (Railway): Telegram gọi webhook nên không cần máy cá nhân bật.
Biến môi trường:
  TELEGRAM_BOT_TOKEN  token bot (tạo ở @BotFather). Thiếu thì module không làm gì.
  TELEGRAM_CHAT_ID    chat được phép ra lệnh. Chat khác chỉ dùng được /id.
  PUBLIC_BASE_URL     mặc định https://www.zalominiapp.com (để đăng ký webhook)
Lệnh là cú pháp cố định, không đưa tin nhắn tự do cho AI.
"""
import hashlib, hmac, json, os, threading, urllib.request

_get_db = None
_vn_iso = None
_lock = threading.Lock()
_pending_ids = []
_timer = None

HELP = (
    "Lệnh:\n"
    "/cho — danh sách thẻ chờ duyệt\n"
    "/xem 12 — xem đủ nội dung thẻ\n"
    "/duyet 12 13 — duyệt thẻ\n"
    "/duyet_tat_ca — duyệt hết thẻ chờ (hỏi xác nhận)\n"
    "/bo 12 — bỏ thẻ\n"
    "/viec nội dung — giao việc cho agent (ưu tiên cao)\n"
    "/trangthai — tình hình hiện tại\n"
    "/dinhky — các gói thu phí hằng tháng; /dung 3 để dừng một gói\n"
    "/id — xem chat id của bạn\n\n"
    "Nhắn tin thường (không có /) để chat với agent Đề xuất Mini App."
)


def _token():
    return os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()


def _chat_id():
    return os.environ.get('TELEGRAM_CHAT_ID', '').strip()


def _secret():
    """Mã bí mật gắn với token, dùng làm secret_token của webhook (Telegram gửi lại trong header)."""
    return hmac.new(_token().encode(), b'zma-telegram-webhook', hashlib.sha256).hexdigest()[:48]


def _api(method, payload):
    req = urllib.request.Request(
        f'https://api.telegram.org/bot{_token()}/{method}',
        data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode('utf-8'))


def _send(chat_id, text):
    """Gửi tin; lỗi mạng không làm hỏng việc chính."""
    try:
        _api('sendMessage', {'chat_id': chat_id, 'text': text[:3900], 'disable_web_page_preview': True})
    except Exception as e:  # không ghi token vào log
        print('Telegram: gửi lỗi', type(e).__name__)


def _short(s, n=160):
    s = ' '.join((s or '').split())
    return s if len(s) <= n else s[:n - 1] + '…'


# ── Báo thẻ mới ──────────────────────────────────────────────

def notify_new_approval(approval_id):
    """Gọi sau khi tạo thẻ. Gộp thẻ đến trong 20 giây thành một tin để khỏi spam."""
    global _timer
    if not _token() or not _chat_id():
        return
    with _lock:
        _pending_ids.append(approval_id)
        if _timer is None:
            _timer = threading.Timer(20, _flush)
            _timer.daemon = True
            _timer.start()


def _flush():
    global _timer
    with _lock:
        ids, _pending_ids[:] = list(_pending_ids), []
        _timer = None
    if not ids:
        return
    conn = _get_db()
    try:
        rows = []
        for i in ids:
            r = conn.execute("SELECT id, kind, channel, target_name, content, status FROM agent_approvals WHERE id=?", (i,)).fetchone()
            if r:
                rows.append(dict(r))
    finally:
        conn.close()
    wait = [r for r in rows if r['status'] == 'pending']
    if not wait:
        return
    if len(wait) <= 3:
        for r in wait:
            icon = '🟠' if r['kind'] != 'other' else '📌'
            _send(_chat_id(), f"{icon} Thẻ #{r['id']} · {r['channel'] or r['kind']} → {r['target_name'] or '—'}\n\n{_short(r['content'], 700)}\n\n/duyet {r['id']}   /bo {r['id']}   /xem {r['id']}")
    else:
        lines = '\n'.join(f"#{r['id']} {r['target_name'] or '—'}: {_short(r['content'], 70)}" for r in wait[:8])
        more = f"\n… và {len(wait) - 8} thẻ nữa" if len(wait) > 8 else ''
        _send(_chat_id(), f"🟠 {len(wait)} thẻ mới chờ anh duyệt:\n{lines}{more}\n\n/cho để xem danh sách, /duyet_tat_ca để duyệt hết, hoặc mở admin để sửa từng thẻ.")


# ── Lệnh từ anh Cường ───────────────────────────────────────

def _ids(args):
    out = []
    for a in args:
        a = a.lstrip('#')
        if a.isdigit():
            out.append(int(a))
        elif a.count('-') == 1 and all(p.isdigit() for p in a.split('-')):  # khoảng: 87-136
            lo, hi = (int(p) for p in a.split('-'))
            if lo <= hi and hi - lo < 200:
                out.extend(range(lo, hi + 1))
    return out


def _decide(ids, status):
    conn = _get_db()
    done, skipped = [], []
    try:
        for i in ids:
            r = conn.execute("SELECT status FROM agent_approvals WHERE id=?", (i,)).fetchone()
            if not r or r['status'] != 'pending':
                skipped.append(i)
                continue
            conn.execute("UPDATE agent_approvals SET status=?, decided_at=?, admin_note=? WHERE id=? AND status='pending'",
                         (status, _vn_iso(), 'Qua Telegram', i))
            done.append(i)
        conn.commit()
    finally:
        conn.close()
    return done, skipped


def _pending_rows():
    conn = _get_db()
    try:
        return [dict(r) for r in conn.execute(
            "SELECT id, kind, channel, target_name, content FROM agent_approvals WHERE status='pending' ORDER BY id").fetchall()]
    finally:
        conn.close()


def handle_command(text):
    """Trả về nội dung trả lời cho một lệnh của anh Cường."""
    parts = (text or '').strip().split()
    if not parts:
        return HELP
    cmd = parts[0].split('@')[0].lower()
    args = parts[1:]

    if cmd in ('/start', '/help'):
        return HELP

    if cmd == '/cho':
        rows = _pending_rows()
        if not rows:
            return '✅ Không có thẻ nào chờ duyệt.'
        lines = [f"#{r['id']} {r['channel'] or r['kind']} → {r['target_name'] or '—'}: {_short(r['content'], 80)}" for r in rows[:15]]
        more = f"\n… và {len(rows) - 15} thẻ nữa (mở admin)" if len(rows) > 15 else ''
        return f"🟠 {len(rows)} thẻ chờ duyệt:\n" + '\n'.join(lines) + more

    if cmd == '/xem':
        ids = _ids(args)
        if not ids:
            return 'Cú pháp: /xem 12'
        conn = _get_db()
        try:
            r = conn.execute("SELECT * FROM agent_approvals WHERE id=?", (ids[0],)).fetchone()
        finally:
            conn.close()
        if not r:
            return f'Không có thẻ #{ids[0]}.'
        r = dict(r)
        return f"Thẻ #{r['id']} [{r['status']}] {r['channel'] or r['kind']} → {r['target_name'] or '—'}\n\n{r['content']}"

    if cmd in ('/duyet', '/bo'):
        ids = _ids(args)
        if not ids:
            return f'Cú pháp: {cmd} 12 13'
        done, skipped = _decide(ids, 'approved' if cmd == '/duyet' else 'rejected')
        verb = 'Đã duyệt' if cmd == '/duyet' else 'Đã bỏ'
        msg = f"✅ {verb}: " + ', '.join('#%d' % i for i in done) if done else 'Không thẻ nào được xử lý.'
        if skipped:
            msg += '\nBỏ qua (không có hoặc không còn chờ duyệt): ' + ', '.join('#%d' % i for i in skipped)
        return msg

    if cmd == '/duyet_tat_ca':
        n = len(_pending_rows())
        if not n:
            return '✅ Không có thẻ nào chờ duyệt.'
        return f"Đang có {n} thẻ chờ. Gõ /xac_nhan_duyet_tat_ca để duyệt hết (nên xem /cho trước)."

    if cmd == '/xac_nhan_duyet_tat_ca':
        ids = [r['id'] for r in _pending_rows()]
        done, _ = _decide(ids, 'approved')
        return f"✅ Đã duyệt {len(done)} thẻ — sẵn sàng gửi."

    if cmd == '/viec':
        title = ' '.join(args).strip()
        if not title:
            return 'Cú pháp: /viec tìm 10 chuỗi spa ở Hà Nội'
        conn = _get_db()
        try:
            cur = conn.execute(
                "INSERT INTO agent_tasks (title, detail, status, priority, created_at, created_by) VALUES (?,?,?,?,?,?)",
                (title[:200], 'Giao qua Telegram', 'todo', 90, _vn_iso(), 'admin'))
            conn.commit()
            tid = cur.lastrowid
        finally:
            conn.close()
        return f"📋 Đã giao việc #{tid}: {_short(title, 120)}\nAgent nhận ở lượt chạy tới."

    if cmd == '/dinhky':
        import billing
        return billing.list_text()

    if cmd == '/dung':
        import billing
        ids = _ids(args)
        if not ids:
            return 'Cú pháp: /dung 3 (số gói xem ở /dinhky)'
        return f'⏹ Đã dừng thu gói #{ids[0]}.' if billing.stop(ids[0]) else f'Không có gói #{ids[0]}.'

    if cmd == '/trangthai':
        conn = _get_db()
        try:
            c = {s: conn.execute("SELECT COUNT(*) AS n FROM agent_approvals WHERE status=?", (s,)).fetchone()['n']
                 for s in ('pending', 'approved', 'failed')}
            t = conn.execute("SELECT COUNT(*) AS n FROM agent_tasks WHERE status IN ('todo','doing')").fetchone()['n']
        finally:
            conn.close()
        return f"Chờ duyệt: {c['pending']} · Đã duyệt chờ gửi: {c['approved']} · Gửi lỗi: {c['failed']} · Việc đang mở: {t}"

    return 'Chưa hiểu lệnh này.\n\n' + HELP


# ── Chat tự do với agent Đề xuất Mini App (qua office_runner trên máy) ──

TG_TITLE = 'Telegram'


def _office():
    import agent_office
    return agent_office


def _runner_online(conn):
    from datetime import datetime, timedelta
    row = conn.execute("SELECT v FROM agent_kv WHERE k='runner_seen_at'").fetchone()
    if not row or not row['v']:
        return False
    try:
        seen = datetime.fromisoformat(str(row['v'])[:19])
    except ValueError:
        return False
    return datetime.now() - seen < timedelta(seconds=_office().RUNNER_ONLINE_SECONDS)


def handle_free_text(text):
    """Tin thường (không phải lệnh): đưa vào khung chat 'Telegram' của agent Đề xuất Mini App.
    Trả lời quay lại Telegram khi runner đăng câu trả lời (xem forward_runner_message)."""
    text = (text or '').strip()
    if not text:
        return HELP
    if len(text) > 4000:
        return 'Tin dài quá 4000 ký tự, anh chia nhỏ giúp em.'
    desk = _office().CHAT_DESK
    conn = _get_db()
    try:
        chat = conn.execute("SELECT * FROM agent_chats WHERE title=? AND desk=? ORDER BY id DESC LIMIT 1", (TG_TITLE, desk)).fetchone()
        if chat:
            chat_id, running = chat['id'], chat['status'] == 'running'
        else:
            task = conn.execute("INSERT INTO agent_tasks (title, detail, status, priority, assignee, created_by, created_at) VALUES (?,?,?,?,?,?,?)",
                                ('Chat Telegram', 'Anh Cường nhắn qua Telegram', 'todo', 60, desk, 'admin', _vn_iso()))
            cur = conn.execute("INSERT INTO agent_chats (desk, title, status, task_id, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                               (desk, TG_TITLE, 'queued', task.lastrowid, _vn_iso(), _vn_iso()))
            chat_id, running = cur.lastrowid, False
        conn.execute("INSERT INTO agent_chat_messages (chat_id, role, text, handled, created_at) VALUES (?,?,?,?,?)",
                     (chat_id, 'user', text, 0, _vn_iso()))
        conn.execute("UPDATE agent_chats SET status=?, updated_at=? WHERE id=?", ('running' if running else 'queued', _vn_iso(), chat_id))
        conn.commit()
        online = _runner_online(conn)
    finally:
        conn.close()
    if online:
        return '⏳ Đã chuyển cho agent Đề xuất Mini App, em trả lời ở đây khi xong (thường dưới 1–2 phút).'
    return '⚠️ Tin đã lưu nhưng máy chưa bật chương trình chat (office_runner), nên chưa trả lời được. Bật `python app.py` hoặc `agent/chay-office-runner.bat` trên máy thì em trả lời ngay.'


def _tg_chat_id(chat_id):
    conn = _get_db()
    try:
        r = conn.execute("SELECT title FROM agent_chats WHERE id=?", (chat_id,)).fetchone()
        return bool(r and r['title'] == TG_TITLE)
    finally:
        conn.close()


def forward_runner_message(chat_id, role, text):
    """Gọi khi runner đăng tin vào một khung chat. Chỉ chuyển tin của khung 'Telegram'; bỏ qua 'progress'."""
    if not _token() or not _chat_id() or role not in ('assistant', 'error'):
        return
    try:
        if not _tg_chat_id(chat_id):
            return
    except Exception:
        return
    body = (text or '').strip()
    if len(body) > 3700:
        body = body[:3700] + '\n… (còn tiếp, xem đủ ở /admin/office)'
    _send(_chat_id(), ('⚠️ ' if role == 'error' else '') + body)


def forward_runner_file(chat_id, name, version):
    if not _token() or not _chat_id():
        return
    try:
        if _tg_chat_id(chat_id):
            _send(_chat_id(), f'📎 Agent vừa tạo file: {name}, bản {version}. Mở https://www.zalominiapp.com/admin/office để xem và tải.')
    except Exception:
        pass


# ── Webhook ─────────────────────────────────────────────────

def _webhook():
    from flask import request, jsonify
    if not _token():
        return jsonify({'ok': True})
    if not hmac.compare_digest(request.headers.get('X-Telegram-Bot-Api-Secret-Token', ''), _secret()):
        return jsonify({'error': 'Unauthorized'}), 401
    msg = (request.json or {}).get('message') or {}
    chat = str((msg.get('chat') or {}).get('id', ''))
    text = (msg.get('text') or '').strip()
    if not chat or not text:
        return jsonify({'ok': True})
    cmd = text.split()[0].split('@')[0].lower()
    if cmd == '/id':
        _send(chat, f'Chat id của bạn: {chat}')
    elif _chat_id() and chat == _chat_id():
        _send(chat, handle_command(text) if text.startswith('/') else handle_free_text(text))
    # chat khác: bỏ qua, không trả lời
    return jsonify({'ok': True})


def _register_webhook():
    base = os.environ.get('PUBLIC_BASE_URL', 'https://www.zalominiapp.com').rstrip('/')
    try:
        _api('setWebhook', {'url': f'{base}/api/telegram/webhook', 'secret_token': _secret(), 'allowed_updates': ['message']})
        print('Telegram: da dang ky webhook')
    except Exception as e:
        print('Telegram: dang ky webhook loi', type(e).__name__)


def notify_text(text):
    """Báo anh Cường một tin (dùng cho thu phí định kỳ). Không làm gì nếu chưa cấu hình bot."""
    if _token() and _chat_id():
        _send(_chat_id(), text)


def _notify_route():
    """Máy của anh (autopilot Zalo tool) gửi báo cáo/cảnh báo về Telegram qua đây; xác thực bằng X-Agent-Token."""
    from flask import request, jsonify
    text = str((request.get_json(silent=True) or {}).get('text') or '').strip()
    if not text:
        return jsonify({'error': 'Thiếu text'}), 400
    if _token() and _chat_id():
        _send(_chat_id(), text[:3800])
    return jsonify({'ok': True})


def init(app, get_db, vn_iso, register=None, require_agent=None):
    """Đăng ký route webhook. Chỉ tự đăng ký webhook với Telegram khi chạy production (có DATABASE_URL),
    để máy dev không giành webhook của bản thật."""
    global _get_db, _vn_iso
    _get_db, _vn_iso = get_db, vn_iso
    app.add_url_rule('/api/telegram/webhook', 'telegram_webhook', _webhook, methods=['POST'])
    if require_agent:
        app.add_url_rule('/api/agent/notify', 'agent_notify', require_agent(_notify_route), methods=['POST'])
    if register is None:
        register = bool(os.environ.get('DATABASE_URL'))
    if register and _token():
        threading.Thread(target=_register_webhook, daemon=True).start()
