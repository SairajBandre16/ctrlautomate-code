import io
import stat
import tarfile
import zipfile

# Zip with traversal, absolute and duplicate names, and a symlink entry
with zipfile.ZipFile("evil.zip", "w") as zf:
    zf.writestr("readme.txt", "hello\n")
    zf.writestr("../escaped.txt", "I tried to leave\n")
    zf.writestr("/tmp/absolute.txt", "absolute path\n")
    zf.writestr("docs/../../up2.txt", "two levels up\n")
    zf.writestr("readme.txt", "second copy wins?\n")  # duplicate name
    link = zipfile.ZipInfo("link_to_etc")
    link.create_system = 3  # Unix
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    zf.writestr(link, "/etc")

def add(tf, name, data=b"", **kw):
    ti = tarfile.TarInfo(name)
    for k, v in kw.items():
        setattr(ti, k, v)
    ti.size = len(data) if ti.type == tarfile.REGTYPE else 0
    tf.addfile(ti, io.BytesIO(data) if ti.type == tarfile.REGTYPE else None)

with tarfile.open("evil.tar.gz", "w:gz") as tf:
    add(tf, "readme.txt", b"hello\n")
    add(tf, "../escaped.txt", b"I tried to leave\n")
    add(tf, "/tmp/zx_absolute.txt", b"absolute\n")
    add(tf, "run.sh", b"#!/bin/sh\necho hi\n", mode=0o4755)  # setuid
    add(tf, "outlink", type=tarfile.SYMTYPE, linkname="..")
    add(tf, "outlink/through_link.txt", b"written via symlink\n")
