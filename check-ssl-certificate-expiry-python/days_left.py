"""How many days until a site's TLS certificate expires? Standard library only."""
import socket
import ssl
import sys
import time


def days_left(host: str, port: int = 443) -> float:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=10) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
    expires = ssl.cert_time_to_seconds(cert["notAfter"])  # "Nov  3 07:07:35 2026 GMT" -> epoch
    return (expires - time.time()) / 86400


if __name__ == "__main__":
    host = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 443
    print(f"{host}: {days_left(host, port):.1f} days left")
