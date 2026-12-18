"""Tự bật Zalo Tool khi đăng nhập Windows (chạy ẩn bằng pyw, do Task Scheduler "Zalo Tool tu bat" gọi).
Nếu cổng 3005 đã có tiến trình nghe thì thôi, không bật trùng."""
import os, shutil, socket, subprocess, time

tool_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dang_chay():
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', 3005)) == 0


time.sleep(20)  # chờ mạng sẵn sàng sau khi đăng nhập
if not dang_chay():
    node = shutil.which('node') or r'C:\Program Files\nodejs\node.exe'
    env = {k: v for k, v in os.environ.items()
           if k not in ('PORT', 'SECRET_KEY', 'APP_USER', 'APP_PASSWORD', 'DIRECT_DAILY_LIMIT')}
    os.makedirs(os.path.join(tool_dir, 'data'), exist_ok=True)
    log = open(os.path.join(tool_dir, 'data', 'server.log'), 'ab')
    log.write(b'\n[tu-bat] bat cung Windows\n')
    log.flush()
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    subprocess.Popen([node, '--env-file-if-exists=.env', '--disable-warning=ExperimentalWarning', 'src/server.js'],
                     cwd=tool_dir, env=env, stdout=log, stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL, creationflags=flags)
