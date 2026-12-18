"""Hồ sơ bán hàng riêng tư và hàng việc; không tự gửi tin hay xác nhận tiền."""
from datetime import datetime, timedelta
import re
from flask import request, jsonify

STAGES = ('new', 'replied', 'interested', 'appointment', 'won', 'declined')


def contains_phone(values):
    return any(re.search(r'(?<!\w)(?:\+84|0)(?:[ .-]?\d){8,10}(?!\d)', str(v)) for v in values)


def work_queue(customers, approvals, links, now):
    by_id = {a['id']: a for a in approvals}
    linked = {x['approval_id'] for x in links}
    result = []
    for c in customers:
        stage = c['stage']
        if stage in ('won', 'declined'):
            continue
        items = [by_id[x['approval_id']] for x in links
                 if x['customer_id'] == c['id'] and x['approval_id'] in by_id]
        base = {'customer_id': c['id'], 'name': c['name'], 'customer_key': c['customer_key']}
        if stage in ('replied', 'interested', 'appointment'):
            result.append(dict(base, priority={'appointment': 100, 'interested': 95, 'replied': 90}[stage],
                               action='handoff', reason='Anh đã ghi nhận phản hồi; chuẩn bị bước tiếp theo, không tự follow-up.',
                               next_action=c['next_action']))
            for a in items:
                if a['status'] == 'approved' and (a.get('decided_at') or '') >= c['updated_at']:
                    result.append(dict(base, priority=85, action='send_approved', approval_id=a['id'],
                                       reason='Tin mới đã được anh duyệt sau khi ghi nhận phản hồi.'))
            continue
        active = [a for a in items if a['status'] in ('approved', 'pending', 'failed')]
        if active:
            for a in active:
                result.append(dict(base, priority={'approved': 85, 'failed': 80, 'pending': 60}[a['status']],
                                   action={'approved': 'send_approved', 'failed': 'resolve_failed', 'pending': 'review_pending'}[a['status']],
                                   approval_id=a['id'], reason='Xử lý thẻ hiện có, không tạo trùng.'))
            continue
        sent = sorted([a for a in items if a['status'] == 'sent' and a.get('sent_at')], key=lambda a: a['sent_at'])
        if sent:
            try:
                last = datetime.fromisoformat(sent[-1]['sent_at']).replace(tzinfo=None)
            except (ValueError, TypeError):
                continue
            if len(sent) < 2 and last + timedelta(days=2) <= now < last + timedelta(days=5):
                result.append(dict(base, priority=75, action='draft_followup', reason='Đã gửi thành công ít nhất 2 ngày; soạn tin chờ duyệt.'))
            elif last + timedelta(days=5) <= now:
                result.append(dict(base, priority=20, action='cool_down', reason='Không có phản hồi sau 5 ngày; dừng chủ động liên hệ.'))
        else:
            result.append(dict(base, priority=88 if c['intent'] == 'buying' else 30,
                               action='research', reason='Khách hỏi mua trước; chỉ cộng điểm phù hợp khi có bằng chứng.',
                               next_action=c['next_action']))
    for a in approvals:
        if a['id'] not in linked and a['kind'] in ('message', 'comment', 'post') and a['status'] in ('approved', 'failed', 'pending'):
            result.append({'approval_id': a['id'], 'priority': {'approved': 85, 'failed': 80, 'pending': 60}[a['status']],
                           'action': {'approved': 'send_approved', 'failed': 'resolve_failed', 'pending': 'review_pending'}[a['status']],
                           'reason': 'Thẻ chưa gắn hồ sơ; kiểm tra khách và ghi chú trước khi xử lý.'})
    return sorted(result, key=lambda x: (-x['priority'], x.get('customer_id', 0), x.get('approval_id', 0)))


