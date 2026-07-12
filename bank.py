import json


# ---------- Custom Exceptions ----------
class BankError(Exception):
    """Base exception for bank-related errors."""


class AccountNotFoundError(BankError):
    pass


class InvalidAmountError(BankError):
    pass


class InsufficientFundsError(BankError):
    pass


# ---------- OOP: Account Classes ----------
class BankAccount:
    def __init__(self, account_no: int, name: str, opening_balance: float = 0.0):
        self.account_no = account_no
        self.name = name
        self._balance = 0.0
        self.deposit(opening_balance)

    @property
    def balance(self) -> float:
        return self._balance

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be > 0")
        self._balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise InvalidAmountError("Withdraw amount must be > 0")
        if amount > self._balance:
            raise InsufficientFundsError("Not enough balance")
        self._balance -= amount

    def to_dict(self) -> dict:
        return {
            "type": "basic",
            "account_no": self.account_no,
            "name": self.name,
            "balance": self._balance,
        }

    @staticmethod
    def from_dict(data: dict):
        acc_type = data.get("type", "basic")
        if acc_type == "savings":
            return SavingsAccount(
                account_no=data["account_no"],
                name=data["name"],
                opening_balance=data["balance"],
                min_balance=data.get("min_balance", 500.0),
            )
        return BankAccount(
            account_no=data["account_no"],
            name=data["name"],
            opening_balance=data["balance"],
        )


class SavingsAccount(BankAccount):
    """Inheritance example: savings account keeps a minimum balance."""

    def __init__(self, account_no: int, name: str, opening_balance: float = 0.0, min_balance: float = 500.0):
        self.min_balance = min_balance
        super().__init__(account_no, name, opening_balance)

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise InvalidAmountError("Withdraw amount must be > 0")
        if (self._balance - amount) < self.min_balance:
            raise InsufficientFundsError(
                f"Cannot go below minimum balance ({self.min_balance})"
            )
        self._balance -= amount

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["type"] = "savings"
        d["min_balance"] = self.min_balance
        return d


# ---------- OOP: Bank Class ----------
class Bank:
    def __init__(self, data_file: str = "bank_data.json"):
        self.data_file = data_file
        self.accounts = {}  # account_no -> BankAccount
        self._next_account_no = 1001
        self.load()

    def create_account(self, name: str, opening_balance: float, acc_type: str = "basic") -> int:
        acc_no = self._next_account_no
        self._next_account_no += 1

        if acc_type == "savings":
            account = SavingsAccount(acc_no, name, opening_balance)
        else:
            account = BankAccount(acc_no, name, opening_balance)

        self.accounts[acc_no] = account
        self.save()
        return acc_no

    def get_account(self, account_no: int) -> BankAccount:
        if account_no not in self.accounts:
            raise AccountNotFoundError("Account number not found")
        return self.accounts[account_no]

    def deposit(self, account_no: int, amount: float) -> None:
        acc = self.get_account(account_no)
        acc.deposit(amount)
        self.save()

    def withdraw(self, account_no: int, amount: float) -> None:
        acc = self.get_account(account_no)
        acc.withdraw(amount)
        self.save()

    def transfer(self, from_acc_no: int, to_acc_no: int, amount: float) -> None:
        if amount <= 0:
            raise InvalidAmountError("Transfer amount must be > 0")

        from_acc = self.get_account(from_acc_no)
        to_acc = self.get_account(to_acc_no)

        # withdraw first, then deposit (basic transactional idea)
        from_acc.withdraw(amount)
        to_acc.deposit(amount)
        self.save()

    def list_accounts(self) -> None:
        if not self.accounts:
            print("No accounts yet.")
            return
        for acc_no, acc in self.accounts.items():
            print(f"{acc_no} | {acc.name} | type={acc.to_dict()['type']} | balance={acc.balance}")

    # ---------- File Handling ----------
    def save(self) -> None:
        data = {
            "next_account_no": self._next_account_no,
            "accounts": [acc.to_dict() for acc in self.accounts.values()],
        }
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self) -> None:
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._next_account_no = data.get("next_account_no", 1001)
            self.accounts = {}
            for acc_data in data.get("accounts", []):
                acc = BankAccount.from_dict(acc_data)
                self.accounts[acc.account_no] = acc
        except FileNotFoundError:
            # first run: no file exists, it's okay
            self.accounts = {}
        except json.JSONDecodeError:
            print("Warning: bank_data.json is corrupted. Starting fresh.")
            self.accounts = {}


# ---------- Input Helpers (Exception Handling) ----------
def read_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("Please enter a valid integer.")


def read_float(prompt: str) -> float:
    while True:
        try:
            return float(input(prompt).strip())
        except ValueError:
            print("Please enter a valid number.")


# ---------- CLI ----------
def main():
    bank = Bank()

    menu = """
1) Create Account
2) Deposit
3) Withdraw
4) Transfer
5) Check Balance
6) List Accounts
0) Exit
"""

    while True:
        print(menu)
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                name = input("Name: ").strip()
                acc_type = input("Type (basic/savings): ").strip().lower()
                opening = read_float("Opening balance: ")
                acc_no = bank.create_account(name, opening, acc_type=acc_type)
                print(f"Account created. Account No: {acc_no}")

            elif choice == "2":
                acc_no = read_int("Account No: ")
                amount = read_float("Amount: ")
                bank.deposit(acc_no, amount)
                print("Deposit successful.")

            elif choice == "3":
                acc_no = read_int("Account No: ")
                amount = read_float("Amount: ")
                bank.withdraw(acc_no, amount)
                print("Withdraw successful.")

            elif choice == "4":
                from_no = read_int("From Account No: ")
                to_no = read_int("To Account No: ")
                amount = read_float("Amount: ")
                bank.transfer(from_no, to_no, amount)
                print("Transfer successful.")

            elif choice == "5":
                acc_no = read_int("Account No: ")
                acc = bank.get_account(acc_no)
                print(f"Balance: {acc.balance}")

            elif choice == "6":
                bank.list_accounts()

            elif choice == "0":
                print("Bye.")
                break

            else:
                print("Invalid choice.")

        except BankError as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()