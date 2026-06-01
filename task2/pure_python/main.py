"""
Project 1 — Pure Python IPC
Run: python main.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from method_pipe  import run_named_pipe_demo
from method_socket import run_queue_demo
from method_shmem import run_shmem_demo

N = 10


def main() -> dict[str, list[float]]:
    print(f"\n  Transfers per method: {N}")

    pipe_times  = run_named_pipe_demo(N)
    queue_times = run_queue_demo(N)
    shmem_times = run_shmem_demo(N)

    _summary(pipe_times, queue_times, shmem_times)

    return {
        "named_pipe": pipe_times,
        "queue":      queue_times,
        "shmem":      shmem_times,
    }


def _summary(pipe_times, queue_times, shmem_times) -> None:
    rows = [
        ("Named Pipe   (msg passing)", pipe_times),
        ("TCP Socket   (msg passing)", queue_times),
        ("Shared Memory             ", shmem_times),
    ]
    for name, t in rows:
        avg = sum(t) / len(t)
        print(f"  {name}  avg={avg:7.3f} ms  min={min(t):7.3f} ms  max={max(t):7.3f} ms")
  

if __name__ == "__main__":
    main()
