"""Thu phí hàng tháng cho các gói Vận hành Mini App (5tr và 10tr/tháng).

- Đơn đầu tiên của gói được thanh toán -> tạo "gói định kỳ" (pay_subscriptions), kỳ kế tiếp cùng ngày tháng sau.
- Mỗi ngày (sau 8h giờ Việt Nam) máy chủ kiểm tra các gói đến hạn: tạo đơn thu kỳ mới (mã CNV mới, QR mới),
  báo anh Cường qua Telegram kèm link thanh toán gửi khách. Chưa thanh toán thì nhắc lại mỗi 3 ngày.
- Khách thanh toán xong (SePay tự xác nhận hoặc anh bấm "Xác nhận tay" trong admin) -> kỳ kế tiếp tự lùi thêm 1 tháng.
Không tự nhắn khách: link do anh gửi (tin gửi khách phải qua anh).
"""
import calendar, os, secrets, threading, time
from datetime import date, datetime

CARE_PRODUCTS = ('care_5tr', 'care_10tr')
BASE_URL = os.environ.get('PUBLIC_BASE_URL', 'https://www.zalominiapp.com').rstrip('/')
REMIND_EVERY_DAYS = 3

_h = {}  # get_db, vn_now, vn_iso, pay_products, new_order_code, notify


def add_month(d):
    """Cùng ngày tháng sau; tháng ngắn hơn thì lấy ngày cuối tháng (31/1 -> 28/2)."""
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _fmt(n):
    return f"{int(n):,}".replace(',', '.') + 'đ'


