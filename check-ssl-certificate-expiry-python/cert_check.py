"""Warn before TLS certificates expire. Run it daily from cron or GitHub Actions.

Usage: python cert_check.py example.com api.example.com:8443
       python cert_check.py --file hosts.txt --warn 21 --critical 7 --json
Exit code: 0 all OK, 1 a warning, 2 critical or invalid, 3 a host could not be checked.
"""
import argparse
import json
import socket
import ssl
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from cryptography import x509

EXIT = {"OK": 0, "WARN": 1, "CRITICAL": 2, "ERROR": 3}


@dataclass
class Result:
    target: str
    status: str
    days_left: float | None = None
    expires: str | None = None
    issuer: str | None = None
    problem: str | None = None  # verification error, or why we could not connect


def get_der(host: str, port: int, ctx: ssl.SSLContext, timeout: float) -> bytes:
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            return tls.getpeercert(binary_form=True)


def check(target: str, warn: int, critical: int, cafile: str | None, timeout: float) -> Result:
    host, _, port = target.partition(":")
    port = int(port or 443)
    problem = None
    try:
        der = get_der(host, port, ssl.create_default_context(cafile=cafile), timeout)
    except ssl.SSLCertVerificationError as exc:
        # An expired or untrusted cert fails the handshake, so fetch it again
        # without verification, just to read its dates. getpeercert() would be {} here.
        problem = exc.verify_message
        try:
            insecure = ssl.create_default_context()
            insecure.check_hostname = False
            insecure.verify_mode = ssl.CERT_NONE
            der = get_der(host, port, insecure, timeout)
        except (OSError, ssl.SSLError) as exc2:
            return Result(target, "ERROR", problem=f"{problem}; refetch failed: {exc2}")
    except (OSError, ssl.SSLError) as exc:  # DNS, refused, timeout, handshake failure
        return Result(target, "ERROR", problem=str(exc) or type(exc).__name__)

    cert = x509.load_der_x509_certificate(der)
    expires = cert.not_valid_after_utc
    days = (expires - datetime.now(timezone.utc)).total_seconds() / 86400
    issuer = cert.issuer.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    if problem or days <= critical:
        status = "CRITICAL"
    elif days <= warn:
        status = "WARN"
    else:
        status = "OK"
    return Result(target, status, round(days, 1), expires.isoformat(),
                  issuer[0].value if issuer else cert.issuer.rfc4514_string(), problem)


def read_targets(args: argparse.Namespace) -> list[str]:
    targets = list(args.hosts)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            targets += [line.split("#")[0].strip() for line in f]
    return [t for t in dict.fromkeys(targets) if t]  # drop blanks and duplicates, keep order


def main() -> int:
    parser = argparse.ArgumentParser(description="Check TLS certificate expiry dates.")
    parser.add_argument("hosts", nargs="*", help="host or host:port")
    parser.add_argument("--file", help="text file with one host[:port] per line")
    parser.add_argument("--warn", type=int, default=21, help="warn when this many days are left")
    parser.add_argument("--critical", type=int, default=7, help="critical when this many days are left")
    parser.add_argument("--cafile", help="extra CA bundle, for internal certificates")
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()

    targets = read_targets(args)
    if not targets:
        parser.error("give at least one host, or --file")
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda t: check(t, args.warn, args.critical, args.cafile, args.timeout), targets))

    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        for r in sorted(results, key=lambda r: (r.days_left is None, r.days_left or 0)):
            days = "-" if r.days_left is None else f"{r.days_left:7.1f}"
            print(f"{r.status:<8} {days:>7}  {r.target:<28} {r.problem or r.issuer}")
    return max(EXIT[r.status] for r in results)


if __name__ == "__main__":
    sys.exit(main())
