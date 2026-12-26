import multiprocessing as mp

from work import sleepy as job

if __name__ == "__main__":
    p = mp.Process(target=job)
    p.start()
    p.join(2)
    if p.is_alive():
        p.kill()  # SIGKILL on Unix, TerminateProcess on Windows
        p.join()
