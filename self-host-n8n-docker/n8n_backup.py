#!/usr/bin/env python3
"""Back up a Docker Compose n8n stack: workflows, credentials, Postgres and config.

Back up:       python3 n8n_backup.py --project ~/n8n --out ~/n8n-backups
Check version: python3 n8n_backup.py --project ~/n8n --check-update
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path

EXPORT_DIR = "/tmp/n8n-backup"  # inside the n8n container, removed after copying
PROJECT_FILES = ["compose.yaml", "docker-compose.yml", "compose.override.yaml", ".env",
                 "Caddyfile", "n8n-task-runners.json"]
HUB = "https://hub.docker.com/v2/repositories/n8nio/n8n/tags"


def compose(project: Path, *args: str, **kwargs) -> subprocess.CompletedProcess:
    """Run `docker compose ...` in the project folder; raise with the last useful line."""
    kwargs.setdefault("stdout", subprocess.PIPE)
    result = subprocess.run(["docker", "compose", *args], cwd=project,
                            stderr=subprocess.PIPE, timeout=600, **kwargs)
    if result.returncode != 0:
        text = (result.stderr or b"") + (result.stdout if isinstance(result.stdout, bytes) else b"")
        lines = [ln.strip() for ln in text.decode(errors="replace").splitlines()
                 if ln.strip() and not ln.strip().startswith("at ")]
        raise RuntimeError(f"docker compose {' '.join(args[:3])}: {lines[-1] if lines else '?'}")
    return result


def export_n8n(project: Path, work: Path) -> tuple[int, int]:
    """Export workflows and credentials (credentials stay encrypted) and copy them out."""
    compose(project, "exec", "-T", "n8n", "sh", "-c",
            f"rm -rf {EXPORT_DIR} && mkdir -p {EXPORT_DIR}/workflows {EXPORT_DIR}/credentials")
    for cmd, folder in (("export:workflow", "workflows"), ("export:credentials", "credentials")):
        try:
            compose(project, "exec", "-T", "n8n", "n8n", cmd, "--backup",
                    f"--output={EXPORT_DIR}/{folder}/")
        except RuntimeError as exc:  # an empty instance makes the CLI exit with an error
            if "found with specified filters" not in str(exc):
                raise
    compose(project, "cp", f"n8n:{EXPORT_DIR}/.", str(work / "n8n-export"))
    compose(project, "exec", "-T", "n8n", "rm", "-rf", EXPORT_DIR)
    counts = []
    for kind in ("workflows", "credentials"):
        files = list((work / "n8n-export" / kind).glob("*.json"))
        for f in files:
            json.loads(f.read_text(encoding="utf-8"))  # raises if a file is cut off
        counts.append(len(files))
    return counts[0], counts[1]


def dump_postgres(project: Path, work: Path) -> int:
    """pg_dump in custom format, then let pg_restore read it back as a check."""
    dump = work / "postgres.dump"
    with dump.open("wb") as f:
        compose(project, "exec", "-T", "postgres", "sh", "-c",
                'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc', stdout=f)
    if dump.read_bytes()[:5] != b"PGDMP":
        raise RuntimeError("postgres.dump is not a pg_dump custom-format file")
    with dump.open("rb") as f:
        listing = compose(project, "exec", "-T", "postgres", "pg_restore", "--list", stdin=f)
    return sum(b" TABLE DATA " in line for line in listing.stdout.splitlines())


def copy_config(project: Path, work: Path) -> None:
    """.n8n holds the encryption key (config), binary data (storage) and community nodes."""
    compose(project, "cp", "n8n:/home/node/.n8n/.", str(work / "dot-n8n"))
    for name in PROJECT_FILES:
        if (project / name).is_file():
            shutil.copy2(project / name, work / name)


def make_archive(work: Path, out: Path, stamp: str) -> Path:
    final = out / f"n8n-{stamp}.tar.gz"
    part = final.with_name(final.name + ".part")
    fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)  # secrets: owner only
    try:
        with os.fdopen(fd, "wb") as raw, tarfile.open(fileobj=raw, mode="w:gz") as tar:
            tar.add(work, arcname=f"n8n-{stamp}")
        with tarfile.open(part) as tar:  # read it back before it counts as a backup
            if not any(n.endswith("/postgres.dump") for n in tar.getnames()):
                raise RuntimeError("archive check failed: postgres.dump missing")
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    os.replace(part, final)
    return final


def rotate(out: Path, keep: int) -> int:
    backups = sorted(out.glob("n8n-????????-??????.tar.gz"))
    old = backups[:-keep] if keep > 0 else []
    for path in old:
        path.unlink()
    return len(old)


def env_value(project: Path, key: str) -> str | None:
    env = project / ".env"
    for line in env.read_text(encoding="utf-8").splitlines() if env.is_file() else []:
        name, sep, value = line.partition("=")
        if sep and name.strip() == key:
            return value.strip().strip("\"'")
    return None


def check_update(project: Path) -> int:
    """Compare N8N_VERSION in .env with the version behind Docker Hub's `stable` tag."""
    current = env_value(project, "N8N_VERSION")
    with urllib.request.urlopen(f"{HUB}/stable", timeout=15) as r:
        digest = json.load(r)["digest"]
    stable, url = None, f"{HUB}?page_size=100&ordering=last_updated"
    for _ in range(10):  # nightly builds fill the newest pages, so look a few pages deep
        with urllib.request.urlopen(url, timeout=15) as r:
            page = json.load(r)
        stable = next((t["name"] for t in page["results"] if t.get("digest") == digest
                       and t["name"].replace(".", "").isdigit()), None)
        url = page.get("next")
        if stable or not url:
            break
    print(f"Running: {current or 'unknown'}  Stable: {stable or digest[:19]}")
    if stable and current == stable:
        print("Up to date.")
        return 0
    print("Update available: back up, set N8N_VERSION in .env, pull, up -d.")
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Back up a Docker Compose n8n stack.")
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="folder with compose.yaml")
    parser.add_argument("--out", type=Path, default=Path("n8n-backups"), help="archive folder")
    parser.add_argument("--keep", type=int, default=14, help="archives to keep (0 = all)")
    parser.add_argument("--check-update", action="store_true", help="only compare versions")
    args = parser.parse_args()
    project = args.project.expanduser().resolve()
    if args.check_update:
        try:
            return check_update(project)
        except (OSError, KeyError, ValueError) as exc:  # URLError is an OSError
            print(f"UPDATE CHECK FAILED: {exc}", file=sys.stderr)
            return 1

    out = args.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        with tempfile.TemporaryDirectory(prefix="n8n-backup-") as tmp:
            work = Path(tmp)
            workflows, credentials = export_n8n(project, work)
            tables = dump_postgres(project, work)
            copy_config(project, work)
            archive = make_archive(work, out, stamp)
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"BACKUP FAILED: {exc}", file=sys.stderr)
        return 1
    removed = rotate(out, args.keep)
    print(f"OK {archive.name} ({archive.stat().st_size / 1024:.0f} KiB): {workflows} workflows, "
          f"{credentials} credentials, {tables} tables with data, {removed} old removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
