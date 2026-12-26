"""Warn on Discord when a disk is getting full."""
import shutil
import sys

from discord_alert import alert_on_failure, embed, send

THRESHOLD = 0.90  # warn above 90% used

with alert_on_failure("disk check"):
    for mount in sys.argv[1:] or ["/"]:
        usage = shutil.disk_usage(mount)
        used = usage.used / usage.total
        print(f"{mount}: {used:.0%} used, {usage.free / 1e9:.1f} GB free")
        if used >= THRESHOLD:
            send(embeds=[embed(f"Disk almost full: {mount}", level="warn", fields={
                "Used": f"{used:.0%}", "Free": f"{usage.free / 1e9:.1f} GB", "Total": f"{usage.total / 1e9:.0f} GB",
            })])
