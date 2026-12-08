"""Continuously screen new logged openings. Run from the repository root on Windows."""
import argparse
import hashlib
import json
import msvcrt
import subprocess
import sys
import time
from pathlib import Path

from settler_screen import ROOT, screen_snapshot


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2), encoding="utf8")
    tmp.replace(path)


def single_plan(job, cost):
    plan = dict(version=1, settler_cost=cost, jobs=[job])
    plan["id"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:16]
    return plan


class Monitor:
    def __init__(self, root, cost=40):
        self.root = root
        self.folder = root / "continuous-screen"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.cost = cost
        self.offset = 0
        self.founded = None
        self.child = None

    def scan(self):
        log = self.root / "events.jsonl"
        if not log.exists():
            return
        if log.stat().st_size < self.offset:
            self.offset = 0
            self.founded = None
        with log.open("rb") as f:
            f.seek(self.offset)
            for line in f:
                if not line.endswith(b"\n"):
                    break
                e = json.loads(line)
                if e["stage"] == "loading":
                    self.founded = None
                elif e["stage"] == "founded":
                    self.founded = e
                elif (e["stage"] == "citizen_snapshot" and e.get("mode") == "in_place"
                      and self.founded and e["sha"] == self.founded["sha"]
                      and e["turn"] == self.founded["turn"]):
                    job = screen_snapshot(e, self.founded, self.cost)
                    if job:
                        plan = single_plan(job, self.cost)
                        directory = self.folder / plan["id"]
                        directory.mkdir(exist_ok=True)
                        path = directory / "plan.json"
                        if not path.exists():
                            write(path, plan)
                self.offset += len(line)

    def dispatch(self):
        if self.child and self.child.poll() is None:
            return "worker_running_or_waiting_for_game"
        frozen = self.root / "settler_screen.json"
        old = read(frozen) if frozen.exists() else {}
        covered = {single_plan(j, old["settler_cost"])["id"] for j in old.get("jobs", [])}
        for path in sorted(self.folder.glob("*/plan.json")):
            plan = read(path)
            if plan["id"] in covered or not plan["jobs"][0]["selected"]:
                continue
            report = path.with_name("settler_comparison.json")
            if report.exists() and all(len(p["completed"]) == 2 for p in read(report)["pairs"]):
                continue
            attempt = path.with_name("attempt.json")
            if attempt.exists() and time.time() - read(attempt)["started"] < 3600:
                continue
            # The paired runner takes the same queue.lock as the main training worker.
            with path.with_name("worker.log").open("ab") as output:
                self.child = subprocess.Popen(
                    [sys.executable, str(Path(__file__).with_name("multimap_loop.py")),
                     "--screen-plan", str(path), "--pairs-only"],
                    stdout=output, stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW)
            write(attempt, dict(started=time.time(), pid=self.child.pid))
            return "dispatched"
        return "watching"

    def tick(self):
        self.scan()
        state = self.dispatch()
        write(self.folder / "status.json", dict(checked=time.time(), state=state,
              byte_offset=self.offset, unique_plans=sum(1 for _ in self.folder.glob("*/plan.json"))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="scan and dispatch at most one job")
    args = parser.parse_args()
    monitor = Monitor(ROOT)
    with (monitor.folder / "monitor.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return
        while True:
            try:
                monitor.tick()
            except (OSError, ValueError, KeyError) as exc:
                write(monitor.folder / "status.json", dict(checked=time.time(), state="error", error=str(exc)))
                if args.once:
                    raise
            if args.once:
                return
            time.sleep(60)


if __name__ == "__main__":
    main()
