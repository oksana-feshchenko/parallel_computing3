use std::env;
use std::io::{self, BufRead, BufWriter, Write};
use std::net::TcpListener;
use std::time::{SystemTime, UNIX_EPOCH};
use std::thread;
use std::time::Duration;


fn log_number(method: &str, number: f64) -> f64 {
    let ts = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis();
    eprintln!(
        "  [Rust | {:6}] Отримано: {:>14.6}  @ {}ms",
        method, number, ts
    );
    number
}

//Метод 1: Named Pipe 

fn run_named_pipe(in_path: &str, out_path: &str) {
    use std::fs::OpenOptions;
    use std::io::BufReader;

    // Відкриваємо обидва кінці pipe (Python вже створив їх через win32pipe і чекає)
    let fin = OpenOptions::new()
        .read(true)
        .open(in_path)
        .unwrap_or_else(|e| panic!("named_pipe: не вдалося відкрити {in_path}: {e}"));
    let fout = OpenOptions::new()
        .write(true)
        .open(out_path)
        .unwrap_or_else(|e| panic!("named_pipe: не вдалося відкрити {out_path}: {e}"));

    let reader = BufReader::new(fin);
    let mut writer = BufWriter::new(fout);

    for line in reader.lines() {
        let line = line.expect("named_pipe: помилка читання");
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let number: f64 = trimmed
            .parse()
            .unwrap_or_else(|_| panic!("named_pipe: не число: {:?}", trimmed));
        let result = log_number("NPIPE", number);
        writeln!(writer, "{:.10}", result).expect("named_pipe: помилка запису");
        writer.flush().expect("named_pipe: помилка flush");
    }
}

// Метод 2: TCP Socket 

fn run_socket(port: u16) {
    let addr = format!("127.0.0.1:{}", port);
    let listener = TcpListener::bind(&addr)
        .unwrap_or_else(|e| panic!("socket: не вдалося bind на {}: {}", addr, e));
    eprintln!("[Rust SOCKET] Сервер слухає на {}", addr);
    for stream in listener.incoming() {
        match stream {
            Ok(mut stream) => {
                let peer = stream
                    .peer_addr()
                    .map(|a| a.to_string())
                    .unwrap_or_default();
                let mut reader = io::BufReader::new(
                    stream.try_clone().expect("socket: clone failed"),
                );
                let mut line = String::new();
                reader
                    .read_line(&mut line)
                    .expect("socket: помилка читання");
                let trimmed = line.trim();
                if trimmed.eq_ignore_ascii_case("stop") {
                    eprintln!("  [Rust | SOCKET] Отримано STOP від {peer}, завершення");
                    break;
                }

                let number: f64 = trimmed
                    .parse()
                    .unwrap_or_else(|_| panic!("socket: не число: {:?}", trimmed));
                let result = log_number("SOCKET", number);

                write!(stream, "{:.10}\n", result).expect("socket: запис failed");
                stream.flush().expect("socket: flush failed");
            }
            Err(e) => eprintln!("  [Rust | SOCKET] Помилка з'єднання: {}", e),
        }
    }
}

// ─── Метод 3: Shared Memory (mmap-файл) 
// Протокол (64 байти):
//   byte  0     : прапорець  (0=idle, 1=python_wrote, 2=rust_done, 255=stop)
//   bytes 1..=8 : f64 число (little-endian)
//   bytes 9..=16: f64 результат (little-endian)

const FLAG_IDLE:         u8 = 0;
const FLAG_PYTHON_WROTE: u8 = 1;
const FLAG_RUST_DONE:    u8 = 2;
const FLAG_STOP:         u8 = 255;

fn run_shmem(file_path: &str) {
    use memmap2::MmapMut;
    use std::fs::OpenOptions;

    let file = OpenOptions::new()
        .read(true)
        .write(true)
        .open(file_path)
        .unwrap_or_else(|e| panic!("shmem: не вдалося відкрити {}: {}", file_path, e));

    let mut mmap = unsafe {
        MmapMut::map_mut(&file).expect("shmem: mmap failed")
    };

    eprintln!("  [Rust | SHMEM ] Mapped file: {}", file_path);
    loop {
        let flag = mmap[0];
        if flag == FLAG_STOP {
            eprintln!("  [Rust | SHMEM ] Отримано STOP, завершення");
            break;
        }
        if flag == FLAG_PYTHON_WROTE {
            // Читаємо число
            let bytes: [u8; 8] = mmap[1..9]
                .try_into()
                .expect("shmem: зрізу не 8 байт");
            let number = f64::from_le_bytes(bytes);
            let result = log_number("SHMEM", number);
            // Пишемо результат
            let result_bytes = result.to_le_bytes();
            mmap[9..17].copy_from_slice(&result_bytes);
            // Встановлюємо прапорець DONE (атомарно оновлюємо байт 0 останнім)
            mmap[0] = FLAG_RUST_DONE;
            mmap.flush().ok();
        } else {
            thread::sleep(Duration::from_micros(50));
        }
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();

    match args.get(1).map(String::as_str) {
        Some("named_pipe") => {
            let in_path  = args.get(2).map(String::as_str)
                .unwrap_or(r"\\.\pipe\py_rust_in");
            let out_path = args.get(3).map(String::as_str)
                .unwrap_or(r"\\.\pipe\py_rust_out");
            run_named_pipe(in_path, out_path);
        }
        Some("socket") => {
            let port: u16 = args
                .get(2)
                .and_then(|s| s.parse().ok())
                .unwrap_or(9876);
            run_socket(port);
        }
        Some("shmem") => {
            let path = args
                .get(2)
                .map(String::as_str)
                .unwrap_or("shmem.bin");
            run_shmem(path);
        }
        _ => {
            eprintln!("Usage:");
            std::process::exit(1);
        }
    }
}