def on_paid(conn, order):
    """Gọi trong _mark_order_paid (cùng giao dịch): đơn gói vận hành đã nhận tiền."""
    o = dict(order)
    if o['product'] not in CARE_PRODUCTS:
        return
    sub = conn.execute("SELECT * FROM pay_subscriptions WHERE last_order_id=?", (o['id'],)).fetchone()
    if sub:  # đơn thu kỳ hiện tại đã trả: lùi kỳ kế tiếp 1 tháng theo ngày đến hạn (không theo ngày trả)
        sub = dict(sub)
        if sub.get('paid_order_id') == o['id']:  # đơn này đã được tính rồi (gọi lặp), không lùi thêm
            return
        nxt = add_month(date.fromisoformat(sub['next_due']))
        conn.execute("UPDATE pay_subscriptions SET next_due=?, cycles=?, notified_on=NULL, paid_order_id=? WHERE id=?",
                     (nxt.isoformat(), (sub['cycles'] or 1) + 1, o['id'], sub['id']))
        return
    exists = conn.execute("SELECT id FROM pay_subscriptions WHERE phone=? AND product=? AND status='active'",
                          (o['phone'], o['product'])).fetchone()
    if exists:
        return
    start = _h['vn_now']().date()
    conn.execute("INSERT INTO pay_subscriptions (phone, name, company, product, amount, status, next_due, last_order_id, paid_order_id, cycles, created_at) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (o['phone'], o['name'], o['company'], o['product'], o['amount'], 'active', add_month(start).isoformat(), o['id'], o['id'], 1, _h['vn_iso']()))


def run_due(today=None):
    """Kiểm tra các gói đến hạn, tạo đơn kỳ mới hoặc nhắc đơn chưa trả. Trả về danh sách tin đã báo."""
    today = today or _h['vn_now']().date()
    sent = []
    conn = _h['get_db']()
    try:
        subs = [dict(r) for r in conn.execute("SELECT * FROM pay_subscriptions WHERE status='active' AND next_due<=? ORDER BY next_due", (today.isoformat(),)).fetchall()]
        for s in subs:
            last = conn.execute("SELECT * FROM pay_orders WHERE id=?", (s['last_order_id'],)).fetchone() if s['last_order_id'] else None
            last = dict(last) if last else None
            due = date.fromisoformat(s['next_due'])
            late = (today - due).days
            who = s['company'] or s['name'] or s['phone']
            pname = _h['pay_products'].get(s['product'], {}).get('name', s['product'])
            if not last or last['status'] != 'pending':
                # kỳ mới: tạo đơn thu
                code, token = _h['new_order_code'](conn), secrets.token_urlsafe(16)
                cur = conn.execute("INSERT INTO pay_orders (code, token, product, amount, audit_lead_id, name, phone, company, status, client_key, created_at) "
                                   "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                                   (code, token, s['product'], s['amount'], None, s['name'], s['phone'], s['company'], 'pending', '', _h['vn_iso']()))
                oid = cur.lastrowid
                conn.execute("UPDATE pay_subscriptions SET last_order_id=?, notified_on=? WHERE id=?", (oid, today.isoformat(), s['id']))
                conn.commit()
                kind = 'new'
                url = f"{BASE_URL}/thanh-toan?t={token}"
                cycle = (s['cycles'] or 1) + 1
            else:
                notified = s.get('notified_on')
                if notified and (today - date.fromisoformat(notified)).days < REMIND_EVERY_DAYS:
                    continue
                conn.execute("UPDATE pay_subscriptions SET notified_on=? WHERE id=?", (today.isoformat(), s['id']))
                conn.commit()
                kind = 'remind'
                url = f"{BASE_URL}/thanh-toan?t={last['token']}"
                cycle = (s['cycles'] or 1) + 1
            head = '🔔 Đến hạn thu phí' if kind == 'new' else f'⏰ Nhắc: chưa nhận phí (quá hạn {late} ngày)' if late > 0 else '⏰ Nhắc: chưa nhận phí'
            text = (f"{head} — kỳ {cycle}\n{who} · {pname} · {_fmt(s['amount'])}\n\n"
                    f"Link thanh toán gửi khách:\n{url}\n\n"
                    f"Gợi ý tin nhắn:\n\"Chào anh/chị, đến kỳ phí vận hành tháng này của {who} ({_fmt(s['amount'])}). "
                    f"Anh/chị chuyển khoản theo mã QR tại đây giúp em ạ: {url}\"\n\n"
                    f"Nhận tiền xong: Admin → Thanh toán → Xác nhận tay (hoặc tự ghi nhận nếu đã nối SePay). /dinhky để xem các gói.")
            _h['notify'](text)
            sent.append((s['id'], kind))
    finally:
        conn.close()
    return sent


def list_text():
    conn = _h['get_db']()
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM pay_subscriptions ORDER BY status, next_due").fetchall()]
    finally:
        conn.close()
    if not rows:
        return 'Chưa có gói định kỳ nào (tự tạo khi khách thanh toán tháng đầu).'
    out = []
    for r in rows:
        who = r['company'] or r['name'] or r['phone']
        out.append(f"#{r['id']} {who} · {_fmt(r['amount'])}/tháng · đã thu {r['cycles']} kỳ · kỳ tới {r['next_due']} · {'ĐANG CHẠY' if r['status'] == 'active' else 'ĐÃ DỪNG'}")
    return '\n'.join(out) + '\n\n/dung <số> để dừng thu một gói.'


def stop(sub_id):
    conn = _h['get_db']()
    try:
        r = conn.execute("SELECT id FROM pay_subscriptions WHERE id=?", (sub_id,)).fetchone()
        if not r:
            return False
        conn.execute("UPDATE pay_subscriptions SET status='ended' WHERE id=?", (sub_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def _loop():
    while True:
        try:
            now = _h['vn_now']()
            if now.hour >= 8:
                conn = _h['get_db']()
                try:
                    day = now.date().isoformat()
                    claimed = False
                    # Chỉ một tiến trình làm mỗi ngày (gunicorn có thể có nhiều worker): khoá k là UNIQUE nên lần chèn thứ hai bị từ chối.
                    if not conn.execute("SELECT id FROM agent_kv WHERE k=?", ('billing_run_' + day,)).fetchone():
                        try:
                            conn.execute("INSERT INTO agent_kv (k, v) VALUES (?, ?)", ('billing_run_' + day, 'ok'))
                            conn.commit()
                            claimed = True
                        except Exception:
                            claimed = False
                finally:
                    conn.close()
                if claimed:
                    run_due()
        except Exception as e:
            print('Billing: loi', type(e).__name__)
        time.sleep(600)


def init(app, get_db, vn_now, vn_iso, pay_products, new_order_code, notify, pg_mode, start_job=None):
    """start_job=None: chỉ chạy tác vụ hằng ngày trên production (có DATABASE_URL) hoặc khi đặt BILLING_JOB=1."""
    _h.update(get_db=get_db, vn_now=vn_now, vn_iso=vn_iso, pay_products=pay_products, new_order_code=new_order_code, notify=notify)
    id_col = 'id SERIAL PRIMARY KEY' if pg_mode else 'id INTEGER PRIMARY KEY AUTOINCREMENT'
    conn = get_db()
    try:
        conn.execute(f"CREATE TABLE IF NOT EXISTS pay_subscriptions ({id_col}, phone TEXT NOT NULL, name TEXT, company TEXT, product TEXT NOT NULL, "
                     "amount INTEGER NOT NULL, status TEXT DEFAULT 'active', next_due TEXT NOT NULL, last_order_id INTEGER, paid_order_id INTEGER, cycles INTEGER DEFAULT 1, "
                     "notified_on TEXT, created_at TEXT)")
        conn.commit()
    finally:
        conn.close()

    @app.route('/thanh-toan')
    def billing_pay_page():
        from flask import send_from_directory
        return send_from_directory(os.path.dirname(os.path.abspath(__file__)), 'thanh-toan.html')

    if start_job is None:
        start_job = bool(os.environ.get('DATABASE_URL')) or os.environ.get('BILLING_JOB') == '1'
    if start_job:
        threading.Thread(target=_loop, daemon=True).start()
