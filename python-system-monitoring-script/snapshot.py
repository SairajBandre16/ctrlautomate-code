"""Print a one-screen health snapshot of this machine."""
import psutil

GB = 1024**3
cpu = psutil.cpu_percent(interval=1)  # the first call without an interval always returns 0.0
mem = psutil.virtual_memory()
swap = psutil.swap_memory()
load1, load5, load15 = psutil.getloadavg()

print(f"CPU     {cpu:5.1f}%  on {psutil.cpu_count()} logical cores, load {load1:.2f} {load5:.2f} {load15:.2f}")
print(f"Memory  {mem.percent:5.1f}%  {mem.available / GB:.1f} GB available of {mem.total / GB:.1f} GB")
print(f"Swap    {swap.percent:5.1f}%  {swap.used / GB:.1f} GB used of {swap.total / GB:.1f} GB")
for part in psutil.disk_partitions():
    if "ro" in part.opts.split(","):
        continue  # read-only images (squashfs, snaps) are always 100% full
    usage = psutil.disk_usage(part.mountpoint)
    print(f"Disk    {usage.percent:5.1f}%  {usage.free / GB:.1f} GB free  {part.mountpoint} ({part.fstype})")
