"""Example job: cron starts it every 5 minutes, but a run can take longer."""
import sys
import time

from single_instance import one_at_a_time


@one_at_a_time(stuck_after=30 * 60)  # alert if one run has held the lock for 30 minutes
def main():
    print("Building report...", flush=True)
    time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 3)
    print("Report done")


if __name__ == "__main__":
    main()
