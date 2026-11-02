"""Văn phòng AI: bàn làm việc, lượt chạy agent tự báo và giao việc đúng người; không gửi tin hay xác nhận tiền."""
from datetime import datetime, timedelta
import re
from flask import request, jsonify, send_from_directory

STALE_MINUTES = 60  # lượt tối đa ~30 phút; quá 60 phút không báo kết thúc thì không coi là đang làm
PRIORITIES = (30, 60, 90)
STATE_LABELS = {'working': 'Đang làm', 'waiting': 'Chờ lượt', 'on_call': 'Chờ được gọi',
                'off': 'Đang nghỉ', 'error': 'Lỗi', 'unknown': 'Không rõ'}
# Lịch phải khớp agent/PHAN-VIEC-CLAUDE-GPT.md; đổi lịch thì sửa ở đây
DESKS = (
    {'id': 'gpt-dieu-phoi', 'name': 'Điều phối', 'engine': 'GPT', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('08:30', '14:00', '20:30'), 'mission': 'Xếp việc, xử lý lead web, gửi tin Zalo đã duyệt, báo cáo ngày'},
    {'id': 'gpt-research', 'name': 'Research', 'engine': 'GPT', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('08:30', '14:00'), 'mission': 'Nghiên cứu khách Odoo và lead Facebook, soạn thẻ chờ duyệt'},
    {'id': 'claude-san-khach', 'name': 'Săn khách', 'engine': 'Claude', 'room': 'sales', 'mode': 'scheduled', 'assignable': True,
     'slots': ('10:00', '16:00'), 'mission': 'Tìm khách trên Facebook, gửi và đăng nội dung đã duyệt'},
    {'id': 'gpt-noi-dung', 'name': 'Nội dung', 'engine': 'GPT', 'room': 'content', 'mode': 'scheduled', 'assignable': True,
     'slots': ('14:00',), 'mission': 'Soạn bài Fanpage, blog SEO, phân tích tuần'},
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


def desk_state(desk, run, now):
    """Trạng thái lấy từ báo cáo thật; thiếu báo cáo thì nói không rõ, không suy đoán."""
    if run and run['status'] == 'running':
        started = parse_time(run['started_at'])
        if now - started < timedelta(minutes=STALE_MINUTES):
            return 'working', run.get('note') or ''
        return 'unknown', f'Báo bắt đầu lúc {started:%H:%M %d/%m}, chưa thấy báo kết thúc'
    if desk['mode'] == 'off':
        return 'off', ''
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


def register_office(app, get_db, require_agent, require_admin, vn_now, vn_iso, ledger_totals, crm_snapshot=None):
    def rows(conn, sql, args=()):
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def count(conn, sql, args=()):
        return conn.execute(sql, args).fetchone()[0]

    def desks_view(conn, now):
        runs = rows(conn, 'SELECT * FROM agent_runs ORDER BY id DESC LIMIT 300')
        tasks = rows(conn, "SELECT * FROM agent_tasks WHERE status IN ('todo','doing') OR done_at IS NOT NULL ORDER BY id DESC LIMIT 300")
        result = []
        for desk in DESKS:
            history = [r for r in runs if r['desk'] == desk['id']][:5]
            state, detail = desk_state(desk, history[0] if history else None, now)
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
                },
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
