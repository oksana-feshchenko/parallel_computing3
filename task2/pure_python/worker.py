import sys
import os
import time
import struct


def _log(method: str, number: float) -> None:
    ts_ms = int(time.time() * 1000)
    print(
        f"  [Python-Worker | {method:>6}] Received: {number:>14.6f}  @ {ts_ms}ms",
        file=sys.stderr, flush=True,
    )


def run_socket(port: int) -> None:
    import socket as _socket
    srv = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
    srv.setsockopt(_socket.SOL_SOCKET, _socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)

    while True:
        conn, _ = srv.accept()
        with conn:
            data = b""
            while b"\n" not in data:
                chunk = conn.recv(64)
                if not chunk:
                    break
                data += chunk
            line = data.strip().decode()
            if line == "STOP":
                break
            number = float(line)
            _log("SOCKET", number)
            conn.sendall(f"{number:.10f}\n".encode())

    srv.close()


def run_named_pipe(in_path: str, out_path: str) -> None:
    import win32file
    import win32con

    h_in  = win32file.CreateFile(
        in_path,  win32con.GENERIC_READ,  0, None, win32con.OPEN_EXISTING, 0, None
    )
    h_out = win32file.CreateFile(
        out_path, win32con.GENERIC_WRITE, 0, None, win32con.OPEN_EXISTING, 0, None
    )

    try:
        buf = b""
        while True:
            try:
                _, chunk = win32file.ReadFile(h_in, 256)
            except Exception as e:
                import pywintypes
                if isinstance(e, pywintypes.error) and e.winerror == 109:
                    break
                raise
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.strip()
                if not line:
                    continue
                number = float(line)
                _log("NPIPE", number)
                win32file.WriteFile(h_out, f"{number:.10f}\n".encode())
    finally:
        win32file.CloseHandle(h_in)
        win32file.CloseHandle(h_out)


FLAG_IDLE         = 0
FLAG_PARENT_WROTE = 1
FLAG_WORKER_DONE  = 2
FLAG_STOP         = 255


def run_shmem(shm_name: str) -> None:
    from multiprocessing.shared_memory import SharedMemory
    shm = SharedMemory(name=shm_name)
    buf = shm.buf

    try:
        while True:
            flag = buf[0]
            if flag == FLAG_STOP:
                break
            if flag == FLAG_PARENT_WROTE:
                number = struct.unpack_from("<d", buf, 1)[0]
                _log("SHMEM", number)
                struct.pack_into("<d", buf, 9, number)
                buf[0] = FLAG_WORKER_DONE
            else:
                time.sleep(0.0001)
    finally:
        shm.close()


if __name__ == "__main__":
    method = sys.argv[1] if len(sys.argv) > 1 else "pipe"
    if method == "socket":
        port = int(sys.argv[2])
        run_socket(port)
    elif method == "named_pipe":
        in_path  = sys.argv[2]
        out_path = sys.argv[3]
        run_named_pipe(in_path, out_path)
    elif method == "shmem":
        shm_name = sys.argv[2]
        run_shmem(shm_name)
    else:
        print(f"Unknown method: {method}", file=sys.stderr)
        sys.exit(1)
