import logging
import threading

from app.core.config import settings
from app.services.circulation_service import scan_due_items

logger = logging.getLogger("circulation")
_stop = threading.Event()
_thread: threading.Thread | None = None


def start():
    global _thread
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()

    def run():
        while not _stop.wait(1):
            try:
                logger.info("到期拾物扫描完成: %s", scan_due_items())
            except Exception:
                logger.exception("到期拾物扫描失败，将在下一周期重试")
            if _stop.wait(max(1, settings.CIRCULATION_INTERVAL_SECONDS)):
                break

    _thread = threading.Thread(target=run, name="circulation-worker", daemon=True)
    _thread.start()


def stop():
    _stop.set()
    if _thread is not None:
        _thread.join(timeout=10)
