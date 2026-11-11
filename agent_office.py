"""Văn phòng AI: bàn làm việc, lượt chạy agent tự báo và giao việc đúng người; không gửi tin hay xác nhận tiền."""
from datetime import datetime, timedelta
import re
from flask import Response, request, jsonify, send_from_directory

STALE_MINUTES = 60  # lượt tối đa ~30 phút; quá 60 phút không báo kết thúc thì không coi là đang làm
PRIORITIES = (30, 60, 90)
RUNNER_ONLINE_SECONDS = 45  # chương trình trên máy báo mỗi 5 giây; quá 45 giây coi như máy tắt
MAX_FILE_CHARS = 12_000_000
STATE_LABELS = {'working': 'Đang làm', 'waiting': 'Chờ lượt', 'on_call': 'Chờ được gọi', 'ready': 'Sẵn sàng',
                'off': 'Đang nghỉ', 'error': 'Lỗi', 'unknown': 'Không rõ'}
CHAT_DESK = 'claude-de-xuat'
# Lịch phải khớp agent/LUOT-CHAY.md (mục Ưu tiên hiện hành) và task Claude ai-sales-agent; đổi lịch thì sửa ở đây.
# Tin Zalo do autopilot trong zalo-tool gửi, không bàn nào gửi Zalo.
DESKS = (
    {'id': 'gpt-dieu-phoi', 'name': 'Điều phối', 'engine': 'GPT', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('08:30', '14:00', '20:30'), 'mission': 'Xếp việc, xử lý lead web, báo cáo ngày'},
    {'id': 'gpt-research', 'name': 'Research khách', 'engine': 'GPT', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('08:30', '14:00'), 'mission': 'Nghiên cứu lead Facebook, soạn thẻ Facebook chờ duyệt'},
    {'id': 'claude-san-khach', 'name': 'Săn khách', 'engine': 'Claude', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('09:00', '11:00', '13:00', '15:00', '17:00'), 'mission': 'Tìm khách trên Facebook, đăng nội dung đã duyệt'},
    {'id': 'gpt-noi-dung', 'name': 'Nội dung', 'engine': 'GPT', 'room': 'content', 'mode': 'scheduled', 'assignable': True,
     'slots': ('14:00',), 'mission': 'Soạn bài Fanpage, blog SEO, phân tích tuần'},
    {'id': CHAT_DESK, 'name': 'Đề xuất Mini App', 'engine': 'Claude', 'room': 'content', 'mode': 'runner', 'assignable': False,
     'slots': (), 'mission': 'Research thương hiệu, lên chiến lược và báo giá, đóng gói proposal HTML'},
    {'id': 'truc-tin', 'name': 'Trực tin nhắn', 'engine': 'Claude', 'room': 'content', 'mode': 'off', 'assignable': False,
     'slots': (), 'mission': 'Đang tắt: anh Cường tự trực hộp thư'},
    {'id': 'sp-nghien-cuu', 'name': 'Nghiên cứu', 'engine': 'Claude Code', 'room': 'product', 'mode': 'on_call', 'assignable': False,
     'slots': (), 'mission': 'Xem đối thủ, từ khoá, nhu cầu khách'},
    {'id': 'sp-yeu-cau', 'name': 'Yêu cầu', 'engine': 'Claude Code', 'room': 'product', 'mode': 'on_call', 'assignable': False,
     'slots': (), 'mission': 'Viết mục tiêu, khách, nút chính, việc KHÔNG làm'},
    {'id': 'sp-thiet-ke', 'name': 'Thiết kế', 'engine': 'Claude Code', 'room': 'product', 'mode': 'on_call', 'assignable': False,
     'slots': (), 'mission': 'Chọn file, route, bảng cần sửa'},
    {'id': 'sp-lam', 'name': 'Làm', 'engine': 'Claude Code', 'room': 'product', 'mode': 'on_call', 'assignable': False,
     'slots': (), 'mission': 'Viết code đúng thiết kế'},
    {'id': 'sp-kiem-tra', 'name': 'Kiểm tra', 'engine': 'Claude Code', 'room': 'product', 'mode': 'on_call', 'assignable': False,
     'slots': (), 'mission': 'Chạy kiểm tra, thử luồng chính, rà diff'},
)
DESK_IDS = {d['id'] for d in DESKS}
ASSIGNABLE = {d['id'] for d in DESKS if d['assignable']}


