"""Wall clock limit for the synchronous Fedora CLI (main thread)."""
import signal
from contextlib import contextmanager


@contextmanager
def deadline(seconds):
    def expired(signum, frame):
        raise TimeoutError("presupuesto temporal agotado")
    old = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
