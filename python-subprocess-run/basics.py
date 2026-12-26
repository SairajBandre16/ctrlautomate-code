import subprocess

r = subprocess.run(["ls", "-l", "/tmp"], capture_output=True, text=True, timeout=30)
print(r.returncode)  # 0 means success
print(r.stdout)      # str because of text=True

subprocess.run(["git", "pull", "--ff-only"], check=True)  # raise if it fails
