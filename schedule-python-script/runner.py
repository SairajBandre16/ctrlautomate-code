import time

import schedule

from report import main as send_report


def job():
    exit_code = send_report()
    print("Report sent" if exit_code == 0 else "Report failed")


schedule.every().monday.at("08:00").do(job)
schedule.every(30).minutes.do(lambda: print("still alive"))

while True:
    schedule.run_pending()
    time.sleep(30)
