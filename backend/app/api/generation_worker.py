"""Bounded, in-memory credential handoff over the durable SQLite job ledger.

Credentials stay in this process. Workers drain and retire while holding the
same lock as submit, so a new item cannot end up behind an exiting worker.
No automatic replay after cancellation or restart.
"""
import asyncio
from collections import deque
import threading
import time


class GenerationWorker:
    def __init__(self, app, run, capacity=2):
        if capacity < 1:
            raise ValueError('worker capacity must be positive')
        self.app, self.run, self.capacity = app, run, capacity
        self.waiting = deque()
        self.lock = threading.Lock()
        self.closed = False
        self.threads = set()
        self.active = {}

    def submit(self, uid, job_id, request, key):
        with self.lock:
            if self.closed or len(self.waiting) >= self.capacity:
                return False
            self.waiting.append((uid, job_id, request, key))
            if len(self.threads) < self.capacity:
                thread = threading.Thread(target=self._work, name='campus-generation', daemon=True)
                self.threads.add(thread)
                try:
                    thread.start()
                except RuntimeError:
                    self.threads.remove(thread)
                    self.waiting.pop()
                    return False
            return True

    async def _execute(self, uid, job_id, request, key):
        with self.lock:
            if self.closed:
                self.app.state.v5_database.job_phase(job_id, 'failed', 'PROCESS_STOPPED', reason='cancelled')
                return
            self.active[job_id] = (asyncio.get_running_loop(), asyncio.current_task())
        try:
            await self.run(self.app, uid, job_id, request, key)
        finally:
            with self.lock:
                self.active.pop(job_id, None)

    def _work(self):
        while True:
            with self.lock:
                if not self.waiting:
                    self.threads.remove(threading.current_thread())
                    return
                item = self.waiting.popleft()
            try:
                # asyncio.run drains synchronous adapters before freeing the slot.
                asyncio.run(self._execute(*item))
            except asyncio.CancelledError:
                pass
            except Exception:
                self.app.state.v5_database.job_phase(
                    item[1], 'unknown', 'MODEL_OUTCOME_UNKNOWN', reason='internal',
                    expected=('pending', 'generating', 'validating'))
            finally:
                item = None

    def close(self, timeout=2):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            threads = tuple(self.threads)
            for job_id, (loop, task) in self.active.items():
                self.app.state.v5_database.job_phase(
                    job_id, 'unknown', 'MODEL_OUTCOME_UNKNOWN', reason='cancelled',
                    expected=('pending', 'generating', 'validating'))
                loop.call_soon_threadsafe(task.cancel)
            while self.waiting:
                job_id = self.waiting.popleft()[1]
                self.app.state.v5_database.job_phase(job_id, 'failed', 'PROCESS_STOPPED', reason='cancelled')
        deadline = time.monotonic() + timeout
        for thread in threads:
            thread.join(max(0, deadline - time.monotonic()))
