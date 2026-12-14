from __future__ import annotations
from abc import ABC, abstractmethod


# =====================================================================
#  ЗАГЛУШКИ: внешние API курьерской службы
# =====================================================================
class CourierServiceAPI:
    """
    Заглушка внешнего API курьерской службы.
    В реальности — HTTP-запросы к сервису (СДЭК, DHL, ...).
    """

    def track_status(self, tracking_number: str) -> str:
        statuses = {
            "EX0001": "в пути",
            "EX0002": "передан курьеру",
            "EX0003": "доставлен",
        }
        return statuses.get(tracking_number, "неизвестный номер")

    def calculate_express_cost(self, base_cost: float, days: int) -> float:
        urgency_multiplier = {1: 3.0, 2: 2.0, 3: 1.5}.get(days, 1.2)
        return round(base_cost * urgency_multiplier, 2)

    def create_express_order(self, order_id: int, days: int) -> str:
        return f"EX{order_id:04d}"


# =====================================================================
#  ABSTRACTION: базовая система доставки
# =====================================================================
class DeliverySystem(ABC):
    """Общие методы для любой системы доставки заказа."""

    @abstractmethod
    def calculate_cost(self, base_cost: float) -> float:
        """Итоговая стоимость доставки."""
        ...

    @abstractmethod
    def delivery_time(self) -> str:
        """Ориентировочное время доставки."""
        ...

    @abstractmethod
    def describe(self) -> str:
        """Описание способа доставки."""
        ...


# =====================================================================
#  CONCRETE COMPONENTS: способы доставки
# =====================================================================
class CourierDelivery(DeliverySystem):
    """Курьерская доставка."""

    def __init__(self, base_fee: float = 300.0):
        self.base_fee = base_fee

    def calculate_cost(self, base_cost: float) -> float:
        return self.base_fee

    def delivery_time(self) -> str:
        return "1–3 дня"

    def describe(self) -> str:
        return f"Курьерская доставка (базовый тариф {self.base_fee} ₽)"


class PostalDelivery(DeliverySystem):
    """Почтовая доставка."""

    def __init__(self, base_fee: float = 150.0):
        self.base_fee = base_fee

    def calculate_cost(self, base_cost: float) -> float:
        return self.base_fee

    def delivery_time(self) -> str:
        return "5–14 дней"

    def describe(self) -> str:
        return f"Почтовая доставка (тариф {self.base_fee} ₽)"


class PickupDelivery(DeliverySystem):
    """Самовывоз — бесплатно."""

    def calculate_cost(self, base_cost: float) -> float:
        return 0.0

    def delivery_time(self) -> str:
        return "сегодня"

    def describe(self) -> str:
        return "Самовывоз из пункта выдачи"


# =====================================================================
#  КЛАСС-ПОТОМОК: ExpressDeliverySystem (по guideline)
# =====================================================================
class ExpressDeliverySystem(DeliverySystem):
    """
    Конкретная реализация «экспресс-доставка».
    Содержит СОБСТВЕННЫЕ методы:
      • track_status()  — отслеживание статуса (через API курьерки);
      • express_cost()  — расчёт стоимости экспресс-доставки.
    """

    def __init__(self, order_id: int, days: int = 2,
                 api: CourierServiceAPI | None = None):
        self.order_id = order_id
        self.days = days
        self.api = api or CourierServiceAPI()
        self.tracking_number = self.api.create_express_order(order_id, days)

    # --- методы интерфейса DeliverySystem ---
    def calculate_cost(self, base_cost: float) -> float:
        return self.api.calculate_express_cost(base_cost, self.days)

    def delivery_time(self) -> str:
        return f"{self.days} дн. (экспресс)"

    def describe(self) -> str:
        return f"Экспресс-доставка за {self.days} дн. (трек {self.tracking_number})"

    # --- СПЕЦИФИЧЕСКИЕ методы экспресс-доставки ---
    def track_status(self) -> str:
        """Отслеживание статуса через API курьерской службы."""
        return self.api.track_status(self.tracking_number)

    def express_cost(self, base_cost: float) -> float:
        """Расчёт стоимости экспресс-доставки."""
        return self.api.calculate_express_cost(base_cost, self.days)


# =====================================================================
#  DECORATOR: базовый декоратор системы доставки
# =====================================================================
class DeliveryDecorator(DeliverySystem):
    """
    Базовый декоратор. Реализует тот же интерфейс DeliverySystem
    и хранит ссылку на оборачиваемый объект.
    """

    def __init__(self, wrapped: DeliverySystem):
        self._wrapped = wrapped          # ← обязательно ПЕРВОЙ строкой

    def calculate_cost(self, base_cost: float) -> float:
        return self._wrapped.calculate_cost(base_cost)

    def delivery_time(self) -> str:
        return self._wrapped.delivery_time()

    def describe(self) -> str:
        return self._wrapped.describe()

    # ✅ ПРОБРОС любых «дополнительных» методов вниз по цепочке.
    # Вызывается только если обычный поиск атрибута не удался.
    def __getattr__(self, name: str):
        if name == "_wrapped":           # защита от рекурсии
            raise AttributeError(name)
        return getattr(self._wrapped, name)


