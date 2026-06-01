import threading
import random
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.account import BankAccount
from utils.helpers import (
    create_accounts, total_balance, print_summary,
    NUM_THREADS, SIMULATION_TIME,
)


LOCK_TIMEOUT = 0.05   

deadlock_count = 0
report_lock = threading.Lock()     


def transfer_deadlock(from_acc: BankAccount, to_acc: BankAccount, amount: float) -> None:
    global deadlock_count

    acquired_first = from_acc.lock.acquire(timeout=LOCK_TIMEOUT)
    if not acquired_first:
        return  

    try:
        time.sleep(0.00001)
        acquired_second = to_acc.lock.acquire(timeout=LOCK_TIMEOUT)

        if not acquired_second:
            with report_lock:
                deadlock_count += 1
                if deadlock_count <= 5:   
                    print(
                        f"\n  [!!!] DEADLOCK #{deadlock_count} виявлено!"
                        f"  (потік: {threading.current_thread().name})\n"
                        f"        Тримає  : Account #{from_acc.account_id:>4}.lock\n"
                        f"        Чекає   : Account #{to_acc.account_id:>4}.lock\n"
                        f"        Причина : інший потік тримає Account "
                        f"#{to_acc.account_id}.lock і чекає Account "
                        f"#{from_acc.account_id}.lock\n"
                        f"        Circular Wait → без timeout програма б зависла!"
                    )
            return

        try:
            if from_acc.balance >= amount:
                from_acc.balance -= amount
                to_acc.balance   += amount
        finally:
            to_acc.lock.release()
    finally:
        from_acc.lock.release()

def _worker(accounts: list, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        from_acc, to_acc = random.sample(accounts, 2)
        amount = round(random.uniform(1.0, 100.0), 2)
        transfer_deadlock(from_acc, to_acc, amount)

def run_deadlock_demo() -> None:
    global deadlock_count
    deadlock_count = 0

    print(" DEADLOCK — довільний порядок захоплення lock")
    accounts = create_accounts()
    balance_before = total_balance(accounts)

    print(f"  Рахунків      : {len(accounts)}")
    print(f"  Потоків       : {NUM_THREADS}")
    print(f"  Час роботи    : {SIMULATION_TIME} сек")
    print(f"  Lock timeout  : {LOCK_TIMEOUT} сек (для виявлення deadlock)")
    print(f"  Сума ДО       : {balance_before:,.2f}")
    print(f"\n  [!] Запуск {NUM_THREADS} потоків із довільним порядком блокувань...")
   
    stop_event = threading.Event()
    threads = [
        threading.Thread(
            target=_worker, args=(accounts, stop_event),
            name=f"T-{i:04d}", daemon=True,
        )
        for i in range(NUM_THREADS)
    ]

    for t in threads:
        t.start()

    time.sleep(SIMULATION_TIME)
    stop_event.set()

    for t in threads:
        t.join(timeout=2.0)

    print(f"\n  Виявлено ситуацій deadlock: {deadlock_count}")
    if deadlock_count:
        print("  [!!!] Deadlock підтверджено!")

    print_summary("РЕЗУЛЬТАТ: Deadlock (без рішення)", accounts, balance_before)


if __name__ == "__main__":
    run_deadlock_demo()
