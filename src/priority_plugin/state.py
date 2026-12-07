"""Locked state access and atomic persistence."""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import tempfile


@contextlib.contextmanager
def locked_state(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'priority.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = directory / 'priority.json'
        if path.exists():
            with path.open() as stream:
                state = json.load(stream)
        else:
            state = {'enabled': False, 'priorities': {}}
        yield path, state


def save(path, state):
    fd, temporary = tempfile.mkstemp(prefix='.priority-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(state, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
