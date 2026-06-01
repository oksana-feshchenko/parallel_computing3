import sys
import os
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from method_pipe   import run_named_pipe_demo
from method_socket import run_socket_demo
from method_shmem  import run_shmem_demo

N_TRANSFERS = 10

_BASE        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST_DIR     = os.path.join(_BASE, "rust_worker")
RUST_BINARY  = os.path.join(
    RUST_DIR, "target", "release",
    "rust_worker.exe" if sys.platform == "win32" else "rust_worker",
)


def ensure_rust_binary() -> None:
    if os.path.exists(RUST_BINARY):
        return
    print(f"\n RUST BINARY не знайдено: {RUST_BINARY}")
    result = subprocess.run(
        ["cargo", "build", "--release"],
        cwd=RUST_DIR,
    )
    if result.returncode != 0:
        print("\n Не вдалося зібрати")
        sys.exit(1)
    print(f"\n RUST BINARY зібрано: {RUST_BINARY}\n")

def print_comparison(
    pipe_times: list[float],
    socket_times: list[float],
    shmem_times: list[float],
) -> None:
    print("  ПОРІВНЯННЯ МЕТОДІВ ПЕРЕДАЧІ ДАНИХ  (Python - Rust)")

    methods = [
        ("Named Pipe  (msg passing)", pipe_times),
        ("TCP Socket  (msg passing)", socket_times),
        ("Shared Memory (mmap)     ", shmem_times),
    ]

    print(f"  {'Метод':<26} {'Сер.':>8} {'Мін':>8} {'Макс':>8}")
    print("  " + "-" * 52)

    for name, times in methods:
        avg = sum(times) / len(times)
        print(f"  {name:<26} {avg:>7.3f}мс {min(times):>7.3f}мс {max(times):>7.3f}мс")

    # рейтинг
    ranked = sorted(methods, key=lambda m: sum(m[1]) / len(m[1]))
    fastest_name = ranked[0][0].strip()
    slowest_name = ranked[-1][0].strip()

    print(f"""
  Conclusions:
  {fastest_name} — fastest.
  {slowest_name} — slowest
    """)
    print("═" * 62 + "\n")

def main() -> None:
    print(f"  Передач на метод: {N_TRANSFERS}")
    print(f"  Rust binary: {RUST_BINARY}\n")
    ensure_rust_binary()
    pipe_times   = run_named_pipe_demo(N_TRANSFERS)
    socket_times = run_socket_demo(N_TRANSFERS)
    shmem_times  = run_shmem_demo(N_TRANSFERS)
    print_comparison(pipe_times, socket_times, shmem_times)

if __name__ == "__main__":
    main()
