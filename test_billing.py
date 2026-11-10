"""Thử thu phí hằng tháng trên DB local (không gọi mạng). Chạy: python test_billing.py"""
import sys
from datetime import date, timedelta
sys.stdout.reconfigure(encoding='utf-8')

import app as zapp
import billing

msgs = []
billing._h['notify'] = msgs.append
c = zapp.app.test_client()
errors = []
def check(name, cond):
    print(('OK  ' if cond else 'LỖI'), name)
    if not cond:
        errors.append(name)

def q(sql, args=()):
    conn = zapp.get_db()
    try:
        r = conn.execute(sql, args).fetchall()
        return [dict(x) for x in r]
    finally:
        conn.close()

def run(sql, args=()):
    conn = zapp.get_db()
    try:
        conn.execute(sql, args); conn.commit()
    finally:
        conn.close()

def pay(order_id):
    conn = zapp.get_db()
    try:
        o = conn.execute("SELECT * FROM pay_orders WHERE id=?", (order_id,)).fetchone()
        zapp._mark_order_paid(conn, o, o['amount'], None, 'test')
        conn.commit()
    finally:
        conn.close()

try:
    check('add_month 31/1 -> 28/2', billing.add_month(date(2027, 1, 31)) == date(2027, 2, 28))
    check('add_month 15/12 -> 15/1', billing.add_month(date(2026, 12, 15)) == date(2027, 1, 15))

    r = c.post('/api/pay/create', json={'product': 'care_5tr', 'name': '[TEST] A', 'phone': '0912345600', 'company': '[TEST] Cty A', 'client_key': 'billing-test-key-0001'})
    oid = q("SELECT id FROM pay_orders WHERE phone='0912345600' ORDER BY id DESC LIMIT 1")[0]['id']
    check('tạo đơn gói 5tr', r.status_code == 201)
    check('chưa trả thì chưa có gói định kỳ', not q("SELECT id FROM pay_subscriptions WHERE phone='0912345600'"))

    pay(oid)
    sub = q("SELECT * FROM pay_subscriptions WHERE phone='0912345600'")
    check('trả tháng đầu -> tạo gói định kỳ', len(sub) == 1 and sub[0]['status'] == 'active' and sub[0]['cycles'] == 1)
    nd = date.fromisoformat(sub[0]['next_due'])
    check('kỳ tới là +1 tháng', nd == billing.add_month(zapp._vn_now().date()))

    pay(oid)  # thanh toán trùng không tạo gói thứ hai
    check('không tạo gói trùng', len(q("SELECT id FROM pay_subscriptions WHERE phone='0912345600'")) == 1)

    msgs.clear(); billing.run_due(nd - timedelta(days=1))
    check('chưa đến hạn thì không báo', not msgs)

    msgs.clear(); billing.run_due(nd)
    sub = q("SELECT * FROM pay_subscriptions WHERE phone='0912345600'")[0]
    new_order = q("SELECT * FROM pay_orders WHERE id=?", (sub['last_order_id'],))[0]
    check('đến hạn: tạo đơn mới và báo Telegram', len(msgs) == 1 and new_order['id'] != oid and new_order['status'] == 'pending' and new_order['amount'] == 5000000)
    check('tin báo có link thanh toán và số tiền', '/thanh-toan?t=' + new_order['token'] in msgs[0] and '5.000.000đ' in msgs[0])

    msgs.clear(); billing.run_due(nd + timedelta(days=1))
    check('hôm sau chưa nhắc lại (chờ 3 ngày)', not msgs)
    msgs.clear(); billing.run_due(nd + timedelta(days=3))
    check('sau 3 ngày chưa trả: nhắc lại, không tạo đơn mới', len(msgs) == 1 and 'quá hạn 3 ngày' in msgs[0]
          and q("SELECT last_order_id FROM pay_subscriptions WHERE phone='0912345600'")[0]['last_order_id'] == new_order['id'])

    pay(new_order['id'])
    sub = q("SELECT * FROM pay_subscriptions WHERE phone='0912345600'")[0]
    check('trả kỳ 2 -> kỳ tới lùi thêm 1 tháng theo ngày đến hạn', date.fromisoformat(sub['next_due']) == billing.add_month(nd) and sub['cycles'] == 2)

    r = c.get('/api/pay/status/' + new_order['token'])
    check('trang thanh toán đọc được đơn (status API)', r.status_code == 200 and r.get_json()['status'] == 'paid')
    check('trang /thanh-toan phục vụ được', c.get('/thanh-toan').status_code == 200)

    check('liệt kê gói', 'Cty A' in billing.list_text())
    check('dừng gói', billing.stop(sub['id']) and q("SELECT status FROM pay_subscriptions WHERE id=?", (sub['id'],))[0]['status'] == 'ended')
    msgs.clear(); billing.run_due(billing.add_month(nd) + timedelta(days=5))
    check('gói đã dừng thì không báo', not msgs)

    # gói khác (không phải vận hành) không tạo gói định kỳ
    r = c.post('/api/pay/create', json={'product': 'oa_setup', 'name': '[TEST] B', 'phone': '0912345611', 'company': '[TEST] B', 'client_key': 'billing-test-key-0002'})
    oid2 = q("SELECT id FROM pay_orders WHERE phone='0912345611' ORDER BY id DESC LIMIT 1")[0]['id']
    pay(oid2)
    check('đơn dịch vụ khác không tạo gói định kỳ', not q("SELECT id FROM pay_subscriptions WHERE phone='0912345611'"))
finally:
    run("DELETE FROM pay_subscriptions WHERE phone IN ('0912345600','0912345611')")
    run("DELETE FROM pay_orders WHERE phone IN ('0912345600','0912345611')")
    run("DELETE FROM leads WHERE phone IN ('0912345600','0912345611')")
    run("DELETE FROM agent_ledger WHERE note LIKE '%(test)%'")
    run("DELETE FROM agent_approvals WHERE target_name LIKE '[TEST]%'")
    run("DELETE FROM agent_log WHERE text LIKE 'Có 1 đơn Gói Vận hành%' OR text LIKE 'Có 1 đơn Khởi tạo Zalo OA%'")
print('\n%d lỗi' % len(errors))
sys.exit(1 if errors else 0)
