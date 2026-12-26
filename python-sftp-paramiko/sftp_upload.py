"""Upload a folder to an SFTP server: verified host key, no partial files, skip unchanged files.

Usage: python sftp_upload.py LOCAL_DIR user@host:REMOTE_DIR [--port 22] [--key ~/.ssh/id_ed25519]
       [--known-hosts ~/.ssh/known_hosts] [--pattern "*.csv"] [--timeout 30] [--retries 3] [--dry-run]
Password login: set SFTP_PASSWORD. Key passphrase: set SFTP_KEY_PASSPHRASE.
Exit code: 0 when every file is on the server, 1 when any file failed.
"""
import argparse
import logging
import os
import posixpath
import stat
import sys
import time
from pathlib import Path

import paramiko

log = logging.getLogger("sftp_upload")


def connect(host: str, port: int, user: str, key: Path | None, known_hosts: Path, timeout: float):
    ssh = paramiko.SSHClient()
    ssh.load_host_keys(str(known_hosts))  # also reads hashed and [host]:port entries
    name = host if port == 22 else f"[{host}]:{port}"
    if ssh.get_host_keys().lookup(name) is None:
        raise LookupError(f"{name} is not in {known_hosts}: run ssh-keyscan or connect once with ssh")
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())  # unknown or changed key: refuse
    ssh.connect(
        host, port=port, username=user,
        key_filename=str(key) if key else None,
        passphrase=os.environ.get("SFTP_KEY_PASSPHRASE"),
        password=os.environ.get("SFTP_PASSWORD"),
        allow_agent=False, look_for_keys=key is None,
        timeout=timeout, banner_timeout=timeout, auth_timeout=timeout, channel_timeout=timeout,
    )
    sftp = ssh.open_sftp()
    sftp.get_channel().settimeout(timeout)  # a stalled transfer raises instead of hanging
    return ssh, sftp


def makedirs(sftp: paramiko.SFTPClient, path: str, known: set[str]) -> None:
    """mkdir -p. SFTP mkdir on an existing folder only says 'Failure', so stat first."""
    if path in known or path in ("", "/", "."):
        return
    makedirs(sftp, posixpath.dirname(path), known)
    try:
        if not stat.S_ISDIR(sftp.stat(path).st_mode):
            raise NotADirectoryError(f"{path} exists on the server and is not a folder")
    except FileNotFoundError:
        sftp.mkdir(path)
        log.info("mkdir %s", path)
    known.add(path)


def remote_listing(sftp: paramiko.SFTPClient, folder: str, cache: dict) -> dict:
    """name -> attributes for one remote folder, read once per run."""
    if folder not in cache:
        try:
            cache[folder] = {a.filename: a for a in sftp.listdir_attr(folder)}
        except FileNotFoundError:
            cache[folder] = {}
    return cache[folder]


def upload(sftp: paramiko.SFTPClient, local: Path, remote: str) -> None:
    """Write to a hidden .part name, check the size, copy the mtime, then rename in one step."""
    st = local.stat()
    folder, name = posixpath.split(remote)
    part = posixpath.join(folder, f".{name}.part")
    sftp.put(str(local), part, confirm=True)  # confirm=True: stat() and compare the size
    sftp.utime(part, (st.st_atime, st.st_mtime))  # put() leaves the upload time
    try:
        sftp.posix_rename(part, remote)  # replaces an existing file; plain rename() fails
    except OSError:
        if remote_exists(sftp, remote):  # server without the posix-rename extension
            sftp.remove(remote)
        sftp.rename(part, remote)


def remote_exists(sftp: paramiko.SFTPClient, path: str) -> bool:
    try:
        sftp.stat(path)
        return True
    except FileNotFoundError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("local", type=Path)
    ap.add_argument("target", help="user@host:/remote/folder")
    ap.add_argument("--port", type=int, default=22)
    ap.add_argument("--key", type=Path, help="private key file (default: try ~/.ssh/id_*)")
    ap.add_argument("--known-hosts", type=Path, default=Path.home() / ".ssh" / "known_hosts")
    ap.add_argument("--pattern", default="*", help='only upload matching files, e.g. "*.csv"')
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("paramiko").setLevel(logging.CRITICAL)  # its thread logs full tracebacks
    user, _, rest = args.target.rpartition("@")
    host, _, base = rest.partition(":")
    if not (user and host and base):
        ap.error("target must look like user@host:/remote/folder")

    files = sorted(p for p in args.local.rglob(args.pattern) if p.is_file() and not p.is_symlink())
    pending = {p: posixpath.join(base, *p.relative_to(args.local).parts) for p in files}
    uploaded = skipped = 0
    failed: list[Path] = []
    for attempt in range(1, args.retries + 1):
        try:
            ssh, sftp = connect(host, args.port, user, args.key, args.known_hosts, args.timeout)
        except (LookupError, paramiko.BadHostKeyException, paramiko.AuthenticationException) as e:
            log.error("%s: %s", type(e).__name__, e)  # retrying will not help
            return 1
        except (OSError, paramiko.SSHException) as e:
            log.warning("connect failed (attempt %d/%d): %s", attempt, args.retries, e or type(e).__name__)
            time.sleep(2 ** attempt)
            continue
        dirs, listings = set(), {}
        try:
            for local, remote in list(pending.items()):
                try:
                    st = local.stat()
                    attrs = remote_listing(sftp, posixpath.dirname(remote), listings).get(posixpath.basename(remote))
                    if attrs and attrs.st_size == st.st_size and attrs.st_mtime == int(st.st_mtime):
                        skipped += 1  # same size and modification time: already there
                    elif args.dry_run:
                        log.info("would upload %s -> %s (%d bytes)", local, remote, st.st_size)
                    else:
                        t0 = time.monotonic()
                        makedirs(sftp, posixpath.dirname(remote), dirs)
                        upload(sftp, local, remote)
                        log.info("uploaded %s (%.1f MB in %.1fs)", remote, st.st_size / 1e6, time.monotonic() - t0)
                        uploaded += 1
                except (TimeoutError, EOFError, paramiko.SSHException):
                    raise  # connection problem: reconnect and carry on with the rest
                except OSError as e:
                    channel = sftp.get_channel()
                    if channel.closed or not channel.get_transport().is_active():
                        raise
                    log.error("%s: %s", local, e)  # this file only, e.g. permission denied
                    failed.append(local)
                del pending[local]
        except (OSError, EOFError, paramiko.SSHException) as e:
            log.warning("transfer failed (attempt %d/%d): %r", attempt, args.retries, e)
            time.sleep(2 ** attempt)
        finally:
            ssh.close()
        if not pending:
            break
    failed += pending
    for local in failed:
        log.error("NOT uploaded: %s", local)
    log.info("%d uploaded, %d unchanged, %d failed", uploaded, skipped, len(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
