import email
import imaplib
import os
import ssl

HOST, USER, PASSWORD = "localhost", "me@example.com", "secret"
ctx = ssl.create_default_context(cafile="cert.pem")  # self-signed test server

M = imaplib.IMAP4_SSL(HOST, 1993, ssl_context=ctx)
M.login(USER, PASSWORD)
M.select("INBOX")
os.makedirs("attachments", exist_ok=True)

typ, data = M.search(None, "UNSEEN")
for num in data[0].split():
    typ, msg_data = M.fetch(num, "(RFC822)")
    msg = email.message_from_bytes(msg_data[0][1])
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.get("Content-Disposition") is None:
            continue
        filename = part.get_filename()
        if filename:
            path = os.path.join("attachments", filename)
            with open(path, "wb") as f:
                f.write(part.get_payload(decode=True))
            print("saved", path)
M.logout()
