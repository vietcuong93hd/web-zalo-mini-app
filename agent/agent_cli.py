"""
CLI cho AI Sales Agent — gọi API /api/agent/* của zalominiapp.com.
Chỉ dùng thư viện chuẩn của Python, không cần pip install.

Cấu hình: agent/.env (không commit)
    AGENT_API_BASE=https://www.zalominiapp.com
    AGENT_TOKEN=<giống biến AGENT_TOKEN trên Railway>

Ví dụ:
    python agent/agent_cli.py state
    python agent/agent_cli.py leads
    python agent/agent_cli.py log "Đọc 3 gợi ý mới, trả lời 3"
    python agent/agent_cli.py log --private "Ghi chú nội bộ"
    python agent/agent_cli.py log --kind learn "Bài học: ..."
    python agent/agent_cli.py task-add "Tìm 10 chuỗi spa Hà Nội" --priority 80 --detail "..."
    python agent/agent_cli.py task-start 12
    python agent/agent_cli.py task-done 12 "Tìm được 8, 3 tiềm năng cao"
    python agent/agent_cli.py task-drop 12 "Không có dữ liệu công khai"
    python agent/agent_cli.py ledger ai_cost 166000 "Chi phí AI ngày 26/10"
    python agent/agent_cli.py approval-add --kind message --channel messenger --name "Spa ABC" --url "https://facebook.com/..." --content-file draft.txt --context-file research.txt
    python agent/agent_cli.py approvals approved
    python agent/agent_cli.py approval-sent 5
    python agent/agent_cli.py approval-failed 5 "Messenger chặn tin người lạ"
    python agent/agent_cli.py suggest-reply 3 considering "Ý hay, tôi sẽ đo nhu cầu trước"
    python agent/agent_cli.py kv status_line "Đang tìm khách ngành spa" next_run "14:00"
    python agent/agent_cli.py desk-tasks gpt-research
    python agent/agent_cli.py run-start gpt-research "Research 5 khách Odoo"
    python agent/agent_cli.py run-end gpt-research "Soạn 5 thẻ chờ duyệt"
    python agent/agent_cli.py run-end gpt-research "zalo-tool hết phiên" --failed
"""
import argparse, json, os, sys, urllib.request, urllib.error
from briefing import build_brief

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_env():
    path = os.path.join(HERE, '.env')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip())


_load_env()
BASE = os.environ.get('AGENT_API_BASE', 'https://www.zalominiapp.com').rstrip('/')
TOKEN = os.environ.get('AGENT_TOKEN', '')


