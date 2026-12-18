import ast
import functools
import importlib
import os
import gc
import sys
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from flask import Flask, request, jsonify, session
from agent_crm import register_crm, work_queue


class CRMTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / 'crm.db')
        self.app = Flask(__name__)
        self.app.secret_key = 'test'
        tree = ast.parse(Path('app.py').read_text(encoding='utf-8'))
        schema = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_AGENT_TABLES' for t in n.targets))
        conn = self.connect()
        for name in ('agent_customers','agent_customer_approvals','agent_customer_events','agent_approvals'):
            conn.execute(f'CREATE TABLE {name} (id INTEGER PRIMARY KEY AUTOINCREMENT, {schema[name]})')
        conn.commit(); conn.close()

        def auth(admin=False):
            def deco(f):
                @functools.wraps(f)
                def check(*args, **kwargs):
                    if session.get('admin') or (not admin and request.headers.get('X-Agent-Token') == 'test'):
                        return f(*args, **kwargs)
                    return jsonify({'error':'Unauthorized'}), 401
                return check
            return deco
        register_crm(self.app, self.connect, auth(), auth(True), lambda: datetime(2026,10,27,14), lambda:'2026-10-27T14:00:00+07:00')
        self.client = self.app.test_client()
        self.headers = {'X-Agent-Token':'test'}

    def connect(self):
        conn = sqlite3.connect(self.db); conn.row_factory = sqlite3.Row
        return conn

    def create(self, **extra):
        return self.client.post('/api/agent/customers',json={'customer_key':'OD-1','name':'Doanh nghiệp thử','source':'cnv',**extra},headers=self.headers)

    def approval(self, status='approved', sent_at=None):
        conn=self.connect()
        cur=conn.execute('INSERT INTO agent_approvals (kind,status,content,sent_at) VALUES (?,?,?,?)',('message',status,'Tin đã duyệt',sent_at))
        aid=cur.lastrowid;conn.commit();conn.close();return aid

    def test_private_access_and_admin_only_feedback(self):
        self.assertEqual(self.client.get('/api/agent/customers').status_code,401)
        cid=self.create().json['id']
        self.assertEqual(self.client.post(f'/api/agent/customers/{cid}/feedback',json={'stage':'won'},headers=self.headers).status_code,401)
        self.assertEqual(self.create(phone='0900000000').status_code,400)
        self.assertEqual(self.create(evidence='Gọi 0900 000 000').status_code,400)

    def test_duplicate_profile_and_link_cannot_move(self):
        cid=self.create().json['id']
        self.assertEqual(self.create().json['id'],cid)
        other=self.create(customer_key='OD-2').json['id'];aid=self.approval()
        path=f'/api/agent/customers/{cid}/approvals'
        self.assertEqual(self.client.post(path,json={'approval_id':aid},headers=self.headers).status_code,200)
        self.assertEqual(self.client.post(path,json={'approval_id':aid},headers=self.headers).status_code,200)
        self.assertEqual(self.client.post(f'/api/agent/customers/{other}/approvals',json={'approval_id':aid},headers=self.headers).status_code,409)

    def test_decline_revokes_old_cards_and_stops_queue(self):
        cid=self.create().json['id'];aid=self.approval()
        self.client.post(f'/api/agent/customers/{cid}/approvals',json={'approval_id':aid},headers=self.headers)
        with self.client.session_transaction() as s:s['admin']=True
        r=self.client.post(f'/api/agent/customers/{cid}/feedback',json={'stage':'declined','note':'Không liên hệ nữa'})
        self.assertEqual(r.status_code,200)
        conn=self.connect();self.assertEqual(conn.execute('SELECT status FROM agent_approvals WHERE id=?',(aid,)).fetchone()[0],'rejected');conn.close()
        self.assertEqual(self.client.get('/api/agent/customers',headers=self.headers).json['work_queue'],[])
        self.assertEqual(len(self.client.get(f'/api/agent/customers/{cid}/history',headers=self.headers).json),1)
        self.assertEqual(self.client.post(f'/api/agent/customers/{cid}/approvals',json={'approval_id':self.approval()},headers=self.headers).status_code,409)
        self.assertEqual(self.client.post(f'/api/agent/customers/{cid}/feedback',json={'stage':'new'}).status_code,409)

    def test_followup_uses_successful_send_and_max_two_touches(self):
        cid=self.create().json['id'];aid=self.approval('sent','2026-10-25T13:00:00+07:00')
        self.client.post(f'/api/agent/customers/{cid}/approvals',json={'approval_id':aid},headers=self.headers)
        queue=lambda:self.client.get('/api/agent/customers',headers=self.headers).json['work_queue']
        self.assertEqual(queue()[0]['action'],'draft_followup')
        second=self.approval('sent','2026-10-26T13:00:00+07:00')
        self.client.post(f'/api/agent/customers/{cid}/approvals',json={'approval_id':second},headers=self.headers)
        self.assertEqual(queue(),[])

    def test_reply_stops_followup_and_prioritizes_handoff(self):
        cid=self.create().json['id'];aid=self.approval('sent','2026-10-25T13:00:00+07:00')
        self.client.post(f'/api/agent/customers/{cid}/approvals',json={'approval_id':aid},headers=self.headers)
        with self.client.session_transaction() as s:s['admin']=True
        self.client.post(f'/api/agent/customers/{cid}/feedback',json={'stage':'interested','next_action':'Hẹn anh gọi'})
        q=self.client.get('/api/agent/customers',headers=self.headers).json['work_queue']
        self.assertEqual(q[0]['action'],'handoff');self.assertEqual(q[0]['next_action'],'Hẹn anh gọi')

    def test_buying_customer_before_cold_research(self):
        self.create();self.create(customer_key='web-1',intent='buying')
        q=self.client.get('/api/agent/customers',headers=self.headers).json['work_queue']
        self.assertEqual(q[0]['customer_key'],'web-1')

    def test_research_update_preserves_response_state_and_blocks_phone(self):
        cid=self.create().json['id']
        path=f'/api/agent/customers/{cid}'
        self.assertEqual(self.client.put(path,json={'stage':'won'},headers=self.headers).status_code,400)
        self.assertEqual(self.client.put(path,json={'evidence':'0900 000 000'},headers=self.headers).status_code,400)
        self.assertEqual(self.client.put(path,json={'intent':'buying','next_action':'Xin anh duyệt đề xuất'},headers=self.headers).status_code,200)
        c=self.client.get('/api/agent/customers',headers=self.headers).json['customers'][0]
        self.assertEqual(c['stage'],'new');self.assertEqual(c['intent'],'buying')


class FullAppCRMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.cwd=os.getcwd()
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        os.chdir(cls.tmp.name)
        with patch.dict(os.environ, {'DATABASE_URL':'','AGENT_TOKEN':'test','SECRET_KEY':'test'}):
            spec=importlib.util.spec_from_file_location('crm_test_app', Path(__file__).resolve().with_name('app.py'))
            cls.module=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.module)
        cls.old_path=cls.module._DB_PATH
        cls.old_token=cls.module.AGENT_TOKEN
        cls.module._DB_PATH=str(Path(cls.tmp.name)/'crm-integration.db')
        cls.module.AGENT_TOKEN='test'
        cls.module.init_db();cls.module._init_agent()
        cls.client=cls.module.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.module._DB_PATH=cls.old_path;cls.module.AGENT_TOKEN=cls.old_token
        os.chdir(cls.cwd);gc.collect();cls.tmp.cleanup()

    def test_approval_link_dedup_and_decline_guard_in_real_app(self):
        h={'X-Agent-Token':'test'}
        c=self.client.post('/api/agent/customers',json={'customer_key':'integration-1','name':'Doanh nghiệp thử'},headers=h)
        self.assertEqual(c.status_code,201);cid=c.json['id']
        body={'customer_id':cid,'kind':'message','channel':'zalo','content':'Tin riêng chờ duyệt'}
        a=self.client.post('/api/agent/approvals',json=body,headers=h)
        self.assertEqual(a.status_code,201);aid=a.json['id']
        self.assertEqual(self.client.post('/api/agent/approvals',json=body,headers=h).status_code,409)
        self.assertEqual(self.client.put(f'/api/agent/approvals/{aid}',json={'status':'approved'},headers=h).status_code,403)
        with self.client.session_transaction() as s:s['admin_logged_in']=True;s['user_role']='admin'
        self.assertEqual(self.client.put(f'/api/agent/approvals/{aid}',json={'status':'approved'}).status_code,200)
        self.assertEqual(self.client.post(f'/api/agent/customers/{cid}/feedback',json={'stage':'declined'}).status_code,200)
        self.assertEqual(self.client.put(f'/api/agent/approvals/{aid}',json={'status':'sent'},headers=h).status_code,409)
        self.assertEqual(self.client.put(f'/api/agent/approvals/{aid}',json={'status':'approved'}).status_code,409)
        self.assertEqual(self.client.post('/api/agent/approvals',json=body,headers=h).status_code,409)
        state=self.client.get('/api/agent/state',headers=h).json
        self.assertIn('crm',state)
        self.assertFalse(any(x.get('customer_id')==cid for x in state['crm']['work_queue']))


if __name__ == '__main__':unittest.main()