def register_crm(app, get_db, require_agent, require_admin, vn_now, vn_iso):
    def rows(conn, sql, args=()):
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def snapshot(conn):
        customers = rows(conn, 'SELECT * FROM agent_customers ORDER BY id DESC')
        approvals = rows(conn, 'SELECT * FROM agent_approvals ORDER BY id')
        links = rows(conn, 'SELECT * FROM agent_customer_approvals')
        by_id = {a['id']: a for a in approvals}
        for c in customers:
            sent = [by_id[l['approval_id']]['sent_at'] for l in links
                    if l['customer_id'] == c['id'] and l['approval_id'] in by_id
                    and by_id[l['approval_id']]['status'] == 'sent' and by_id[l['approval_id']].get('sent_at')]
            c['last_sent_at'] = max(sent) if sent else None
        return {'customers': customers, 'links': links,
                'work_queue': work_queue(customers, approvals, links, vn_now())}
    @app.route('/api/agent/customers', methods=['GET', 'POST'])
    @require_agent
    def crm_customers():
        conn = get_db()
        try:
            if request.method == 'GET':
                return jsonify(snapshot(conn))
            d = request.get_json(silent=True) or {}
            key, name = str(d.get('customer_key', '')).strip(), str(d.get('name', '')).strip()
            if not key or len(key) > 160 or not name or len(name) > 160:
                return jsonify({'error': 'Cần mã khách duy nhất và tên (tối đa 160 ký tự)'}), 400
            if d.get('source', 'public') not in ('public', 'website', 'facebook', 'cnv') or d.get('intent', 'unknown') not in ('unknown', 'exploring', 'buying'):
                return jsonify({'error': 'Nguồn hoặc mức nhu cầu không hợp lệ'}), 400
            if any(k in d for k in ('phone', 'sdt', 'stage')):
                return jsonify({'error': 'Không nhập SĐT hoặc trạng thái phản hồi qua lệnh tạo hồ sơ'}), 400
            if d.get('source') == 'cnv' and contains_phone(d.values()):
                return jsonify({'error': 'Hồ sơ CNV chỉ dùng mã OD và SĐT che; giữ số đầy đủ trong CSV riêng tư'}), 400
            existing = conn.execute('SELECT id FROM agent_customers WHERE customer_key=?', (key,)).fetchone()
            if existing:
                return jsonify({'id': existing['id'], 'existing': True})
            conn.execute('INSERT INTO agent_customers (customer_key,name,source,intent,evidence,next_action,stage,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT (customer_key) DO NOTHING',
                               (key, name, d.get('source', 'public'), d.get('intent', 'unknown'), str(d.get('evidence', ''))[:6000], str(d.get('next_action', ''))[:1000], 'new', vn_iso(), vn_iso()))
            row = conn.execute('SELECT id FROM agent_customers WHERE customer_key=?', (key,)).fetchone()
            conn.commit()
            return jsonify({'id': row['id'], 'ok': True}), 201
        finally:
            conn.close()

    @app.route('/api/agent/customers/<int:cid>', methods=['PUT'])
    @require_agent
    def crm_update(cid):
        d = request.get_json(silent=True) or {}
        if set(d) - {'name', 'intent', 'evidence', 'next_action'}:
            return jsonify({'error': 'Chỉ cập nhật tên, nhu cầu, bằng chứng và bước tiếp theo'}), 400
        conn = get_db()
        try:
            c = conn.execute('SELECT * FROM agent_customers WHERE id=?', (cid,)).fetchone()
            if not c:
                return jsonify({'error': 'Không có khách'}), 404
            if c['source'] == 'cnv' and contains_phone(d.values()):
                return jsonify({'error': 'Không nhập SĐT đầy đủ cho khách CNV'}), 400
            name = str(d.get('name', c['name'])).strip()
            intent = d.get('intent', c['intent'])
            if not name or len(name) > 160 or intent not in ('unknown', 'exploring', 'buying'):
                return jsonify({'error': 'Tên hoặc nhu cầu không hợp lệ'}), 400
            conn.execute('UPDATE agent_customers SET name=?,intent=?,evidence=?,next_action=? WHERE id=?',
                         (name, intent, str(d.get('evidence', c['evidence']))[:6000], str(d.get('next_action', c['next_action']))[:1000], cid))
            # updated_at là mốc phản hồi để kiểm tra tin duyệt mới, không đổi khi sửa research.
            conn.commit()
            return jsonify({'ok': True})
        finally:
            conn.close()

    @app.route('/api/agent/customers/<int:cid>/feedback', methods=['POST'])
    @require_admin
    def crm_feedback(cid):
        d = request.get_json(silent=True) or {}
        if d.get('stage') not in STAGES:
            return jsonify({'error': 'Trạng thái không hợp lệ'}), 400
        conn = get_db()
        try:
            c = conn.execute('SELECT * FROM agent_customers WHERE id=?', (cid,)).fetchone()
            if not c:
                return jsonify({'error': 'Không có khách'}), 404
            if c['stage'] == 'declined' and d['stage'] != 'declined':
                return jsonify({'error': 'Khách đã từ chối: giữ dừng liên hệ, không mở lại tự động'}), 409
            if c['source'] == 'cnv' and contains_phone(d.values()):
                return jsonify({'error': 'Không ghi SĐT đầy đủ vào ghi chú khách CNV'}), 400
            stage, now = d['stage'], vn_iso()
            action = str(d.get('next_action', ''))[:1000]
            conn.execute('UPDATE agent_customers SET stage=?, next_action=?, updated_at=? WHERE id=?', (stage, action, now, cid))
            conn.execute('INSERT INTO agent_customer_events (customer_id,stage,note,created_at) VALUES (?,?,?,?)',
                         (cid, stage, str(d.get('note', ''))[:2000], now))
            # Thu hồi tin chưa gửi khi khách phản hồi/từ chối; tránh gửi nội dung cũ.
            if stage != 'new':
                conn.execute("UPDATE agent_approvals SET status='rejected', admin_note=?, decided_at=? WHERE id IN (SELECT approval_id FROM agent_customer_approvals WHERE customer_id=?) AND status IN ('pending','approved','failed')",
                             ('Dừng thẻ cũ: anh đã ghi nhận trạng thái khách ' + stage, now, cid))
            conn.commit()
            return jsonify({'ok': True, 'note': 'Chỉ ghi nhận tình trạng bán hàng; không xác nhận thanh toán hay doanh thu.'})
        finally:
            conn.close()

    @app.route('/api/agent/customers/<int:cid>/approvals', methods=['POST'])
    @require_agent
    def crm_link(cid):
        d = request.get_json(silent=True) or {}
        aid = d.get('approval_id')
        if not isinstance(aid, int) or isinstance(aid, bool):
            return jsonify({'error': 'Mã thẻ không hợp lệ'}), 400
        conn = get_db()
        try:
            c = conn.execute('SELECT * FROM agent_customers WHERE id=?', (cid,)).fetchone()
            a = conn.execute('SELECT * FROM agent_approvals WHERE id=?', (aid,)).fetchone()
            if not c or not a:
                return jsonify({'error': 'Không tìm thấy hồ sơ hoặc thẻ'}), 404
            if a['kind'] not in ('message', 'comment'):
                return jsonify({'error': 'Chỉ gắn tin nhắn hoặc bình luận cho khách'}), 400
            old = conn.execute('SELECT customer_id FROM agent_customer_approvals WHERE approval_id=?', (aid,)).fetchone()
            if old:
                return (jsonify({'ok': True}) if old['customer_id'] == cid else (jsonify({'error': 'Thẻ đã gắn khách khác'}), 409))
            if c['stage'] in ('won', 'declined') and a['status'] != 'sent':
                return jsonify({'error': 'Khách đã đóng; không thêm tin chủ động'}), 409
            conn.execute('INSERT INTO agent_customer_approvals (customer_id,approval_id) VALUES (?,?)', (cid, aid))
            conn.commit()
            return jsonify({'ok': True})
        finally:
            conn.close()

    @app.route('/api/agent/customers/<int:cid>/history')
    @require_agent
    def crm_history(cid):
        conn = get_db()
        try:
            return jsonify(rows(conn, 'SELECT * FROM agent_customer_events WHERE customer_id=? ORDER BY id DESC', (cid,)))
        finally:
            conn.close()

    return snapshot