def call(path, method='GET', body=None):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={'Content-Type': 'application/json', 'X-Agent-Token': TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        sys.exit(f'Lỗi {e.code} {path}: {e.read().decode("utf-8", "replace")}')
    except urllib.error.URLError as e:
        sys.exit(f'Không kết nối được {BASE}: {e.reason}')


def _read(path):
    with open(path, encoding='utf-8') as f:
        return f.read().strip()


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if not TOKEN:
        sys.exit('Thiếu AGENT_TOKEN — tạo file agent/.env (xem agent/.env.example)')

    p = argparse.ArgumentParser(description='AI Sales Agent CLI')
    sub = p.add_subparsers(dest='cmd', required=True)

    sub.add_parser('state')
    sub.add_parser('brief')
    sub.add_parser('customers')
    s = sub.add_parser('customer-add')
    s.add_argument('key'); s.add_argument('name')
    s.add_argument('--source', choices=['public','website','facebook','cnv'], default='public')
    s.add_argument('--intent', choices=['unknown','exploring','buying'], default='unknown')
    s.add_argument('--evidence-file'); s.add_argument('--next-action', default='')
    s = sub.add_parser('customer-link'); s.add_argument('id', type=int); s.add_argument('approval_id', type=int)
    s = sub.add_parser('customer-update'); s.add_argument('id', type=int)
    s.add_argument('--evidence-file'); s.add_argument('--next-action'); s.add_argument('--intent', choices=['unknown','exploring','buying'])
    sub.add_parser('leads')
    sub.add_parser('ledger-list')

    s = sub.add_parser('log'); s.add_argument('text'); s.add_argument('--kind', default='work', choices=['work', 'learn', 'money', 'note'])
    s.add_argument('--private', action='store_true')

    s = sub.add_parser('task-add'); s.add_argument('title'); s.add_argument('--detail', default=''); s.add_argument('--priority', type=int, default=50)
    s = sub.add_parser('task-start'); s.add_argument('id', type=int)
    s = sub.add_parser('task-done'); s.add_argument('id', type=int); s.add_argument('result')
    s = sub.add_parser('task-drop'); s.add_argument('id', type=int); s.add_argument('result')
    s = sub.add_parser('task-priority'); s.add_argument('id', type=int); s.add_argument('priority', type=int)

    s = sub.add_parser('ledger'); s.add_argument('kind', choices=['sale', 'other_income', 'spend', 'ai_cost'])
    s.add_argument('amount', type=int); s.add_argument('note', nargs='?', default='')

    s = sub.add_parser('approval-add')
    s.add_argument('--customer-id', type=int)
    s.add_argument('--kind', default='message', choices=['message', 'comment', 'post', 'deploy', 'other'])
    s.add_argument('--channel', default=''); s.add_argument('--name', default=''); s.add_argument('--url', default='')
    s.add_argument('--content', default=''); s.add_argument('--content-file')
    s.add_argument('--context', default=''); s.add_argument('--context-file')
    s = sub.add_parser('approvals'); s.add_argument('status', nargs='?', default='')
    s = sub.add_parser('approval-sent'); s.add_argument('id', type=int)
    s = sub.add_parser('approval-failed'); s.add_argument('id', type=int); s.add_argument('note')

    s = sub.add_parser('suggest-reply'); s.add_argument('id', type=int)
    s.add_argument('status', choices=['doing', 'considering', 'done', 'rejected']); s.add_argument('reply')

    s = sub.add_parser('kv'); s.add_argument('pairs', nargs='+', help='key value [key value ...]')

    s = sub.add_parser('desk-tasks'); s.add_argument('desk')
    s = sub.add_parser('run-start'); s.add_argument('desk'); s.add_argument('note', nargs='?', default='')
    s = sub.add_parser('run-end'); s.add_argument('desk'); s.add_argument('note', nargs='?', default='')
    s.add_argument('--failed', action='store_true')

    a = p.parse_args()
    c = a.cmd
    if c == 'state':
        out = call('/api/agent/state')
    elif c == 'brief':
        out = build_brief(call('/api/agent/state'))
    elif c == 'customers':
        out = call('/api/agent/customers')
    elif c == 'customer-add':
        out = call('/api/agent/customers', 'POST', {'customer_key':a.key, 'name':a.name, 'source':a.source, 'intent':a.intent, 'evidence':_read(a.evidence_file) if a.evidence_file else '', 'next_action':a.next_action})
    elif c == 'customer-link':
        out = call(f'/api/agent/customers/{a.id}/approvals', 'POST', {'approval_id':a.approval_id})
    elif c == 'customer-update':
        body = {}
        if a.evidence_file is not None: body['evidence'] = _read(a.evidence_file)
        if a.next_action is not None: body['next_action'] = a.next_action
        if a.intent is not None: body['intent'] = a.intent
        out = call(f'/api/agent/customers/{a.id}', 'PUT', body)
    elif c == 'leads':
        out = call('/api/agent/leads')
    elif c == 'ledger-list':
        out = call('/api/agent/ledger')
    elif c == 'log':
        out = call('/api/agent/log', 'POST', {'text': a.text, 'kind': a.kind, 'public': not a.private})
    elif c == 'task-add':
        out = call('/api/agent/tasks', 'POST', {'title': a.title, 'detail': a.detail, 'priority': a.priority})
    elif c == 'task-start':
        out = call(f'/api/agent/tasks/{a.id}', 'PUT', {'status': 'doing'})
    elif c == 'task-done':
        out = call(f'/api/agent/tasks/{a.id}', 'PUT', {'status': 'done', 'result': a.result})
    elif c == 'task-drop':
        out = call(f'/api/agent/tasks/{a.id}', 'PUT', {'status': 'dropped', 'result': a.result})
    elif c == 'task-priority':
        out = call(f'/api/agent/tasks/{a.id}', 'PUT', {'priority': a.priority})
    elif c == 'ledger':
        out = call('/api/agent/ledger', 'POST', {'kind': a.kind, 'amount': a.amount, 'note': a.note})
    elif c == 'approval-add':
        content = _read(a.content_file) if a.content_file else a.content
        context = _read(a.context_file) if a.context_file else a.context
        out = call('/api/agent/approvals', 'POST', {'kind': a.kind, 'channel': a.channel, 'target_name': a.name,
                                                    'target_url': a.url, 'content': content, 'context': context, 'customer_id': a.customer_id})
    elif c == 'approvals':
        out = call('/api/agent/approvals' + (f'?status={a.status}' if a.status else ''))
    elif c == 'approval-sent':
        out = call(f'/api/agent/approvals/{a.id}', 'PUT', {'status': 'sent'})
    elif c == 'approval-failed':
        out = call(f'/api/agent/approvals/{a.id}', 'PUT', {'status': 'failed', 'admin_note': a.note})
    elif c == 'suggest-reply':
        out = call(f'/api/agent/suggestions/{a.id}', 'PUT', {'status': a.status, 'reply': a.reply})
    elif c == 'kv':
        if len(a.pairs) % 2:
            sys.exit('kv cần cặp key value')
        out = call('/api/agent/kv', 'PUT', dict(zip(a.pairs[::2], a.pairs[1::2])))
    elif c == 'desk-tasks':
        out = call(f'/api/office/desks/{a.desk}/tasks')
    elif c == 'run-start':
        out = call(f'/api/office/desks/{a.desk}/runs', 'POST', {'note': a.note})
    elif c == 'run-end':
        out = call(f'/api/office/desks/{a.desk}/runs/current', 'PUT', {'status': 'failed' if a.failed else 'done', 'note': a.note})
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
