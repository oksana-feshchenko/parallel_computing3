import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.account import BankAccount

NUM_ACCOUNTS = 150       
NUM_THREADS  = 1200     
SIMULATION_TIME = 10    
MIN_BALANCE = 100.0      
MAX_BALANCE = 10_000.0  

def create_accounts(n: int = NUM_ACCOUNTS) -> list:
    return [
        BankAccount(i, round(random.uniform(MIN_BALANCE, MAX_BALANCE), 2))
        for i in range(n)
    ]


def total_balance(accounts: list) -> float:
    return round(sum(a.balance for a in accounts), 2)


def print_summary(label: str, accounts: list, balance_before: float) -> None:
    balance_after = total_balance(accounts)
    diff = round(balance_after - balance_before, 2)
    print(f"  {label}")
    print(f"  Кількість рахунків : {len(accounts)}")
    print(f"  Загальна сума ДО   : {balance_before:>14,.2f}")
    print(f"  Загальна сума ПІСЛЯ: {balance_after:>14,.2f}")

    if abs(diff) < 0.01:
        print(f"  Різниця            : {diff:>+14,.2f}  ✓  Співпадає! Загальна сума незмінна.")
    else:
        print(f"  Різниця            : {diff:>+14,.2f}  ✗  Не співпадає! Загальна сума змінилася.")

