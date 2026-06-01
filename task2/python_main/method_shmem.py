import mmap
import struct
import subprocess
import tempfile
import sys
import os
import time
import random

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST_BINARY = os.path.join(
    _BASE, "rust_worker", "target", "release",
    "rust_worker.exe" if sys.platform == "win32" else "rust_worker",
)

# Розмір mmap-файлу
SHMEM_SIZE = 64

# Прапорці протоколу (byte 0)
FLAG_IDLE         = 0
FLAG_PYTHON_WROTE = 1
FLAG_RUST_DONE    = 2
FLAG_STOP         = 255

# Зміщення в mmap
OFFSET_FLAG   = 0
OFFSET_NUMBER = 1       # bytes 1..=8  — f64 вхідне число
OFFSET_RESULT = 9       # bytes 9..=16 — f64 результат


def run_shmem_demo(n_transfers: int = 10) -> list[float]:
    print(f"  Кількість передач: {n_transfers}\n")

    # Створюємо тимчасовий файл, заповнений нулями
    tmp = tempfile.NamedTemporaryFile(
        delete=False, suffix=".shmem", prefix="py_rust_"
    )
    shmem_path = tmp.name
    tmp.write(b"\x00" * SHMEM_SIZE)
    tmp.flush()
    tmp.close()

    times: list[float] = []

    try:
        # Запускаємо Rust worker у режимі shmem, передаємо шлях до файлу
        proc = subprocess.Popen(
            [RUST_BINARY, "shmem", shmem_path],
            stderr=sys.stderr,
        )
        time.sleep(0.3)     # чекаємо поки Rust відкриє файл

        with open(shmem_path, "r+b") as f:
            mm = mmap.mmap(f.fileno(), SHMEM_SIZE)

            for i in range(n_transfers):
                number = random.uniform(1.0, 99999.0)
                t0 = time.perf_counter()
                mm.seek(OFFSET_NUMBER)
                mm.write(struct.pack("<d", number))   # little-endian f64
                mm.flush()
                mm.seek(OFFSET_FLAG)
                mm.write(bytes([FLAG_PYTHON_WROTE]))
                mm.flush()

                # Чекаємо відповіді від Rust 
                while True:
                    mm.seek(OFFSET_FLAG)
                    if mm.read(1)[0] == FLAG_RUST_DONE:
                        break
                    time.sleep(0.0001)      # 100 мікросекунд

                # Читаємо результат і повертаємо прапорець в idle
                mm.seek(OFFSET_RESULT)
                result = struct.unpack("<d", mm.read(8))[0]
                mm.seek(OFFSET_FLAG)
                mm.write(bytes([FLAG_IDLE]))
                mm.flush()

                t1 = time.perf_counter()
                elapsed_ms = (t1 - t0) * 1000
                times.append(elapsed_ms)

                ok = "✓" if abs(result - number) < 1e-6 else "✗"
                print(
                    f"  #{i + 1:>3}  Надіслано: {number:>12.4f}  "
                    f"Отримано: {result:>12.4f}  {elapsed_ms:>7.3f} мс  {ok}"
                )

            # Відправляємо сигнал зупинки 
            mm.seek(OFFSET_FLAG)
            mm.write(bytes([FLAG_STOP]))
            mm.flush()
            mm.close()

        proc.wait(timeout=3.0)

    finally:
        if os.path.exists(shmem_path):
            os.unlink(shmem_path)

    _print_stats(times)
    return times


def _print_stats(times: list[float]) -> None:
    avg = sum(times) / len(times)
    print(f"\n  Середній час: {avg:.3f} мс  |  "
          f"Мін: {min(times):.3f} мс  |  Макс: {max(times):.3f} мс")
