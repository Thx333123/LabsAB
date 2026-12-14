from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


# ============================================================
# СТАТУСЫ ЗАКАЗА
# ============================================================
class OrderStatus(Enum):
    CREATED = "Оформлен"
    PROCESSING = "В обработке"
    SHIPPED = "Отправлен"
    DELIVERED = "Доставлен"
    CANCELLED = "Отменён"


@dataclass
class OrderEvent:
    """Событие изменения статуса — передаётся всем наблюдателям."""
    order_id: str
    old_status: OrderStatus
    new_status: OrderStatus
    timestamp: datetime
    comment: str = ""


# ============================================================
# АБСТРАКТНЫЙ НАБЛЮДАТЕЛЬ
# ============================================================
class Observer(ABC):
    """
    Общий интерфейс наблюдателя.
    Любой подписчик (клиент, менеджер, аналитика) реализует этот интерфейс.
    """

    @abstractmethod
    def update(self, event: OrderEvent) -> None:
        """Вызывается при изменении статуса заказа."""
        pass


# ============================================================
# КОНКРЕТНЫЕ НАБЛЮДАТЕЛИ
# ============================================================
class ClientNotification(Observer):
    """Уведомляет клиента об изменении статуса его заказа."""

    def __init__(self, client_name: str, email: str):
        self.client_name = client_name
        self.email = email

    def update(self, event: OrderEvent) -> None:
        print(
            f"[EMAIL -> {self.email}] Уважаемый(ая) {self.client_name}! "
            f"Статус заказа {event.order_id} изменён: "
            f"'{event.old_status.value}' -> '{event.new_status.value}'. "
            f"Время: {event.timestamp:%H:%M:%S}"
            + (f" | Комментарий: {event.comment}" if event.comment else "")
        )


class ManagerNotification(Observer):
    """Уведомляет менеджера магазина для контроля заказа."""

    def __init__(self, manager_name: str):
        self.manager_name = manager_name

    def update(self, event: OrderEvent) -> None:
        # Менеджер получает уведомления только по "значимым" событиям
        if event.new_status in (OrderStatus.PROCESSING, OrderStatus.CANCELLED):
            print(
                f"[CRM -> {self.manager_name}] Внимание! Заказ {event.order_id}: "
                f"'{event.old_status.value}' -> '{event.new_status.value}'. "
                f"Требуется действие."
            )
        else:
            print(
                f"[CRM -> {self.manager_name}] Заказ {event.order_id}: "
                f"'{event.old_status.value}' -> '{event.new_status.value}'."
            )


class AnalyticsSystem(Observer):
    """Аналитическая система — собирает статистику по статусам."""

    def __init__(self):
        self.history: List[OrderEvent] = []

    def update(self, event: OrderEvent) -> None:
        self.history.append(event)
        print(
            f"[Analytics] Зафиксировано событие #{len(self.history)}: "
            f"{event.order_id} -> {event.new_status.value}"
        )

    def report(self) -> None:
        print("\n=== Отчёт аналитики ===")
        counts = {}
        for e in self.history:
            counts[e.new_status.value] = counts.get(e.new_status.value, 0) + 1
        for status, count in counts.items():
            print(f"  {status}: {count}")
        print(f"  Всего событий: {len(self.history)}")


# ============================================================
# СУБЪЕКТ — класс Order
# ============================================================
class Order:
    """
    Заказ — субъект (Subject) в паттерне Observer.
    Хранит список подписчиков и оповещает их при смене статуса.
    """

    def __init__(self, order_id: str, customer: str):
        self.order_id = order_id
        self.customer = customer
        self._status: OrderStatus = OrderStatus.CREATED
        self._observers: List[Observer] = []

    # ---------- Управление подписчиками ----------
    def add_observer(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)
            print(f"[Order {self.order_id}] Подписан наблюдатель: "
                  f"{type(observer).__name__}")

    def remove_observer(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)
            print(f"[Order {self.order_id}] Отписан наблюдатель: "
                  f"{type(observer).__name__}")

    def notify_observers(self, event: OrderEvent) -> None:
        for observer in list(self._observers):
            try:
                observer.update(event)
            except Exception as e:
                # Изоляция сбоев: один наблюдатель не должен ломать других
                print(f"[Order {self.order_id}] Ошибка в наблюдателе "
                      f"{type(observer).__name__}: {e}")

    # ---------- Бизнес-логика ----------
    @property
    def status(self) -> OrderStatus:
        return self._status

    def set_status(self, new_status: OrderStatus, comment: str = "") -> None:
        if new_status == self._status:
            return
        old_status = self._status
        self._status = new_status
        event = OrderEvent(
            order_id=self.order_id,
            old_status=old_status,
            new_status=new_status,
            timestamp=datetime.now(),
            comment=comment,
        )
        print(f"\n--- Заказ {self.order_id}: "
              f"'{old_status.value}' -> '{new_status.value}' ---")
        self.notify_observers(event)


# ============================================================
# ТОЧКА ВХОДА
# ============================================================
if __name__ == "__main__":
    # ---------- Создаём заказ ----------
    order = Order(order_id="ORD-001", customer="Иван Иванов")

    # ---------- Создаём наблюдателей ----------
    client = ClientNotification("Иван Иванов", "ivan@example.com")
    manager = ManagerNotification("Петрова Анна")
    analytics = AnalyticsSystem()

    # ---------- Подписываем их на изменения ----------
    order.add_observer(client)
    order.add_observer(manager)
    order.add_observer(analytics)

    # ---------- Меняем статусы — все наблюдатели получают события ----------
    order.set_status(OrderStatus.PROCESSING, "Заказ принят в работу")
    order.set_status(OrderStatus.SHIPPED, "Передан в службу доставки")
    order.set_status(OrderStatus.DELIVERED, "Доставлен клиенту")

    # ---------- Отписываем одного наблюдателя ----------
    print()
    order.remove_observer(manager)

    # ---------- Отмена заказа: менеджер уже не получит уведомление ----------
    order.set_status(OrderStatus.CANCELLED, "Клиент отказался")

    # ---------- Отчёт аналитики ----------
    analytics.report()