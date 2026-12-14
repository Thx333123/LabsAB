from abc import ABC, abstractmethod
from typing import Optional, Dict, List


# ============================================================
# АБСТРАКТНОЕ СОСТОЯНИЕ
# ============================================================
class OrderState(ABC):
    """
    Базовое состояние заказа.
    Каждое конкретное состояние решает, какие переходы разрешены.
    """

    @property
    @abstractmethod
    def status(self) -> str:
        """Название состояния."""
        pass

    @abstractmethod
    def process_order(self, order: "Order") -> None:
        """Обработать заказ — перевести в следующее состояние."""
        pass

    def get_status(self) -> str:
        return self.status

    # ---------- Хуки: по умолчанию запрещены ----------
    def ship(self, order: "Order") -> None:
        raise InvalidTransitionError(
            f"Нельзя отправить заказ в состоянии '{self.status}'")

    def deliver(self, order: "Order") -> None:
        raise InvalidTransitionError(
            f"Нельзя доставить заказ в состоянии '{self.status}'")

    def cancel(self, order: "Order") -> None:
        raise InvalidTransitionError(
            f"Нельзя отменить заказ в состоянии '{self.status}'")

    def __str__(self) -> str:
        return self.status


# ============================================================
# ИСКЛЮЧЕНИЯ
# ============================================================
class InvalidTransitionError(Exception):
    """Недопустимый переход между состояниями."""
    pass


# ============================================================
# КОНКРЕТНЫЕ СОСТОЯНИЯ
# ============================================================
class NewState(OrderState):
    @property
    def status(self) -> str:
        return "Новый"

    def process_order(self, order: "Order") -> None:
        print("[New] Заказ принят в обработку")
        order.set_state(ProcessingState())

    def cancel(self, order: "Order") -> None:
        print("[New] Заказ отменён до обработки")
        order.set_state(CancelledState())


class ProcessingState(OrderState):
    @property
    def status(self) -> str:
        return "В обработке"

    def process_order(self, order: "Order") -> None:
        # Готов к отправке — но для отправки нужен отдельный метод ship()
        print("[Processing] Заказ собран, готов к отправке")
        order.set_state(ReadyToShipState())

    def cancel(self, order: "Order") -> None:
        print("[Processing] Заказ отменён на этапе обработки")
        order.set_state(CancelledState())


class ReadyToShipState(OrderState):
    """Промежуточное состояние между 'В обработке' и 'Отправлен'."""

    @property
    def status(self) -> str:
        return "Готов к отправке"

    def process_order(self, order: "Order") -> None:
        self.ship(order)

    def ship(self, order: "Order") -> None:
        print("[ReadyToShip] Заказ передан в службу доставки")
        order.set_state(ShippedState())

    def cancel(self, order: "Order") -> None:
        print("[ReadyToShip] Заказ отменён до передачи курьеру")
        order.set_state(CancelledState())


class ShippedState(OrderState):
    @property
    def status(self) -> str:
        return "Отправлен"

    def process_order(self, order: "Order") -> None:
        self.deliver(order)

    def deliver(self, order: "Order") -> None:
        print("[Shipped] Заказ доставлен клиенту")
        order.set_state(DeliveredState())

    # Отмена запрещена — товар уже в пути
    # (хук cancel наследуется из базового класса и бросает исключение)


class DeliveredState(OrderState):
    @property
    def status(self) -> str:
        return "Доставлен"

    def process_order(self, order: "Order") -> None:
        # Терминальное состояние — никаких переходов вперёд
        raise InvalidTransitionError(
            "Заказ уже доставлен — дальнейшая обработка невозможна")


class CancelledState(OrderState):
    @property
    def status(self) -> str:
        return "Отменён"

    def process_order(self, order: "Order") -> None:
        raise InvalidTransitionError(
            "Заказ отменён — обработка невозможна")


