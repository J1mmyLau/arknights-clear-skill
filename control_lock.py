"""Serialize PlayTools input and atomically publish frames for observers."""
import fcntl
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / 'cache' / 'battle-input.lock'


def acquire():
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    handle = LOCK.open('a+')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        raise SystemExit('作战输入正在使用。请查看 screen.png；需要接管时先停止当前作业。')
    return handle


def publish(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)
