"""Alert when CPU, memory, swap or disk stay above a limit. Run it every minute from cron.

Usage: python monitor.py --disk / --disk /var/lib/docker --cpu 90 --memory 85 --for 3
Exit code: 0 when everything is fine, 1 while any alert is active.
"""
import argparse
import json
import os
import socket
import sys
import urllib.request
from pathlib import Path

import psutil

STATE_FILE = Path(os.environ.get("MONITOR_STATE", Path(__file__).with_name("monitor_state.json")))
WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")  # optional: print alerts when it is not set
RECOVER_MARGIN = 5  # a metric must drop 5 points below its limit to count as resolved


def cgroup_memory() -> tuple[int, int] | None:
    """(used, limit) in bytes when this process has a cgroup memory limit, else None.

    psutil reads /proc/meminfo, which shows the whole machine, not a container's limit.
    """
    for line in Path("/proc/self/cgroup").read_text().splitlines():
        _, controllers, path = line.split(":", 2)
        if controllers == "":  # cgroup v2
            base, limit_f, used_f, stat_key = Path("/sys/fs/cgroup", path.lstrip("/")), "memory.max", "memory.current", "inactive_file"
        elif "memory" in controllers.split(","):  # cgroup v1
            base, limit_f, used_f, stat_key = Path("/sys/fs/cgroup/memory", path.lstrip("/")), "memory.limit_in_bytes", "memory.usage_in_bytes", "total_inactive_file"
        else:
            continue
        try:
            raw = (base / limit_f).read_text().strip()
            if raw == "max" or int(raw) >= psutil.virtual_memory().total:
                continue  # no limit, or a limit above the machine's RAM
            stat = dict(l.split() for l in (base / "memory.stat").read_text().splitlines())
            used = int((base / used_f).read_text()) - int(stat.get(stat_key, 0))  # minus reclaimable page cache
            return used, int(raw)
        except (OSError, ValueError):
            continue
    return None


def top_processes(by: str, n: int = 3) -> str:
    rows = []
    for p in psutil.process_iter(["name", "memory_info"]):  # same cached objects as in read_metrics()
        try:
            value = p.cpu_percent(None) if by == "cpu" else p.info["memory_info"].rss / 2**20
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        rows.append((value, f"{p.info['name']} ({p.pid})"))
    rows.sort(reverse=True)
    unit = "%" if by == "cpu" else " MB"
    return ", ".join(f"{name} {value:.0f}{unit}" for value, name in rows[:n])


def read_metrics(disks: list[str], sample: float) -> dict[str, float]:
    for p in psutil.process_iter():  # prime per-process CPU counters for top_processes("cpu")
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    metrics = {"cpu": psutil.cpu_percent(interval=sample)}  # blocks for `sample` seconds
    limited = cgroup_memory()
    metrics["memory"] = 100 * limited[0] / limited[1] if limited else psutil.virtual_memory().percent
    metrics["swap"] = psutil.swap_memory().percent  # 0.0 when there is no swap
    for path in disks:
        metrics[f"disk {path}"] = psutil.disk_usage(path).percent
    return metrics


def limit_for(name: str, args: argparse.Namespace) -> float:
    return args.disk_limit if name.startswith("disk") else getattr(args, name)


def send(text: str) -> bool:
    """Print the alert and post it to Discord. False if the post failed, so the next run retries."""
    print(text)
    if not WEBHOOK:
        return True
    body = json.dumps({"content": text[:1900]}).encode()  # Discord caps messages at 2,000 chars
    req = urllib.request.Request(WEBHOOK, data=body, headers={"Content-Type": "application/json",
                                                              "User-Agent": "monitor/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"  sent, HTTP {resp.status}")
        return True
    except OSError as exc:  # URLError, HTTPError and timeouts are all OSError subclasses
        print(f"  not sent: {exc}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Alert on high CPU, memory, swap or disk usage.")
    parser.add_argument("--disk", action="append", help="mount point to check (repeatable), default /")
    parser.add_argument("--cpu", type=float, default=90, help="CPU percent limit")
    parser.add_argument("--memory", type=float, default=85, help="memory percent limit")
    parser.add_argument("--swap", type=float, default=50, help="swap percent limit")
    parser.add_argument("--disk-limit", type=float, default=90, help="disk percent limit")
    parser.add_argument("--for", dest="runs", type=int, default=3, help="alert after this many runs in a row")
    parser.add_argument("--sample", type=float, default=2, help="seconds to measure CPU over")
    args = parser.parse_args()

    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    metrics = read_metrics(args.disk or ["/"], args.sample)
    host = socket.gethostname()

    for name, value in metrics.items():
        limit = limit_for(name, args)
        s = state.setdefault(name, {"over": 0, "alerting": False})
        s["over"] = s["over"] + 1 if value >= limit else 0
        if not s["alerting"] and s["over"] >= args.runs:
            extra = f"\n  top: {top_processes(name)}" if name in ("cpu", "memory") else ""
            s["alerting"] = send(f"🔴 {host}: {name} at {value:.0f}% (limit {limit:.0f}%) for {s['over']} check(s){extra}")
        elif s["alerting"] and value < limit - RECOVER_MARGIN:
            s["alerting"] = not send(f"🟢 {host}: {name} back to {value:.0f}%")

    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(STATE_FILE)  # atomic, so a crash never leaves half a state file
    print(" | ".join(f"{k} {v:.1f}%" for k, v in metrics.items()))
    return 1 if any(state[n]["alerting"] or state[n]["over"] >= args.runs for n in metrics) else 0


if __name__ == "__main__":
    sys.exit(main())
