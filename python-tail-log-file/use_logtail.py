from logtail import LogTail

for line in LogTail("/var/log/shop/app.log", state="app.pos").follow():
    print(line)  # runs until Ctrl+C or SIGTERM, survives rotation

tail = LogTail("/var/log/shop/app.log", state="app.pos")
for line in tail.read_new():  # only the lines added since the last run
    print(line)
tail.save()  # save the position after the lines were handled
