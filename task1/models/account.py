import threading


class BankAccount:
    """Модель банківського рахунку.

    Атрибути:
        account_id  - унікальний ідентифікатор рахунку
        balance     - поточний баланс (НЕЗАХИЩЕНИЙ - для демонстрації проблем)
        lock        - м'ютекс для синхронізації (використовується у захищених версіях)
    """

    def __init__(self, account_id: int, initial_balance: float):
        self.account_id = account_id
        self.balance = initial_balance
        self.lock = threading.Lock()

    def __repr__(self) -> str:
        return f"BankAccount(id={self.account_id:>4}, balance={self.balance:>10.2f})"
