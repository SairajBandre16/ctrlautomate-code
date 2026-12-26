import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect("sftp.example.com", username="deploy", password="your-password")
sftp = ssh.open_sftp()
sftp.put("report.csv", "uploads/2026/11/report.csv")
print("uploaded")
sftp.close()
ssh.close()
