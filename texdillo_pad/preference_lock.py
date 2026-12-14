"""Bounded OS-owned locking for atomic preference transactions."""
from contextlib import contextmanager
import errno
import os
import time


@contextmanager
def preference_lock(path, timeout=2.0):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        deadline = time.monotonic() + timeout
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError("Preferences are busy; try saving again.") from error
                time.sleep(0.025)
        yield
    finally:
        # Closing the descriptor releases the OS lock even on process exit.
        os.close(fd)