# ============================================================
# КЛАСС ORDER — контекст
# ============================================================
class Order:
    """
    Заказ. Делегирует поведение текущему состоянию.
    Хранит историю переходов для аудита.
    """

    def __init__(self, order_id: str):
        self.order_id = order_id
        self._state: OrderState = NewState()
        self._history: List[str] = [self._state.status]

    # ---------- Управление состоянием ----------
    @property
    def state(self) -> OrderState:
        return self._state

    def set_state(self, state: OrderState) -> None:
        """Единственная точка смены состояния (вызывается из состояний)."""
        old = self._state.status
        self._state = state
        self._history.append(state.status)
        print(f"    {self.order_id}: '{old}' -> '{state.status}'")

    # ---------- Публичные методы ----------
    def process_order(self) -> None:
        print(f"\n[{self.order_id}] Обработка (текущий статус: {self.get_status()})")
        self._state.process_order(self)

    def ship(self) -> None:
        print(f"\n[{self.order_id}] Отправка (текущий статус: {self.get_status()})")
        self._state.ship(self)

    def deliver(self) -> None:
        print(f"\n[{self.order_id}] Доставка (текущий статус: {self.get_status()})")
        self._state.deliver(self)

    def cancel(self) -> None:
        print(f"\n[{self.order_id}] Отмена (текущий статус: {self.get_status()})")
        self._state.cancel(self)

    def get_status(self) -> str:
        return self._state.get_status()

    # ---------- Информационные методы ----------
    def can_transition_to(self, target_status: str) -> bool:
        """Проверка, разрешён ли переход (без его выполнения)."""
        # Пробуем выполнить на копии — простой способ валидации
        # (в реальной системе — отдельная таблица допустимых переходов)
        return target_status in self.allowed_transitions()

    def allowed_transitions(self) -> Dict[str, List[str]]:
        """
        Возвращает словарь допустимых переходов для текущего состояния.
        Используется для UI (какие кнопки показывать).
        """
        return {
            "Новый": ["В обработке", "Отменён"],
            "В обработке": ["Готов к отправке", "Отменён"],
            "Готов к отправке": ["Отправлен", "Отменён"],
            "Отправлен": ["Доставлен"],
            "Доставлен": [],
            "Отменён": [],
        }.get(self._state.status, [])

    def history(self) -> List[str]:
        return list(self._history)

    def __str__(self) -> str:
        return f"Order {self.order_id}: {self.get_status()}"


# ============================================================
# ТОЧКА ВХОДА + ОТВЕТ НА ВОПРОС
# ============================================================
if __name__ == "__main__":
    order = Order("ORD-001")

    # Нормальный сценарий
    order.process_order()   # Новый -> В обработке
    order.process_order()   # В обработке -> Готов к отправке
    order.ship()            # Готов к отправке -> Отправлен
    order.deliver()         # Отправлен -> Доставлен

    # Попытка вернуть доставленный заказ в обработку
    try:
        order.process_order()
    except InvalidTransitionError as e:
        print(f"[ОШИБКА] {e}")

    # Попытка отменить доставленный заказ
    try:
        order.cancel()
    except InvalidTransitionError as e:
        print(f"[ОШИБКА] {e}")

    # Второй заказ — с отменой
    order2 = Order("ORD-002")
    order2.process_order()
    order2.cancel()
    try:
        order2.process_order()
    except InvalidTransitionError as e:
        print(f"[ОШИБКА] {e}")

    print("\nИстория ORD-001:", order.history())
    print("Допустимые переходы ORD-001:", order.allowed_transitions())

    # ============================================================
    # ОТВЕТ НА ВОПРОС:
    #
    # 1. Как обеспечить корректность переходов?
    #    -> Переходы инкапсулированы В САМИХ СОСТОЯНИЯХ.
    #       Каждый класс (NewState, ProcessingState и т.д.)
    #       реализует только те методы, которые для него допустимы.
    #       Недопустимые методы наследуются из базового OrderState
    #       и бросают InvalidTransitionError.
    #       Например, ShippedState НЕ переопределяет cancel() —
    #       значит, отменить отправленный заказ нельзя (товар в пути).
    #       DeliveredState вообще не реализует process_order() —
    #       терминальное состояние, дальше двигаться некуда.
    #
    # 2. Какие методы добавить для управления состояниями?
    #    a) set_state(state) — единственная точка смены состояния
    #       (вызывается только из состояний, не снаружи).
    #    b) process_order(), ship(), deliver(), cancel() —
    #       публичные методы Order, делегирующие текущему состоянию.
    #    c) can_transition_to(status) — проверка без выполнения
    #       (нужна для UI: какие кнопки показывать).
    #    d) allowed_transitions() — список допустимых следующих
    #       состояний для UI-навигации.
    #    e) history() — журнал переходов для аудита.
    #
    # 3. Дополнительные механизмы защиты:
    #    - Исключение InvalidTransitionError вместо «тихого» игнора.
    #    - Терминальные состояния (Delivered, Cancelled) не имеют
    #      исходящих переходов.
    #    - Единственная точка set_state() гарантирует, что переход
    #      всегда идёт через логику состояния, а не «в обход».
    #    - (Опционально) Таблица допустимых переходов
    #      (dict current -> [allowed]) для валидации в can_transition_to().
    # ============================================================