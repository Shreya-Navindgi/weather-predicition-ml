"""Write flow-log lines (C9 plus run, trace, block and step) to logs/flow.jsonl.

Copy this file into your src/. Use it like this:

    from flowlog import FlowLog
    log = FlowLog(app="attendance")                 # B8 Telemetry, step 2: one writer for every block
    trace = log.new_trace("f")                      # one ID per unit of work: a frame, a request, a file
    log.event(trace, "B5", 2, "match", {"best_id": "P02", "distance": 0.41}, duration_ms=3)
    log.event(trace, "B1", 1, "camera_open_failed", {"index": 0}, error="camera 0 could not be opened")

counts takes numbers and IDs only (P02, f-000412). Never names or free text.
Before you commit logs/flow.sample.jsonl, scrub it and run dossier_check.py with --deny.
"""
import json
import os
import time
from datetime import datetime


class FlowLog:
    def __init__(self, app, path="logs/flow.jsonl"):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.app = app
        self.run = "r-" + datetime.now().strftime("%Y%m%d-%H%M%S")  # one ID per program start
        self._fh = open(path, "a", encoding="utf-8", buffering=1)     # line-buffered: a crash keeps the lines
        self._n = 0

    def new_trace(self, prefix="t"):
        self._n += 1
        return f"{prefix}-{self._n:06d}"

    def event(self, trace, block, step, event, counts=None, duration_ms=0, error=None):
        row = {"ts": datetime.now().astimezone().isoformat(timespec="milliseconds"), "app": self.app,
               "run": self.run, "trace": trace, "block": block, "step": step, "event": event,
               "counts": counts or {}, "duration_ms": round(duration_ms, 1), "error": error}
        self._fh.write(json.dumps(row, separators=(",", ":")) + "\n")

    def timer(self):
        """t = log.timer(); ...work...; log.event(..., duration_ms=t())"""
        start = time.perf_counter()
        return lambda: (time.perf_counter() - start) * 1000

    def close(self):
        self._fh.close()