# =====================================================================
#  CONCRETE DECORATOR: ExpressDeliveryDecorator
# =====================================================================
class ExpressDeliveryDecorator(DeliveryDecorator):
    """
    Декоратор «экспресс-доставка».
    • Оборачивает любой DeliverySystem (курьер, почта, самовывоз).
    • Добавляет новые методы track_status() и express_cost().
    • Использует ExpressDeliverySystem для работы с API курьерки.
    """

    def __init__(self, wrapped: DeliverySystem, order_id: int, days: int = 2,
                 api: CourierServiceAPI | None = None):
        super().__init__(wrapped)
        self._express = ExpressDeliverySystem(order_id, days, api)

    # --- переопределяем поведение: экспресс ускоряет и удорожает ---
    def calculate_cost(self, base_cost: float) -> float:
        base_delivery = self._wrapped.calculate_cost(base_cost)
        express_extra = self._express.express_cost(base_cost)
        return round(base_delivery + express_extra, 2)

    def delivery_time(self) -> str:
        return f"{self._express.delivery_time()} (база: {self._wrapped.delivery_time()})"

    def describe(self) -> str:
        return (f"{self._wrapped.describe()} + "
                f"{self._express.describe()} [трек {self._express.tracking_number}]")

    # --- НОВЫЕ методы, которых нет у базового DeliverySystem ---
    def track_status(self) -> str:
        return self._express.track_status()

    def express_cost(self, base_cost: float) -> float:
        return self._express.express_cost(base_cost)


# =====================================================================
#  Дополнительный декоратор (для демонстрации стекирования)
# =====================================================================
class InsuranceDecorator(DeliveryDecorator):
    """Страховка доставки — 2% от стоимости товаров."""

    def calculate_cost(self, base_cost: float) -> float:
        return round(super().calculate_cost(base_cost) + base_cost * 0.02, 2)

    def describe(self) -> str:
        return f"{super().describe()} + страховка 2%"

    # track_status / express_cost НЕ дублируем — их пробросит __getattr__
    # из DeliveryDecorator вниз по цепочке.


# =====================================================================
#  КЛИЕНТ
# =====================================================================
if __name__ == "__main__":
    order_id = 42
    base_cost = 5000.0  # стоимость товаров

    print("=" * 72)
    print("БАЗОВЫЕ СПОСОБЫ ДОСТАВКИ (без изменений структуры)")
    print("=" * 72)
    base_deliveries = [
        CourierDelivery(base_fee=300),
        PostalDelivery(base_fee=150),
        PickupDelivery(),
    ]
    for d in base_deliveries:
        print(f"• {d.describe()}")
        print(f"  время: {d.delivery_time()}, доставка: {d.calculate_cost(base_cost)} ₽")

    print("\n" + "=" * 72)
    print("ЭКСПРЕСС-ДОСТАВКА через ДЕКОРАТОР (оборачиваем любую базовую)")
    print("=" * 72)
    for base in base_deliveries:
        express = ExpressDeliveryDecorator(base, order_id=order_id, days=2)
        print(f"• {express.describe()}")
        print(f"  время: {express.delivery_time()}")
        print(f"  доставка: {express.calculate_cost(base_cost)} ₽")
        print(f"  статус (API): {express.track_status()}")
        print(f"  чистая надбавка экспресса: {express.express_cost(base_cost)} ₽")
        print("-" * 72)

    print("\n" + "=" * 72)
    print("ДЕКОРАТОРЫ МОЖНО СТЕКОВАТЬ (экспресс + страховка)")
    print("=" * 72)
    stacked = InsuranceDecorator(
        ExpressDeliveryDecorator(CourierDelivery(300), order_id=order_id, days=1)
    )
    print(f"• {stacked.describe()}")
    print(f"  время: {stacked.delivery_time()}")
    print(f"  доставка: {stacked.calculate_cost(base_cost)} ₽")
    print(f"  статус: {stacked.track_status()}")      # ✅ работает благодаря __getattr__
    print(f"  надбавка экспресса: {stacked.express_cost(base_cost)} ₽")  # ✅ тоже работает

    print("\n" + "=" * 72)
    print("ВАЖНО: базовые классы CourierDelivery/PostalDelivery/PickupDelivery")
    print("НЕ изменялись — экспресс добавлен только через декоратор.")
    print("=" * 72)