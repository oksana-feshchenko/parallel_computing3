"""
╔══════════════════════════════════════════════════════════════╗
║          ДЕМОНСТРАЦІЯ RACE CONDITION                         ║
║          Переказ коштів БЕЗ синхронізації                    ║
╚══════════════════════════════════════════════════════════════╝

Що таке Race Condition?
──────────────────────
Race Condition виникає коли декілька потоків одночасно читають
і змінюють спільні дані, а результат залежить від непередбачуваного
порядку їх виконання (хто «встигне першим»).

Як виникає у цьому прикладі:
─────────────────────────────
  Крок 1. Thread-1 зчитує: balance_A = 500
  Крок 2. [Перемикання контексту] → Thread-2 запускається
  Крок 3. Thread-2 зчитує: balance_A = 500  ← те саме значення!
  Крок 4. Thread-2 записує: A.balance = 500 - 200 = 300; D += 200
  Крок 5. [Перемикання назад] → Thread-1 продовжується
  Крок 6. Thread-1 записує: A.balance = 500 - 100 = 400  ← СТАЛЕ ЗНАЧЕННЯ!
           (Thread-1 використовує своє старе зчитування = 500,
            перезаписуючи зміну Thread-2 → 300 втрачено)
  Крок 7. Thread-1: C += 100

Підсумок: A=400, C+=100, D+=200
Очікувалось: A=200, C+=100, D+=200
Різниця: +200 (гроші "з'явилися з нічого"!) → RACE CONDITION

Умови виникнення:
  ✗ Спільний ресурс (balance) читається і записується кількома потоками
  ✗ Немає синхронізації (lock / mutex)
  ✗ Операція читання-обчислення-запису НЕ атомарна
"""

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

# Лічильник успішних переказів (захищений окремим lock, щоб не змішувати
# демонстрацію race condition з коректністю самого лічильника)
_transfer_count = 0
_count_lock = threading.Lock()

# Семафор обмежує кількість одночасно АКТИВНИХ потоків.
# Маємо 1200 потоків (вимога >1000), але лише 80 одночасно виконують
# переказ → Windows scheduler не захлинається.
_active_sem = threading.Semaphore(80)


# ─── Небезпечний переказ (без синхронізації) ─────────────────────────────────

def transfer_unsafe(from_acc: BankAccount, to_acc: BankAccount, amount: float) -> None:
    global _transfer_count

    # RACE CONDITION POINT 1: перевірка балансу (не захищена) 
    if from_acc.balance >= amount:
        old_balance = from_acc.balance          # КРОК 1: зчитування (НЕБЕЗПЕЧНО)

        # RACE CONDITION POINT 2: вікно між зчитуванням і записом 
        time.sleep(0)

        from_acc.balance = old_balance - amount  # КРОК 2: запис
        to_acc.balance += amount                 # теж НЕ захищено

        with _count_lock:
            _transfer_count += 1


def _worker(accounts: list, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        from_acc, to_acc = random.sample(accounts, 2)
        amount = round(random.uniform(1.0, 100.0), 2)
        with _active_sem:
            transfer_unsafe(from_acc, to_acc, amount)
        time.sleep(0.005)


def run_race_condition_demo() -> None:
    global _transfer_count
    _transfer_count = 0

    print("RACE CONDITION — переказ БЕЗ синхронізації")
    accounts = create_accounts()
    balance_before = total_balance(accounts)

    print(f"  Рахунків      : {len(accounts)}")
    print(f"  Потоків       : {NUM_THREADS}")
    print(f"  Час роботи    : {SIMULATION_TIME} сек")
    print(f"  Сума ДО       : {balance_before:,.2f}")
    print(f"\n  [!] Запуск {NUM_THREADS} потоків БЕЗ синхронізації...")

    stop_event = threading.Event()
    threads = [
        threading.Thread(target=_worker, args=(accounts, stop_event), daemon=True)
        for _ in range(NUM_THREADS)
    ]
    for t in threads:
        t.start()

    time.sleep(SIMULATION_TIME)
    stop_event.set()

    for t in threads:
        t.join(timeout=2.0)

    print(f"  Переказів виконано: {_transfer_count}")
    print_summary("РЕЗУЛЬТАТ: Race Condition (без синхронізації)", accounts, balance_before)


if __name__ == "__main__":
    run_race_condition_demo()
