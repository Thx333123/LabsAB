from abc import ABC, abstractmethod
from decimal import Decimal
from typing import List


# ============================================================
# АБСТРАКТНЫЙ КЛАСС С ШАБЛОННЫМ МЕТОДОМ
# ============================================================
class OrderProcessing(ABC):
    """
    Базовый класс, определяющий СКЕЛЕТ алгоритма оформления заказа.
    Шаблонный метод process_order() — final: подклассы НЕ переопределяют
    порядок шагов, а только реализуют отдельные «крючки».
    """

    def process_order(self) -> None:
        """Шаблонный метод: общий алгоритм для всех типов заказов."""
        print(f"\n{'=' * 50}")
        print(f"Обработка заказа: {self.order_type}")
        print('=' * 50)

        self.select_items()          # общий шаг
        self.place_order()           # общий шаг
        self.pay()                   # общий шаг (с крючком)
        self.deliver()               # абстрактный шаг (переопределяется)
        self.finalize()              # крючок (опциональное переопределение)

    # ---------- Шаги, общие для всех типов ----------
    def select_items(self) -> None:
        print("[1] Выбор товаров: корзина загружена, количество проверено")

    def place_order(self) -> None:
        print("[2] Оформление заказа: данные клиента сохранены, заказ создан")

    def pay(self) -> None:
        print("[3] Оплата: стандартная оплата при получении")
        # Крючок: подкласс может вмешаться в процесс оплаты
        self.payment_hook()

    # ---------- Абстрактный шаг — обязателен для подклассов ----------
    @abstractmethod
    def deliver(self) -> None:
        """Способ доставки — уникален для каждого типа заказа."""
        pass

    # ---------- Крючки (hooks) — необязательны к переопределению ----------
    def payment_hook(self) -> None:
        """По умолчанию ничего не делает. Подклассы могут переопределить."""
        pass

    def finalize(self) -> None:
        """Завершение заказа. Можно переопределить для доп. логики."""
        print("[5] Заказ завершён: клиент получил подтверждение\n")

    @property
    @abstractmethod
    def order_type(self) -> str:
        """Название типа заказа для логов."""
        pass


# ============================================================
# КОНКРЕТНЫЕ ПОДКЛАССЫ
# ============================================================
class StandardOrderProcessing(OrderProcessing):
    """Стандартный заказ: обычная доставка."""

    @property
    def order_type(self) -> str:
        return "Стандартный заказ"

    def deliver(self) -> None:
        print("[4] Доставка: стандартная (3–5 рабочих дней), "
              "курьерская служба «Почта России»")


class ExpressOrderProcessing(OrderProcessing):
    """Экспресс-заказ: ускоренная доставка."""

    @property
    def order_type(self) -> str:
        return "Экспресс-заказ"

    def deliver(self) -> None:
        print("[4] Доставка: ЭКСПРЕСС (в течение 2 часов), "
              "курьер на электровелосипеде")

    def finalize(self) -> None:
        # Переопределяем крючок: экспресс требует дополнительного подтверждения
        print("[5] Экспресс-заказ: клиент получил SMS с трек-номером курьера\n")


class PrepaidOrderProcessing(OrderProcessing):
    """
    Заказ с предоплатой.
    Переопределяет шаг оплаты (через payment_hook) и доставку.
    """

    @property
    def order_type(self) -> str:
        return "Заказ с предоплатой"

    def pay(self) -> None:
        # Полностью переопределяем шаг оплаты: сначала предоплата 100%
        print("[3] Оплата: ПРЕДОПЛАТА 100% — требуется подтверждение платежа")
        self.payment_hook()

    def payment_hook(self) -> None:
        # Крючок: проверка поступления предоплаты
        print("    -> Проверка оплаты через платёжный шлюз: успешно")

    def deliver(self) -> None:
        print("[4] Доставка: отправка только после подтверждения предоплаты, "
              "стандартные сроки 3–5 дней")

    def finalize(self) -> None:
        print("[5] Заказ с предоплатой завершён: чек отправлен на email\n")


# ============================================================
# КЛАСС ORDER — контекст, выбирающий подходящий шаблонный метод
# ============================================================
class Order:
    """
    Заказ. Хранит данные и делегирует обработку
    соответствующей реализации OrderProcessing.
    """

    def __init__(self, order_id: str, amount: Decimal):
        self.order_id = order_id
        self.amount = amount
        self._processor: OrderProcessing | None = None

    def set_processor(self, processor: OrderProcessing) -> None:
        self._processor = processor

    def checkout(self) -> None:
        if self._processor is None:
            raise RuntimeError("Не выбран способ обработки заказа")
        print(f"\nЗаказ {self.order_id} на сумму {self.amount} ₽")
        self._processor.process_order()


# ============================================================
# ТОЧКА ВХОДА + ОТВЕТ НА ВОПРОС
# ============================================================
if __name__ == "__main__":
    # ---------- Демонстрация ----------
    order1 = Order("ORD-001", Decimal("4990.00"))
    order1.set_processor(StandardOrderProcessing())
    order1.checkout()

    order2 = Order("ORD-002", Decimal("7990.00"))
    order2.set_processor(ExpressOrderProcessing())
    order2.checkout()

    order3 = Order("ORD-003", Decimal("12990.00"))
    order3.set_processor(PrepaidOrderProcessing())
    order3.checkout()

    # ============================================================
    # ОТВЕТ НА ВОПРОС:
    #
    # 1. Как расширить систему новым типом заказа (предоплата)?
    #    -> Создать новый подкласс OrderProcessing (например,
    #       PrepaidOrderProcessing), переопределив в нём шаги,
    #       которые отличаются: deliver() (обязательно) и, при
    #       необходимости, pay()/finalize() (крючки).
    #
    # 2. Какие изменения в коде?
    #    -> НИ ОДНОГО изменения в существующих классах:
    #       OrderProcessing, StandardOrderProcessing,
    #       ExpressOrderProcessing, Order остаются нетронутыми.
    #       Только добавление нового класса + (в месте выбора)
    #       один вызов set_processor(PrepaidOrderProcessing()).
    #       Это соблюдение Open/Closed Principle.
    #
    # 3. Как реализовать предоплату в process_order()?
    #    -> Два варианта:
    #       а) Переопределить шаг pay() в подклассе, добавив
    #          проверку предоплаты (как сделано выше) — гибко;
    #       б) Использовать крючок payment_hook(), который базовый
    #          класс вызывает внутри pay() — минимальное вмешательство,
    #          сохраняет общий алгоритм оплаты.
    #    Предоплата реализуется как «дополнительная проверка»:
    #    после стандартного шага оплаты вызывается payment_hook(),
    #    который подтверждает поступление денег до перехода к deliver().
    #    Тем самым гарантируется: доставка не начнётся без предоплаты,
    #    а порядок шагов шаблонного метода остаётся неизменным.
    # ============================================================