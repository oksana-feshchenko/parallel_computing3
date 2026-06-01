
import subprocess
import sys
import os
import time
import random
import win32pipe
import win32file

CURRENT  = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(CURRENT, "worker.py")
PYTHON = sys.executable

PIPE_IN  = r"\\.\pipe\py_worker_in"
PIPE_OUT = r"\\.\pipe\py_worker_out"
PIPE_BUF = 65536


def run_named_pipe_demo(n_transfers: int = 10) -> list[float]:
    print(f" Transfers: {n_transfers}\n")

    h_in = win32pipe.CreateNamedPipe(
        PIPE_IN,
        win32pipe.PIPE_ACCESS_OUTBOUND,
        win32pipe.PIPE_TYPE_BYTE | win32pipe.PIPE_WAIT,
        1, PIPE_BUF, PIPE_BUF, 0, None,
    )
    h_out = win32pipe.CreateNamedPipe(
        PIPE_OUT,
        win32pipe.PIPE_ACCESS_INBOUND,
        win32pipe.PIPE_TYPE_BYTE | win32pipe.PIPE_WAIT,
        1, PIPE_BUF, PIPE_BUF, 0, None,
    )

    proc = subprocess.Popen(
        [PYTHON, WORKER, "named_pipe", PIPE_IN, PIPE_OUT],
        stderr=sys.stderr,
    )

    win32pipe.ConnectNamedPipe(h_in,  None)
    win32pipe.ConnectNamedPipe(h_out, None)

    times: list[float] = []
    try:
        for i in range(n_transfers):
            number = random.uniform(1.0, 99999.0)
            t0 = time.perf_counter()
            win32file.WriteFile(h_in, f"{number:.10f}\n".encode())
            result = float(_read_line(h_out))
            elapsed = (time.perf_counter() - t0) * 1000
            times.append(elapsed)
            ok = "✓" if abs(result - number) < 1e-6 else "✗"
            print(f"  #{i+1:>3}  Sent: {number:>12.4f}  "
                  f"Got: {result:>12.4f}  {elapsed:>7.3f} ms  {ok}")
    finally:
        win32file.CloseHandle(h_in)
        win32file.CloseHandle(h_out)
        proc.wait(timeout=3)

    _print_stats(times)
    return times


def _read_line(handle) -> str:
    """Читає число"""
    result = b""
    while b"\n" not in result:
        _, chunk = win32file.ReadFile(handle, 1)
        if not chunk:
            break
        result += chunk
    return result.decode().strip()


def _print_stats(times: list[float]) -> None:
    avg = sum(times) / len(times)
    print(f"\n  Avg: {avg:.3f} ms  |  Min: {min(times):.3f} ms  |  Max: {max(times):.3f} ms")
