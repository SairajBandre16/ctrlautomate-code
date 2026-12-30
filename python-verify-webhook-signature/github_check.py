import hashlib
import hmac

secret = "It's a Secret to Everybody"
body = b"Hello, World!"

digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
print("sha256=" + digest)
