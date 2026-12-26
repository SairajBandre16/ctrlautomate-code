import os
import stat
from pathlib import Path

from sftp_upload import connect  # same host key checks and timeouts

host, folder, dest = "sftp.example.com", "outbox/exports", Path("downloads")
ssh, sftp = connect(host, 22, "deploy", Path("~/.ssh/sftp_upload").expanduser(),
                    Path("~/.ssh/known_hosts").expanduser(), timeout=30)
dest.mkdir(exist_ok=True)
for a in sftp.listdir_attr(folder):
    local = dest / a.filename
    if not stat.S_ISREG(a.st_mode) or a.filename.endswith(".part"):
        continue  # folders, symlinks and unfinished uploads
    if local.exists() and local.stat().st_size == a.st_size and int(local.stat().st_mtime) == a.st_mtime:
        continue  # already downloaded
    part = local.with_name(local.name + ".part")
    sftp.get(f"{folder}/{a.filename}", str(part))  # prefetch=True by default: fast
    os.utime(part, (a.st_atime, a.st_mtime))
    os.replace(part, local)
    print(f"downloaded {a.filename} ({a.st_size:,} bytes)")
ssh.close()
