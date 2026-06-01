import socket
import subprocess
import sys
import os
import time
import random

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST_BINARY = os.path.join(
    _BASE, "rust_worker", "target", "release",
    "rust_worker.exe" if sys.platform == "win32" else "rust_worker",
)

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9876


def run_socket_demo(
    n_transfers: int = 10,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    start_server: bool = True,
) -> list[float]:
    print(f"  Python (клієнт) - TCP─ Rust (сервер) @ {host}:{port}")
    proc = None
    if start_server:
        # Запускаємо Rust TCP сервер як subprocess
        proc = subprocess.Popen(
            [RUST_BINARY, "socket", str(port)],
            stderr=sys.stderr,
        )
        time.sleep(0.4)     # чекаємо поки Rust bind-не порт

    times: list[float] = []

    for i in range(n_transfers):
        number = random.uniform(1.0, 99999.0)
        t0 = time.perf_counter()
        # Нове TCP з'єднання на кожну передачу — демонструє handshake overhead
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(5.0)
            sock.connect((host, port))
            # Відправка: Python - Rust
            sock.sendall(f"{number:.10f}\n".encode())
            # Отримання: Rust - Python
            data = b""
            while b"\n" not in data:
                chunk = sock.recv(64)
                if not chunk:
                    break
                data += chunk
        t1 = time.perf_counter()
        elapsed_ms = (t1 - t0) * 1000
        times.append(elapsed_ms)
        result = float(data.strip())
        ok = "✓" if abs(result - number) < 1e-6 else "✗"
        print(
            f"  #{i + 1:>3}  Надіслано: {number:>12.4f}  "
            f"Отримано: {result:>12.4f}  {elapsed_ms:>7.3f} мс  {ok}"
        )
    if start_server and proc is not None:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(2.0)
                sock.connect((host, port))
                sock.sendall(b"STOP\n")
        except OSError:
            pass
        proc.wait(timeout=3.0)
    _print_stats(times)
    return times

def _print_stats(times: list[float]) -> None:
    avg = sum(times) / len(times)
    print(f"\n  Середній час: {avg:.3f} мс  |  "
          f"Мін: {min(times):.3f} мс  |  Макс: {max(times):.3f} мс")
