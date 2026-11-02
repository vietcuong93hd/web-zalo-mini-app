import ast
import functools
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, session
from agent_office import DESKS, desk_state, mask_phone, next_slot, prev_slot, register_office

NOW = datetime(2026, 11, 2, 15, 0)
ISO = '2026-11-02T15:00:00+07:00'
DESK = next(d for d in DESKS if d['id'] == 'claude-san-khach')  # lịch 10:00, 16:00
ON_CALL = next(d for d in DESKS if d['id'] == 'sp-lam')
OFF = next(d for d in DESKS if d['id'] == 'truc-tin')


def run(status, started='2026-11-02T14:30:00+07:00', note=''):
    return {'status': status, 'started_at': started, 'note': note}


class DeskStateTests(unittest.TestCase):
    def test_running_goes_stale(self):
        self.assertEqual(desk_state(DESK, run('running', note='Tìm khách'), NOW), ('working', 'Tìm khách'))
        self.assertEqual(desk_state(DESK, run('running', '2026-11-02T13:30:00+07:00'), NOW)[0], 'unknown')

    def test_no_report_is_unknown_not_waiting(self):
        self.assertEqual(desk_state(DESK, None, NOW)[0], 'unknown')
        self.assertEqual(desk_state(DESK, run('abandoned'), NOW)[0], 'unknown')

    def test_done_waits_until_a_slot_is_missed(self):
        self.assertEqual(desk_state(DESK, run('done', '2026-11-02T10:00:30+07:00'), NOW)[0], 'waiting')
        state, detail = desk_state(DESK, run('done', '2026-11-01T16:00:00+07:00'), NOW)
        self.assertEqual(state, 'unknown')
        self.assertIn('10:00', detail)

    def test_failed_off_and_on_call(self):
        self.assertEqual(desk_state(DESK, run('failed', '2026-11-02T10:00:00+07:00', 'Captcha'), NOW), ('error', 'Captcha'))
        self.assertEqual(desk_state(OFF, None, NOW)[0], 'off')
        self.assertEqual(desk_state(ON_CALL, None, NOW)[0], 'on_call')

    def test_slots_cross_midnight(self):
        self.assertEqual(next_slot(('10:00', '16:00'), datetime(2026, 11, 2, 17)), datetime(2026, 11, 3, 10))
        self.assertEqual(prev_slot(('10:00', '16:00'), datetime(2026, 11, 2, 9)), datetime(2026, 11, 1, 16))

    def test_mask_phone(self):
        self.assertEqual(mask_phone('Gọi 0912 345 678 nhé'), 'Gọi [đã che SĐT] nhé')


class OfficeApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / 'office.db')
        self.app = Flask(__name__)
        self.app.secret_key = 'test'
        tree = ast.parse(Path('app.py').read_text(encoding='utf-8'))
        schema = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_AGENT_TABLES' for t in n.targets))
        conn = self.connect()
        for name in ('agent_tasks', 'agent_runs', 'agent_approvals', 'agent_kv', 'agent_log'):
            conn.execute(f'CREATE TABLE {name} (id INTEGER PRIMARY KEY AUTOINCREMENT, {schema[name]})')
        conn.execute('CREATE TABLE audit_leads (id INTEGER PRIMARY KEY, created_at TEXT)')
        conn.execute('CREATE TABLE leads (id INTEGER PRIMARY KEY, created_at TEXT)')
        conn.commit(); conn.close()

        def auth(admin=False):
            def deco(f):
                @functools.wraps(f)
                def check(*args, **kwargs):
                    if session.get('admin') or (not admin and request.headers.get('X-Agent-Token') == 'test'):
                        return f(*args, **kwargs)
                    return jsonify({'error': 'Unauthorized'}), 401
                return check
            return deco
        register_office(self.app, self.connect, auth(), auth(True), lambda: NOW, lambda: ISO,
                        lambda conn: {'sale': 0, 'other_income': 0, 'unverified_income': 0})
        self.client = self.app.test_client()
        self.agent = {'X-Agent-Token': 'test'}

    def connect(self):
        conn = sqlite3.connect(self.db); conn.row_factory = sqlite3.Row
        return conn

    def login(self):
        with self.client.session_transaction() as s:
            s['admin'] = True

    def assign(self, **extra):
        return self.client.post('/api/office/tasks', json={'assignee': 'gpt-research', 'title': 'Tìm 5 khách', 'priority': 90, **extra})

    def test_access(self):
        self.assertEqual(self.client.get('/api/office').status_code, 401)
        self.assertEqual(self.client.get('/api/office', headers=self.agent).status_code, 401)
        self.assertEqual(self.assign().status_code, 401)
        self.assertEqual(self.client.get('/admin/office').status_code, 401)
        self.assertEqual(self.client.post('/api/office/desks/gpt-research/runs', json={}).status_code, 401)

    def test_works_before_crm_is_deployed(self):
        self.login()
        boss = self.client.get('/api/office').json['boss']
        self.assertFalse(boss['crm_ready'])
        self.assertEqual(boss['handoffs'], [])

    def test_assign_validation(self):
        self.login()
        self.assertEqual(self.assign(assignee='sp-lam').status_code, 400)
        self.assertEqual(self.assign(title='  ').status_code, 400)
        self.assertEqual(self.assign(priority=999).status_code, 400)

    def test_desk_receives_own_and_shared_tasks_only(self):
        self.login()
        self.assertEqual(self.assign().status_code, 201)
        self.assertEqual(self.assign(assignee='gpt-noi-dung', title='Viết bài').status_code, 201)
        conn = self.connect()
        conn.execute("INSERT INTO agent_tasks (title, status, priority) VALUES ('Việc chung', 'todo', 99)")
        conn.commit(); conn.close()
        rows = self.client.get('/api/office/desks/gpt-research/tasks', headers=self.agent).json
        self.assertEqual([r['title'] for r in rows], ['Tìm 5 khách', 'Việc chung'])
        self.assertEqual(rows[0]['created_by'], 'admin')

    def test_run_cycle_updates_desk(self):
        url = '/api/office/desks/gpt-research/runs'
        self.assertEqual(self.client.post('/api/office/desks/khong-co/runs', json={}, headers=self.agent).status_code, 404)
        self.assertEqual(self.client.post(url, json={'note': 'Gọi 0912345678'}, headers=self.agent).status_code, 201)
        self.login()
        desk = next(d for d in self.client.get('/api/office').json['desks'] if d['id'] == 'gpt-research')
        self.assertEqual(desk['state'], 'working')
        self.assertNotIn('0912345678', desk['state_detail'])
        self.assertEqual(self.client.post(url, json={'note': 'Lượt mới'}, headers=self.agent).status_code, 201)
        self.assertEqual(self.client.put(url + '/current', json={'status': 'failed', 'note': 'Lỗi tool'}, headers=self.agent).status_code, 200)
        self.assertEqual(self.client.put(url + '/current', json={'status': 'done'}, headers=self.agent).status_code, 404)
        desk = next(d for d in self.client.get('/api/office').json['desks'] if d['id'] == 'gpt-research')
        self.assertEqual((desk['state'], desk['state_detail']), ('error', 'Lỗi tool'))
        self.assertEqual([r['status'] for r in desk['runs']], ['failed', 'abandoned'])


if __name__ == '__main__':
    unittest.main()
