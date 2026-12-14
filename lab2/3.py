from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict


# =====================================================================
#  IMPLEMENTOR: интерфейс способа вывода (куда логируем)
# =====================================================================
class LogOutput(ABC):
    """
    Реализация (Implementor). Определяет СПЕЦИФИЧЕСКИЕ методы вывода.
    Не знает, ЧТО логируется — только КУДА.
    """

    @abstractmethod
    def write(self, level: str, message: str) -> None:
        """Записать одну строку лога."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Освободить ресурсы (файл, соединение...)."""
        ...


# ---- Конкретные реализации ----
class ConsoleOutput(LogOutput):
    def write(self, level: str, message: str) -> None:
        print(f"[{level}] {message}")

    def close(self) -> None:
        print("ConsoleOutput: закрыт")


class FileOutput(LogOutput):
    def __init__(self, filename: str):
        self.filename = filename
        self._lines: List[str] = []   # для демо пишем в память, а не на диск

    def write(self, level: str, message: str) -> None:
        self._lines.append(f"[{level}] {message}")

    def close(self) -> None:
        # В реальном коде: with open(self.filename, "a") as f: ...
        print(f"FileOutput('{self.filename}'): записано {len(self._lines)} строк:")
        for line in self._lines:
            print("   ", line)


class DatabaseOutput(LogOutput):
    """Имитация записи в БД (в реальности — INSERT в таблицу logs)."""

    def __init__(self, table: str = "logs"):
        self.table = table
        self._records: List[Dict[str, str]] = []

    def write(self, level: str, message: str) -> None:
        self._records.append({"level": level, "message": message})

    def close(self) -> None:
        print(f"DatabaseOutput('{self.table}'): сохранено {len(self._records)} записей")
        for r in self._records:
            print("   ", r)


# =====================================================================
#  ABSTRACTION: абстрактный класс логирования (общее поведение)
# =====================================================================
class Logger(ABC):
    """
    Абстракция (Abstraction). Содержит ссылку на Implementor (LogOutput)
    и реализует ОБЩЕЕ поведение логирования (форматирование, уровни).
    Конкретные логгеры (RefinedAbstraction) добавляют своё.
    """

    def __init__(self, output: LogOutput):
        self._output = output          # ← МОСТ: композиция вместо наследования

    # --- общее поведение для всех логгеров ---
    def _log(self, level: str, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._output.write(level, f"{timestamp} | {message}")

    def info(self, message: str) -> None:
        self._log("INFO", message)

    def warning(self, message: str) -> None:
        self._log("WARN", message)

    def error(self, message: str) -> None:
        self._log("ERROR", message)

    def close(self) -> None:
        self._output.close()

    # --- «специфические» методы, реализуются потомками ---
    @abstractmethod
    def log_event(self, event: str, **details) -> None:
        """Логирование бизнес-события (у каждого логгера своё)."""
        ...


# =====================================================================
#  REFINED ABSTRACTIONS: конкретные логгеры магазина
# =====================================================================
class OrderLogger(Logger):
    """Логирует события заказов."""

    def log_event(self, event: str, **details) -> None:
        parts = [f"{k}={v}" for k, v in details.items()]
        self.info(f"ORDER::{event} | " + " ".join(parts))


class PaymentLogger(Logger):
    """Логирует платежи — со своей спецификой (маскировка данных)."""

    def log_event(self, event: str, **details) -> None:
        # маскируем номер карты, если передан
        if "card" in details:
            card = str(details["card"])
            details["card"] = "****" + card[-4:]
        parts = [f"{k}={v}" for k, v in details.items()]
        self.info(f"PAYMENT::{event} | " + " ".join(parts))


class SecurityLogger(Logger):
    """Логирует безопасность — всё пишет как WARN/ERROR."""

    def log_event(self, event: str, **details) -> None:
        parts = [f"{k}={v}" for k, v in details.items()]
        self.warning(f"SECURITY::{event} | " + " ".join(parts))


# =====================================================================
#  ДЕМОНСТРАЦИЯ: две иерархии комбинируются свободно
# =====================================================================
if __name__ == "__main__":
    print("=" * 70)
    print("1) Заказы → в консоль")
    print("=" * 70)
    console = ConsoleOutput()
    order_log_console = OrderLogger(console)
    order_log_console.log_event("CREATED", order_id=101, total=4500, user="ivan")
    order_log_console.log_event("SHIPPED", order_id=101, courier="CDEK")

    print("\n" + "=" * 70)
    print("2) Платежи → в файл (та же абстракция, другая реализация)")
    print("=" * 70)
    file_out = FileOutput("payments.log")
    payment_log_file = PaymentLogger(file_out)
    payment_log_file.log_event("PAID", order_id=101, card="1234567812345678", amount=4500)
    payment_log_file.log_event("REFUNDED", order_id=101, amount=4500)
    payment_log_file.close()

    print("\n" + "=" * 70)
    print("3) Безопасность → в БД (снова другие комбинации)")
    print("=" * 70)
    db = DatabaseOutput("security_logs")
    security_log_db = SecurityLogger(db)
    security_log_db.log_event("LOGIN_FAILED", user="ivan", ip="10.0.0.5")
    security_log_db.log_event("SUSPICIOUS_ACTIVITY", user="ivan", reason="many_attempts")
    security_log_db.close()

    print("\n" + "=" * 70)
    print("4) Свободная комбинация: тот же OrderLogger, но в БД")
    print("=" * 70)
    db2 = DatabaseOutput("order_logs")
    order_log_db = OrderLogger(db2)
    order_log_db.log_event("CREATED", order_id=102, total=999)
    order_log_db.close()    