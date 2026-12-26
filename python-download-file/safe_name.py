from email.message import Message
from pathlib import PurePosixPath
from urllib.parse import unquote, urlparse

import requests


def filename_from(r: requests.Response, default: str = "download.bin") -> str:
    msg = Message()
    msg["content-disposition"] = r.headers.get("Content-Disposition", "")
    name = msg.get_filename() or unquote(urlparse(r.url).path)
    name = PurePosixPath(name.replace("\\", "/")).name  # keep the last part only, no folders
    return name if name not in ("", ".", "..") else default
