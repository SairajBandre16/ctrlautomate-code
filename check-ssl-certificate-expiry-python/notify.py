"""Run cert_check.py and post a Discord alert when any certificate needs attention."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

WEBHOOK = os.environ["DISCORD_WEBHOOK_URL"]  # keep it in .env or a CI secret, never in code
ICON = {"WARN": "🟡", "CRITICAL": "🔴", "ERROR": "⚫"}

checker = Path(__file__).with_name("cert_check.py")  # works from cron's working directory too
run = subprocess.run([sys.executable, checker, "--json", *sys.argv[1:]], capture_output=True, text=True)
try:
    results = json.loads(run.stdout)
except json.JSONDecodeError:  # usage error or crash: exit code 2 or 1 would look like CRITICAL or WARN
    sys.exit(f"cert_check.py failed (exit {run.returncode}):\n{run.stderr}")
bad = [r for r in results if r["status"] != "OK"]
if not bad:
    sys.exit(0)  # all good, stay quiet

lines = [f"{ICON[r['status']]} **{r['target']}**: " + (
    f"{r['days_left']:.0f} days left" if r["days_left"] is not None else "not checked")
    + (f" ({r['problem']})" if r["problem"] else "") for r in bad]
body = json.dumps({"content": "TLS certificate check\n" + "\n".join(lines)[:1900]}).encode()
req = urllib.request.Request(WEBHOOK, data=body, headers={"Content-Type": "application/json",
                                                          "User-Agent": "cert-check/1.0"})
with urllib.request.urlopen(req, timeout=10) as resp:
    print(f"alert sent for {len(bad)} host(s), HTTP {resp.status}")
sys.exit(run.returncode)
