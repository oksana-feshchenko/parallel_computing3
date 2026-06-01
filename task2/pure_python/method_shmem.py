import multiprocessing.shared_memory as shm_mod
import subprocess
import struct
import sys
import os
import time
import random

_HERE   = os.path.dirname(os.path.abspath(__file__))
WORKER  = os.path.join(_HERE, "worker.py")
PYTHON  = sys.executable

SHMEM_SIZE        = 64
FLAG_IDLE         = 0
FLAG_MAIN_WROTE   = 1
FLAG_WORKER_DONE  = 2
FLAG_STOP         = 255


def run_shmem_demo(n_transfers: int = 10) -> list[float]:
    print(f"  Transfers: {n_transfers}\n")

    # Create the shared memory block
    shm = shm_mod.SharedMemory(create=True, size=SHMEM_SIZE)
    buf = shm.buf
    buf[0] = FLAG_IDLE

    # Start worker subprocess, passing the shared memory name
    proc = subprocess.Popen(
        [PYTHON, WORKER, "shmem", shm.name],
        stderr=sys.stderr,
    )
    time.sleep(0.3)   # give worker time to attach

    times: list[float] = []

    try:
        for i in range(n_transfers):
            number = random.uniform(1.0, 99999.0)
            t0 = time.perf_counter()
            #Write number into shared memory 
            struct.pack_into("<d", buf, 1, number)  
            buf[0] = FLAG_MAIN_WROTE                  
            # wait for worker to respond
            while buf[0] != FLAG_WORKER_DONE:
                time.sleep(0.0001)
            #Read result 
            result = struct.unpack_from("<d", buf, 9)[0]  
            buf[0] = FLAG_IDLE
            elapsed = (time.perf_counter() - t0) * 1000
            times.append(elapsed)
            ok = "ОК" if abs(result - number) < 1e-6 else "Не ОК"
            print(
                f"  #{i+1:>3}  Надіслано: {number:>12.4f}  "
                f"Отримано: {result:>12.4f}  {elapsed:>7.3f} мс  {ok}"
            )
        buf[0] = FLAG_STOP
        proc.wait(timeout=3.0)
    finally:
        buf.release()
        shm.close()
        shm.unlink()
    _print_stats(times)
    return times


def _print_stats(times: list[float]) -> None:
    avg = sum(times) / len(times)
    print(f"\n  Середній час: {avg:.3f} мс  |  Мін: {min(times):.3f} мс  |  Макс: {max(times):.3f} мс")