def mask_phone(text):
    return re.sub(r'(?<!\w)(?:\+84|0)(?:[ .-]?\d){8,10}(?!\d)', '[đã che SĐT]', str(text))


def parse_time(value):
    return datetime.fromisoformat(value).replace(tzinfo=None)


def slot_at(day, slot):
    hour, minute = slot.split(':')
    return datetime(day.year, day.month, day.day, int(hour), int(minute))


def next_slot(slots, now):
    return next((t for offset in (0, 1) for s in slots
                 for t in [slot_at(now + timedelta(days=offset), s)] if t > now), None)


def prev_slot(slots, now):
    return next((t for offset in (0, 1) for s in reversed(slots)
                 for t in [slot_at(now - timedelta(days=offset), s)] if t <= now), None)


def desk_state(desk, run, now, runner_online=False):
    """Trạng thái lấy từ báo cáo thật; thiếu báo cáo thì nói không rõ, không suy đoán."""
    if run and run['status'] == 'running':
        started = parse_time(run['started_at'])
        if now - started < timedelta(minutes=STALE_MINUTES):
            return 'working', run.get('note') or ''
        return 'unknown', f'Báo bắt đầu lúc {started:%H:%M %d/%m}, chưa thấy báo kết thúc'
    if desk['mode'] == 'off':
        return 'off', ''
    if desk['mode'] == 'runner':
        return ('ready', '') if runner_online else ('off', 'Máy chưa bật chương trình chat')
    if run and run['status'] == 'failed':
        return 'error', run.get('note') or 'Lượt gần nhất báo lỗi'
    if run and run['status'] == 'abandoned':
        return 'unknown', 'Lượt trước không báo kết thúc'
    if desk['mode'] == 'on_call':
        return 'on_call', ''
    if not run:
        return 'unknown', 'Chưa báo lượt nào'
    prev = prev_slot(desk['slots'], now)
    if now >= prev + timedelta(minutes=STALE_MINUTES) and parse_time(run['started_at']) < prev - timedelta(minutes=5):
        return 'unknown', f'Không thấy báo cáo lượt {prev:%H:%M %d/%m}'
    return 'waiting', ''


def forward_to_telegram(kind, chat_id, a, b):
    """Chuyển câu trả lời của agent sang Telegram nếu khung chat là khung 'Telegram'. Lỗi không ảnh hưởng chat trên web."""
    try:
        import telegram_bot
        if kind == 'file':
            telegram_bot.forward_runner_file(chat_id, a, b)
        else:
            telegram_bot.forward_runner_message(chat_id, a, b)
    except Exception as e:
        print('Telegram: chuyen tiep loi', type(e).__name__)


