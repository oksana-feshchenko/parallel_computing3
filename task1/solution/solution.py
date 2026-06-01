"""
╔══════════════════════════════════════════════════════════════╗
║          РІШЕННЯ: Deadlock + Race Condition                  ║
║          Переказ коштів із правильною синхронізацією         ║
╚══════════════════════════════════════════════════════════════╝

Рішення Race Condition:
───────────────────────
  Обидва lock захоплюються ДО будь-якої перевірки чи зміни балансу.
  Весь блок «перевірка + зміна» виконується атомарно під захистом
  двох lock.  Жоден інший потік не може прочитати або змінити баланс
  у цей час → втрачений запис (lost update) неможливий.

Рішення Deadlock:
─────────────────
  Lock завжди захоплюються у ФІКСОВАНОМУ порядку — за зростанням account_id.
  Це усуває умову «Circular Wait» (4-та умова Коффмана).

  Приклад:
    Thread-1: transfer(Account-5  → Account-10):
              lock(5) → lock(10)   ✓ (5 < 10)

    Thread-2: transfer(Account-10 → Account-5):
              lock(5) → lock(10)   ✓ (5 < 10, а НЕ 10 → 5!)

  Обидва потоки чекають lock(5) — але не один на одного.
  Як тільки перший отримає lock(5), він продовжить роботу.
  Circular Wait неможливий → Deadlock неможливий.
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

_transfer_count = 0
_count_lock = threading.Lock()


def transfer_safe(from_acc: BankAccount, to_acc: BankAccount, amount: float) -> None:
    global _transfer_count
    if from_acc.account_id < to_acc.account_id:
        first_lock, second_lock = from_acc.lock, to_acc.lock
    else:
        first_lock, second_lock = to_acc.lock, from_acc.lock
    with first_lock:
        with second_lock:
            # Весь цей блок є атомарним — жоден інший потік не може
            # читати або змінювати from_acc.balance чи to_acc.balance.
            if from_acc.balance >= amount:
                from_acc.balance -= amount
                to_acc.balance   += amount

                with _count_lock:
                    _transfer_count += 1

def _worker(accounts: list, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        from_acc, to_acc = random.sample(accounts, 2)
        amount = round(random.uniform(1.0, 100.0), 2)
        transfer_safe(from_acc, to_acc, amount)

def run_solution_demo() -> None:
    global _transfer_count
    _transfer_count = 0
    print("║  РІШЕННЯ — правильна синхронізація" + " " * 25 + "║")
    print(
        "\n  Рішення Race Condition:\n"
        "    • Обидва lock захоплено ДО перевірки і зміни балансу.\n"
        "    • Блок «перевірка + зміна» — атомарний.\n"
        "\n  Рішення Deadlock:\n"
        "    • Lock завжди захоплюються у порядку зростання account_id.\n"
        "    • Circular Wait неможливий → Deadlock неможливий.\n"
    )

    accounts = create_accounts()
    balance_before = total_balance(accounts)

    print(f"  Рахунків      : {len(accounts)}")
    print(f"  Потоків       : {NUM_THREADS}")
    print(f"  Час роботи    : {SIMULATION_TIME} сек")
    print(f"  Сума ДО       : {balance_before:,.2f}")
    print(f"\n  [✓] Запуск {NUM_THREADS} потоків із правильною синхронізацією...")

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
    print_summary("РЕЗУЛЬТАТ: Правильне рішення", accounts, balance_before)


if __name__ == "__main__":
    run_solution_demo()
