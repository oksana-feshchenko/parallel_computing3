import socket
import subprocess
import sys
import os
import time
import random

_WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")
_PYTHON = sys.executable

DEFAULT_PORT = 19876


def run_queue_demo(n_transfers: int = 10, port: int = DEFAULT_PORT) -> list[float]:
    print(f"  Передач: {n_transfers}\n")
    # Запускаємо Python-worker як subprocess
    proc = subprocess.Popen(
        [_PYTHON, _WORKER, "socket", str(port)],
        stderr=sys.stderr,
    )
    time.sleep(0.3) 
    times: list[float] = []
    for i in range(n_transfers):
        number = random.uniform(1.0, 99999.0)
        t0 = time.perf_counter()
        # Нове з'єднання на кожну передачу
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(5.0)
            sock.connect(("127.0.0.1", port))
            sock.sendall(f"{number:.10f}\n".encode())
            data = b""
            while b"\n" not in data:
                chunk = sock.recv(64)
                if not chunk:
                    break
                data += chunk
        elapsed = (time.perf_counter() - t0) * 1000
        times.append(elapsed)
        result = float(data.strip())
        ok = "ОК" if abs(result - number) < 1e-6 else "Не ОК"
        print(
            f"  #{i+1:>3}  Надіслано: {number:>12.4f}  "
            f"Отримано: {result:>12.4f}  {elapsed:>7.3f} мс  {ok}"
        )
    # Зупиняємо worker командою STOP
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(2.0)
            sock.connect(("127.0.0.1", port))
            sock.sendall(b"STOP\n")
    except OSError:
        pass
    proc.wait(timeout=3.0)
    _print_stats(times)
    return times

def _print_stats(times: list[float]) -> None:
    avg = sum(times) / len(times)
    print(f"\n  Середній час: {avg:.3f} мс  |  Мін: {min(times):.3f} мс  |  Макс: {max(times):.3f} мс")