def register_office(app, get_db, require_agent, require_admin, vn_now, vn_iso, ledger_totals, crm_snapshot=None):
    def rows(conn, sql, args=()):
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def count(conn, sql, args=()):
        return conn.execute(sql, args).fetchone()[0]

    def runner_online(conn, now):
        row = conn.execute("SELECT v FROM agent_kv WHERE k='runner_seen_at'").fetchone()
        return bool(row and row['v']) and now - parse_time(row['v']) < timedelta(seconds=RUNNER_ONLINE_SECONDS)

    def runner_heartbeat(conn, now):
        row = conn.execute("SELECT v FROM agent_kv WHERE k='runner_seen_at'").fetchone()
        if not row:
            conn.execute("INSERT INTO agent_kv (k, v) VALUES ('runner_seen_at', ?)", (vn_iso(),))
        elif not row['v'] or now - parse_time(row['v']) >= timedelta(seconds=15):  # đỡ ghi DB mỗi lần hỏi việc
            conn.execute("UPDATE agent_kv SET v=? WHERE k='runner_seen_at'", (vn_iso(),))

    def chat_or_none(conn, chat_id):
        row = conn.execute('SELECT * FROM agent_chats WHERE id=?', (chat_id,)).fetchone()
        return dict(row) if row else None

    def add_message(conn, chat_id, role, text, file_id=None, handled=1):
        conn.execute('INSERT INTO agent_chat_messages (chat_id, role, text, file_id, handled, created_at) VALUES (?,?,?,?,?,?)',
                     (chat_id, role, text, file_id, handled, vn_iso()))

    def summary(conn, since):
        """Tổng kết 7 ngày: chỉ đếm lượt và việc đã ghi nhận thật."""
        desks = {d['id']: {'id': d['id'], 'name': d['name'], 'engine': d['engine'], 'runs_done': 0, 'runs_failed': 0, 'tasks_done': 0, 'tokens': 0}
                 for d in DESKS}
        for r in rows(conn, 'SELECT desk, status, COUNT(*) AS n, SUM(tokens_in) AS tok_in, SUM(tokens_out) AS tok_out '
                            'FROM agent_runs WHERE started_at >= ? GROUP BY desk, status', (since,)):
            if r['desk'] in desks:
                key = {'done': 'runs_done', 'failed': 'runs_failed'}.get(r['status'])
                if key:
                    desks[r['desk']][key] += r['n']
                desks[r['desk']]['tokens'] += int(r['tok_in'] or 0) + int(r['tok_out'] or 0)
        done = rows(conn, "SELECT id, title, result, assignee, done_at FROM agent_tasks WHERE status='done' AND done_at >= ? ORDER BY done_at DESC LIMIT 60", (since,))
        for t in done:
            if t['assignee'] in desks:
                desks[t['assignee']]['tasks_done'] += 1
        files = {r['chat_id']: r['n'] for r in rows(conn, 'SELECT chat_id, COUNT(*) AS n FROM agent_chat_files WHERE created_at >= ? GROUP BY chat_id', (since,))}
        chats = rows(conn, 'SELECT id, title, status, tokens_in, tokens_out, updated_at FROM agent_chats WHERE updated_at >= ? ORDER BY updated_at DESC LIMIT 30', (since,))
        return {'since': since, 'desks': [d for d in desks.values() if d['runs_done'] or d['runs_failed'] or d['tasks_done'] or d['tokens']],
                'tasks_done': done, 'chats': [dict(c, files=files.get(c['id'], 0)) for c in chats],
                'sent': count(conn, "SELECT COUNT(*) FROM agent_approvals WHERE status='sent' AND sent_at >= ?", (since,))}

    def desks_view(conn, now):
        runs = rows(conn, 'SELECT * FROM agent_runs ORDER BY id DESC LIMIT 300')
        tasks = rows(conn, "SELECT * FROM agent_tasks WHERE status IN ('todo','doing') OR done_at IS NOT NULL ORDER BY id DESC LIMIT 300")
        online = runner_online(conn, now)
        result = []
        for desk in DESKS:
            history = [r for r in runs if r['desk'] == desk['id']][:5]
            state, detail = desk_state(desk, history[0] if history else None, now, online)
            upcoming = next_slot(desk['slots'], now) if desk['slots'] else None
            result.append(dict(desk, state=state, state_label=STATE_LABELS[state], state_detail=detail,
                               next_run=upcoming.strftime('%Y-%m-%dT%H:%M:%S+07:00') if upcoming else None, runs=history,
                               open_tasks=sum(1 for t in tasks if t.get('assignee') == desk['id'] and t['status'] in ('todo', 'doing'))))
        return result, tasks

    @app.route('/admin/office')
    @require_admin
    def office_page():
        return send_from_directory(app.root_path, 'office.html')

    @app.route('/api/office', methods=['GET'])
    @require_admin
    def office_state():
        now = vn_now()
        today = now.strftime('%Y-%m-%d')
        conn = get_db()
        try:
            desks, tasks = desks_view(conn, now)
            crm = crm_snapshot(conn) if crm_snapshot else None  # None = hồ sơ khách chưa triển khai
            customers = crm['customers'] if crm else []
            statuses = {r['status']: r['n'] for r in rows(conn, "SELECT status, COUNT(*) AS n FROM agent_approvals GROUP BY status")}
            kv = {r['k']: r['v'] for r in rows(conn, "SELECT k, v FROM agent_kv WHERE k IN ('status_line')")}
            usage = rows(conn, 'SELECT SUM(tokens_in) AS tokens_in, SUM(tokens_out) AS tokens_out FROM agent_runs WHERE started_at >= ?', (today,))[0]
            data = {
                'now': vn_iso(), 'status_line': kv.get('status_line') or '', 'desks': desks, 'tasks': tasks[:100],
                'boss': {'pending': statuses.get('pending', 0), 'failed': statuses.get('failed', 0), 'approved': statuses.get('approved', 0),
                         'crm_ready': bool(crm),
                         'handoffs': [w for w in crm['work_queue'] if w.get('action') == 'handoff'][:10] if crm else []},
                'report': {
                    'sent_today': count(conn, "SELECT COUNT(*) FROM agent_approvals WHERE status='sent' AND sent_at >= ?", (today,)),
                    'audit_leads_today': count(conn, "SELECT COUNT(*) FROM audit_leads WHERE CAST(created_at AS TEXT) >= ?", (today,)),
                    'leads_today': count(conn, "SELECT COUNT(*) FROM leads WHERE CAST(created_at AS TEXT) >= ?", (today,)),
                    'replied': sum(1 for c in customers if c['stage'] in ('replied', 'interested', 'appointment')),
                    'won': sum(1 for c in customers if c['stage'] == 'won'),
                    'money': ledger_totals(conn),
                    'tokens_today': int(usage['tokens_in'] or 0) + int(usage['tokens_out'] or 0),
                },
                'summary': summary(conn, (now - timedelta(days=6)).strftime('%Y-%m-%d')),
                'log': rows(conn, 'SELECT id, kind, text, public, created_at FROM agent_log ORDER BY id DESC LIMIT 30'),
            }
        finally:
            conn.close()
        return jsonify(data)

    @app.route('/api/office/tasks', methods=['POST'])
    @require_admin
    def office_add_task():
        d = request.get_json(silent=True) or {}
        title, detail = str(d.get('title') or '').strip(), str(d.get('detail') or '').strip()
        if not title or len(title) > 200 or len(detail) > 2000:
            return jsonify({'error': 'Cần tên việc (tối đa 200 ký tự), chi tiết tối đa 2000 ký tự'}), 400
        if d.get('assignee') not in ASSIGNABLE:
            return jsonify({'error': 'Bàn này chưa nhận việc được'}), 400
        if d.get('priority') not in PRIORITIES:
            return jsonify({'error': 'Mức ưu tiên không hợp lệ'}), 400
        conn = get_db()
        try:
            conn.execute('INSERT INTO agent_tasks (title, detail, status, priority, assignee, created_by, created_at) VALUES (?,?,?,?,?,?,?)',
                         (title, detail, 'todo', d['priority'], d['assignee'], 'admin', vn_iso()))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True}), 201

    @app.route('/api/office/desks/<desk>/tasks', methods=['GET'])
    @require_agent
    def office_desk_tasks(desk):
        if desk not in DESK_IDS:
            return jsonify({'error': 'Không có bàn này'}), 404
        conn = get_db()
        try:
            data = rows(conn, "SELECT * FROM agent_tasks WHERE status IN ('todo','doing') AND (assignee=? OR assignee IS NULL) "
                              "ORDER BY CASE WHEN assignee IS NULL THEN 1 ELSE 0 END, priority DESC, id", (desk,))
        finally:
            conn.close()
        return jsonify(data)

    @app.route('/api/office/desks/<desk>/runs', methods=['POST'])
    @require_agent
    def office_run_start(desk):
        if desk not in DESK_IDS:
            return jsonify({'error': 'Không có bàn này'}), 404
        d = request.get_json(silent=True) or {}
        conn = get_db()
        try:
            conn.execute("UPDATE agent_runs SET status='abandoned', ended_at=? WHERE desk=? AND status='running'", (vn_iso(), desk))
            conn.execute("INSERT INTO agent_runs (desk, status, note, started_at) VALUES (?,?,?,?)",
                         (desk, 'running', mask_phone(d.get('note') or '')[:500], vn_iso()))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True}), 201

    @app.route('/api/office/desks/<desk>/runs/current', methods=['PUT'])
    @require_agent
    def office_run_end(desk):
        d = request.get_json(silent=True) or {}
        if d.get('status') not in ('done', 'failed'):
            return jsonify({'error': 'status phải là done hoặc failed'}), 400
        conn = get_db()
        try:
            row = conn.execute("SELECT id FROM agent_runs WHERE desk=? AND status='running' ORDER BY id DESC", (desk,)).fetchone()
            if not row:
                return jsonify({'error': 'Bàn này không có lượt đang chạy'}), 404
            conn.execute('UPDATE agent_runs SET status=?, note=?, ended_at=? WHERE id=?',
                         (d['status'], mask_phone(d.get('note') or '')[:1000], vn_iso(), row['id']))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True})

    @app.route('/api/office/chats', methods=['GET', 'POST'])
    @require_admin
    def office_chats():
        conn = get_db()
        try:
            if request.method == 'GET':
                return jsonify(rows(conn, 'SELECT * FROM agent_chats ORDER BY updated_at DESC, id DESC LIMIT 50'))
            d = request.get_json(silent=True) or {}
            title, link, note = (str(d.get(k) or '').strip() for k in ('title', 'link', 'note'))
            if not title or len(title) > 120 or len(link) > 500 or len(note) > 4000:
                return jsonify({'error': 'Cần tên thương hiệu (tối đa 120 ký tự), link tối đa 500, ghi chú tối đa 4000'}), 400
            task = conn.execute('INSERT INTO agent_tasks (title, detail, status, priority, assignee, created_by, created_at) VALUES (?,?,?,?,?,?,?)',
                                (f'Đề xuất Mini App: {title}', link or note, 'todo', 60, CHAT_DESK, 'admin', vn_iso()))
            cur = conn.execute('INSERT INTO agent_chats (desk, title, status, task_id, created_at, updated_at) VALUES (?,?,?,?,?,?)',
                               (CHAT_DESK, title, 'queued', task.lastrowid, vn_iso(), vn_iso()))
            chat_id = cur.lastrowid
            lines = [f'Thương hiệu: {title}'] + ([f'Website/fanpage: {link}'] if link else []) + ([f'Ghi chú: {note}'] if note else [])
            add_message(conn, chat_id, 'user', '\n'.join(lines), handled=0)
            conn.commit()
            return jsonify({'id': chat_id}), 201
        finally:
            conn.close()

    @app.route('/api/office/chats/<int:chat_id>', methods=['GET'])
    @require_admin
    def office_chat(chat_id):
        after = request.args.get('after', 0, type=int)
        conn = get_db()
        try:
            chat = chat_or_none(conn, chat_id)
            if not chat:
                return jsonify({'error': 'Không có cuộc chat này'}), 404
            messages = rows(conn, 'SELECT m.*, f.name AS file_name, f.kind AS file_kind, f.version AS file_version '
                                  'FROM agent_chat_messages m LEFT JOIN agent_chat_files f ON f.id=m.file_id '
                                  'WHERE m.chat_id=? AND m.id>? ORDER BY m.id', (chat_id, after))
            return jsonify({'chat': chat, 'messages': messages})
        finally:
            conn.close()

    @app.route('/api/office/chats/<int:chat_id>/messages', methods=['POST'])
    @require_admin
    def office_chat_send(chat_id):
        text = str((request.get_json(silent=True) or {}).get('text') or '').strip()
        if not text or len(text) > 4000:
            return jsonify({'error': 'Tin nhắn trống hoặc quá 4000 ký tự'}), 400
        conn = get_db()
        try:
            chat = chat_or_none(conn, chat_id)
            if not chat:
                return jsonify({'error': 'Không có cuộc chat này'}), 404
            add_message(conn, chat_id, 'user', text, handled=0)
            # Đang chạy thì giữ nguyên; lúc kết thúc lượt sẽ tự xếp hàng tin mới
            status = 'running' if chat['status'] == 'running' else 'queued'
            conn.execute('UPDATE agent_chats SET status=?, updated_at=? WHERE id=?', (status, vn_iso(), chat_id))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True}), 201

    @app.route('/admin/office/files/<int:file_id>')
    @require_admin
    def office_file(file_id):
        conn = get_db()
        try:
            row = conn.execute('SELECT * FROM agent_chat_files WHERE id=?', (file_id,)).fetchone()
        finally:
            conn.close()
        if not row:
            return jsonify({'error': 'Không có file này'}), 404
        is_html = row['name'].lower().endswith('.html')
        res = Response(row['content'], mimetype='text/html' if is_html else 'text/plain')
        # Proposal do AI viết: chạy trong sandbox để không chạm được phiên admin
        res.headers['Content-Security-Policy'] = 'sandbox allow-scripts allow-modals allow-forms allow-downloads'
        res.headers['X-Content-Type-Options'] = 'nosniff'
        res.headers['Cache-Control'] = 'private, no-store'
        if request.args.get('download'):
            safe = re.sub(r'[^A-Za-z0-9._-]+', '-', row['name']).strip('-') or f'file-{file_id}'
            res.headers['Content-Disposition'] = f'attachment; filename="{safe}"'
        return res

    @app.route('/api/office/runner/reset', methods=['POST'])
    @require_agent
    def office_runner_reset():
        """Máy vừa khởi động lại: lượt dở không còn chạy nữa."""
        conn = get_db()
        try:
            runner_heartbeat(conn, vn_now())
            for chat in rows(conn, "SELECT id FROM agent_chats WHERE status='running'"):
                add_message(conn, chat['id'], 'error', 'Lượt trước bị ngắt do máy khởi động lại. Nhắn lại để làm tiếp.')
            conn.execute("UPDATE agent_chats SET status='error', updated_at=? WHERE status='running'", (vn_iso(),))
            conn.execute("UPDATE agent_runs SET status='abandoned', ended_at=? WHERE desk=? AND status='running'", (vn_iso(), CHAT_DESK))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True})

    @app.route('/api/office/runner/claim', methods=['POST'])
    @require_agent
    def office_runner_claim():
        conn = get_db()
        try:
            runner_heartbeat(conn, vn_now())
            row = conn.execute("SELECT * FROM agent_chats WHERE status='queued' ORDER BY updated_at, id").fetchone()
            if not row:
                conn.commit()
                return jsonify({'chat': None})
            chat = dict(row)
            messages = rows(conn, "SELECT id, text FROM agent_chat_messages WHERE chat_id=? AND role='user' AND handled=0 ORDER BY id", (chat['id'],))
            conn.execute('UPDATE agent_chat_messages SET handled=1 WHERE chat_id=? AND handled=0', (chat['id'],))
            conn.execute("UPDATE agent_chats SET status='running', updated_at=? WHERE id=?", (vn_iso(), chat['id']))
            conn.execute("UPDATE agent_tasks SET status='doing', started_at=COALESCE(started_at, ?), done_at=NULL WHERE id=?", (vn_iso(), chat['task_id']))
            conn.execute("INSERT INTO agent_runs (desk, status, note, started_at) VALUES (?,?,?,?)",
                         (CHAT_DESK, 'running', mask_phone(chat['title'])[:500], vn_iso()))
            conn.commit()
            return jsonify({'chat': chat, 'messages': messages})
        finally:
            conn.close()

    @app.route('/api/office/runner/chats/<int:chat_id>/messages', methods=['POST'])
    @require_agent
    def office_runner_message(chat_id):
        d = request.get_json(silent=True) or {}
        text = str(d.get('text') or '').strip()
        if d.get('role') not in ('assistant', 'progress', 'error') or not text:  # không cho giả tin của anh Cường
            return jsonify({'error': 'role hoặc nội dung không hợp lệ'}), 400
        conn = get_db()
        try:
            if not chat_or_none(conn, chat_id):
                return jsonify({'error': 'Không có cuộc chat này'}), 404
            add_message(conn, chat_id, d['role'], text[:20000])
            conn.commit()
        finally:
            conn.close()
        forward_to_telegram('message', chat_id, d['role'], text)
        return jsonify({'ok': True}), 201

    @app.route('/api/office/runner/chats/<int:chat_id>/files', methods=['POST'])
    @require_agent
    def office_runner_file(chat_id):
        d = request.get_json(silent=True) or {}
        name, content, kind = str(d.get('name') or '').strip(), d.get('content'), d.get('kind')
        if not name or len(name) > 160 or kind not in ('proposal', 'research') or not isinstance(content, str) or not content:
            return jsonify({'error': 'Thiếu tên, loại hoặc nội dung file'}), 400
        if len(content) > MAX_FILE_CHARS:
            return jsonify({'error': 'File quá lớn'}), 413
        conn = get_db()
        try:
            if not chat_or_none(conn, chat_id):
                return jsonify({'error': 'Không có cuộc chat này'}), 404
            version = 1 + (conn.execute('SELECT MAX(version) FROM agent_chat_files WHERE chat_id=? AND kind=?', (chat_id, kind)).fetchone()[0] or 0)
            cur = conn.execute('INSERT INTO agent_chat_files (chat_id, version, kind, name, content, created_at) VALUES (?,?,?,?,?,?)',
                               (chat_id, version, kind, name, content, vn_iso()))
            file_id = cur.lastrowid
            add_message(conn, chat_id, 'file', f'{name}, bản {version}', file_id=file_id)
            conn.commit()
        finally:
            conn.close()
        forward_to_telegram('file', chat_id, name, version)
        return jsonify({'ok': True, 'id': file_id, 'version': version}), 201

    @app.route('/api/office/runner/chats/<int:chat_id>/finish', methods=['POST'])
    @require_agent
    def office_runner_finish(chat_id):
        d = request.get_json(silent=True) or {}
        failed = bool(d.get('failed'))
        session_id = str(d.get('session_id') or '')
        if session_id and not re.fullmatch(r'[0-9a-fA-F-]{36}', session_id):
            return jsonify({'error': 'session_id không hợp lệ'}), 400
        try:
            tokens_in, tokens_out = max(0, int(d.get('tokens_in') or 0)), max(0, int(d.get('tokens_out') or 0))
        except (TypeError, ValueError):
            return jsonify({'error': 'Số token không hợp lệ'}), 400
        conn = get_db()
        try:
            chat = chat_or_none(conn, chat_id)
            if not chat:
                return jsonify({'error': 'Không có cuộc chat này'}), 404
            waiting = conn.execute("SELECT COUNT(*) FROM agent_chat_messages WHERE chat_id=? AND role='user' AND handled=0", (chat_id,)).fetchone()[0]
            status = 'queued' if waiting else 'error' if failed else 'idle'
            conn.execute('UPDATE agent_chats SET status=?, session_id=?, tokens_in=?, tokens_out=?, updated_at=? WHERE id=?',
                         (status, session_id or chat['session_id'], (chat['tokens_in'] or 0) + tokens_in,
                          (chat['tokens_out'] or 0) + tokens_out, vn_iso(), chat_id))
            conn.execute("UPDATE agent_runs SET status=?, note=?, tokens_in=?, tokens_out=?, ended_at=? WHERE id=(SELECT MAX(id) FROM agent_runs WHERE desk=? AND status='running')",
                         ('failed' if failed else 'done', mask_phone(d.get('note') or chat['title'])[:1000], tokens_in, tokens_out, vn_iso(), CHAT_DESK))
            has_file = conn.execute('SELECT COUNT(*) FROM agent_chat_files WHERE chat_id=?', (chat_id,)).fetchone()[0]
            if status == 'idle' and has_file:
                conn.execute("UPDATE agent_tasks SET status='done', result=?, done_at=? WHERE id=?",
                             (f'Đã có {has_file} file. Mở khung chat để xem.', vn_iso(), chat['task_id']))
            conn.commit()
        finally:
            conn.close()
        return jsonify({'ok': True})
