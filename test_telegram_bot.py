"""Thử cầu nối Telegram trên DB local (không gọi mạng thật). Chạy: python test_telegram_bot.py"""
import os, sys
os.environ['TELEGRAM_BOT_TOKEN'] = 'test-token'
os.environ['TELEGRAM_CHAT_ID'] = '111'
sys.stdout.reconfigure(encoding='utf-8')

import app as zapp
import telegram_bot as tg

sent = []
tg._send = lambda chat, text: sent.append((chat, text))
client = zapp.app.test_client()
H = {'X-Telegram-Bot-Api-Secret-Token': tg._secret()}

def say(chat, text, headers=H):
    return client.post('/api/telegram/webhook', json={'message': {'chat': {'id': chat}, 'text': text}}, headers=headers)

conn = zapp.get_db()
ids = []
for n in ('Khách A', 'Khách B', 'Khách C'):
    cur = conn.execute("INSERT INTO agent_approvals (kind, channel, target_name, content, status, created_at) VALUES (?,?,?,?,?,?)",
                       ('message', 'zalo', '[TEST] ' + n, 'Nội dung thử ' + n, 'pending', zapp._vn_iso()))
    ids.append(cur.lastrowid)
conn.commit(); conn.close()
a, b, c = ids

def status(i):
    cn = zapp.get_db()
    try:
        return cn.execute("SELECT status FROM agent_approvals WHERE id=?", (i,)).fetchone()['status']
    finally:
        cn.close()

errors = []
def check(name, cond):
    print(('OK  ' if cond else 'LỖI'), name)
    if not cond:
        errors.append(name)

try:
    check('sai secret bị từ chối', say(111, '/cho', headers={}).status_code == 401)
    sent.clear(); say(222, '/duyet %d' % a)
    check('chat lạ không duyệt được và không được trả lời', status(a) == 'pending' and not sent)
    sent.clear(); say(222, '/id')
    check('chat lạ dùng được /id', sent and '222' in sent[0][1])
    sent.clear(); say(111, '/duyet %d' % a)
    check('/duyet đổi trạng thái', status(a) == 'approved')
    say(111, '/bo %d' % b)
    check('/bo từ chối thẻ', status(b) == 'rejected')
    sent.clear(); say(111, '/duyet %d' % a)
    check('duyệt lại thẻ đã duyệt bị bỏ qua', 'Bỏ qua' in sent[0][1])
    sent.clear(); say(111, '/xem %d' % c)
    check('/xem hiện nội dung', 'Nội dung thử Khách C' in sent[0][1])
    sent.clear(); say(111, '/viec [TEST] tìm 3 khách thử')
    cn = zapp.get_db(); t = cn.execute("SELECT * FROM agent_tasks WHERE title LIKE '[TEST]%'").fetchone(); cn.close()
    check('/viec tạo việc ưu tiên cao của admin', t and t['priority'] == 90 and t['created_by'] == 'admin')
    sent.clear(); say(111, '/xac_nhan_duyet_tat_ca')
    check('duyệt tất cả', status(c) == 'approved')
    sent.clear(); tg.notify_new_approval(a); tg._flush()
    check('báo thẻ mới không báo thẻ đã duyệt', not sent)

    # Chat tự do với agent qua khung 'Telegram'
    import agent_office
    sent.clear(); say(111, 'alo bạn đã sẵn sàng giao tiếp chưa')
    cn = zapp.get_db()
    chat = cn.execute("SELECT * FROM agent_chats WHERE title='Telegram' ORDER BY id DESC LIMIT 1").fetchone()
    msg = cn.execute("SELECT * FROM agent_chat_messages WHERE chat_id=? ORDER BY id DESC LIMIT 1", (chat['id'],)).fetchone() if chat else None
    cn.close()
    check('tin thường tạo khung chat Telegram, chờ runner', chat and chat['status'] == 'queued' and msg and msg['handled'] == 0 and msg['role'] == 'user')
    check('báo cho anh biết máy chưa bật runner', sent and 'office_runner' in sent[0][1])
    sent.clear(); agent_office.forward_to_telegram('message', chat['id'], 'assistant', 'Dạ em đây')
    check('câu trả lời của agent chuyển sang Telegram', sent and sent[0][1] == 'Dạ em đây')
    sent.clear(); agent_office.forward_to_telegram('message', chat['id'], 'progress', 'đang làm')
    check('tin tiến độ không chuyển', not sent)
    sent.clear(); agent_office.forward_to_telegram('file', chat['id'], 'de-xuat.html', 2)
    check('file mới được báo', sent and 'de-xuat.html' in sent[0][1])
    sent.clear(); say(111, 'tin thứ hai')
    cn = zapp.get_db(); n = cn.execute("SELECT COUNT(*) AS n FROM agent_chats WHERE title='Telegram'").fetchone()['n']; cn.close()
    check('tin sau dùng lại cùng một khung chat', n == 1)
finally:
    cn = zapp.get_db()
    cn.execute("DELETE FROM agent_chat_messages WHERE chat_id IN (SELECT id FROM agent_chats WHERE title='Telegram')")
    cn.execute("DELETE FROM agent_tasks WHERE id IN (SELECT task_id FROM agent_chats WHERE title='Telegram')")
    cn.execute("DELETE FROM agent_chats WHERE title='Telegram'")
    cn.commit(); cn.close()
    cn = zapp.get_db()
    cn.execute("DELETE FROM agent_approvals WHERE target_name LIKE '[TEST]%'")
    cn.execute("DELETE FROM agent_tasks WHERE title LIKE '[TEST]%'")
    cn.commit(); cn.close()

print('\n%d lỗi' % len(errors))
sys.exit(1 if errors else 0)
