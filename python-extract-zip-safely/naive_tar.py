import tarfile

with tarfile.open("evil.tar.gz") as tf:
    tf.extractall("out")
