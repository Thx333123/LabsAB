from dataclasses import dataclass
from typing import List, Tuple, Optional
from copy import deepcopy


# ============================================================
# МОДЕЛЬ ТОВАРА
# ============================================================
@dataclass
class CartItem:
    product_id: int
    name: str
    price: float
    quantity: int

    def __str__(self) -> str:
        return f"{self.name} x{self.quantity} = {self.price * self.quantity:.2f} ₽"


# ============================================================
# MEMENTO — снимок состояния корзины
# ============================================================
class CartMemento:
    """
    Неизменяемый снимок состояния корзины.
    Хранит глубокую копию данных, чтобы изменения в оригинале
    не влияли на сохранённое состояние.
    """

    def __init__(self, items: List[CartItem], label: str = ""):
        # Глубокая копия — критично: иначе memento будет «жить» вместе с корзиной
        self._items: Tuple[CartItem, ...] = tuple(
            deepcopy(item) for item in items
        )
        self._label = label
        self._timestamp = None  # можно добавить datetime

    def get_items(self) -> List[CartItem]:
        """Возвращает копию сохранённых элементов (защита от изменения)."""
        return [deepcopy(item) for item in self._items]

    @property
    def label(self) -> str:
        return self._label

    def __str__(self) -> str:
        return f"Memento('{self._label}', items={len(self._items)})"


# ============================================================
# ORIGINATOR — корзина покупок
# ============================================================
class ShoppingCart:
    """
    Корзина. Умеет создавать снимки (save) и восстанавливаться из них (restore).
    """

    def __init__(self):
        self._items: List[CartItem] = []

    # ---------- Бизнес-логика ----------
    def add_item(self, item: CartItem) -> None:
        # Если товар уже есть — увеличиваем количество
        for existing in self._items:
            if existing.product_id == item.product_id:
                existing.quantity += item.quantity
                return
        self._items.append(deepcopy(item))

    def remove_item(self, product_id: int) -> bool:
        for i, item in enumerate(self._items):
            if item.product_id == product_id:
                del self._items[i]
                return True
        return False

    def change_quantity(self, product_id: int, quantity: int) -> bool:
        for item in self._items:
            if item.product_id == product_id:
                if quantity <= 0:
                    self._items.remove(item)
                else:
                    item.quantity = quantity
                return True
        return False

    def clear(self) -> None:
        self._items.clear()

    # ---------- Создание / восстановление снимков ----------
    def save(self, label: str = "") -> CartMemento:
        """Создать снимок текущего состояния."""
        return CartMemento(self._items, label)

    def restore(self, memento: CartMemento) -> None:
        """Восстановить состояние из снимка."""
        self._items = memento.get_items()

    # ---------- Информация ----------
    @property
    def total(self) -> float:
        return sum(item.price * item.quantity for item in self._items)

    @property
    def size(self) -> int:
        return len(self._items)

    def show(self) -> None:
        print(f"  Корзина ({self.size} поз., итого {self.total:.2f} ₽):")
        if not self._items:
            print("    (пусто)")
        for item in self._items:
            print(f"    - {item}")


# ============================================================
# CARETAKER — управляет мементами
# ============================================================
class Caretaker:
    """
    Хранит стек снимков и управляет отменой/повтором.
    НЕ изменяет содержимое мементов — только хранит ссылки.
    """

    def __init__(self, max_history: int = 50):
        self._undo_stack: List[CartMemento] = []
        self._redo_stack: List[CartMemento] = []
        self._max_history = max_history

    def backup(self, memento: CartMemento) -> None:
        """Сохранить точку восстановления. При переполнении — удалить старейшую."""
        if len(self._undo_stack) >= self._max_history:
            self._undo_stack.pop(0)  # FIFO: выбрасываем самый старый снимок
        self._undo_stack.append(memento)
        self._redo_stack.clear()  # новое действие сбрасывает redo-историю

    def undo(self, cart: ShoppingCart) -> bool:
        """Откатить корзину к предыдущему состоянию."""
        if not self._undo_stack:
            print("  [Caretaker] Нечего отменять")
            return False
        # Сохраняем текущее состояние в redo перед откатом
        current = cart.save("before-undo")
        memento = self._undo_stack.pop()
        cart.restore(memento)
        self._redo_stack.append(current)
        print(f"  [Caretaker] Отменено: восстановлен снимок '{memento.label}'")
        return True

    def redo(self, cart: ShoppingCart) -> bool:
        """Повторить отменённое действие."""
        if not self._redo_stack:
            print("  [Caretaker] Нечего повторять")
            return False
        current = cart.save("before-redo")
        memento = self._redo_stack.pop()
        cart.restore(memento)
        self._undo_stack.append(current)
        print(f"  [Caretaker] Повторено: восстановлен снимок '{memento.label}'")
        return True

    def show_history(self) -> None:
        print(f"  [Caretaker] Undo: {len(self._undo_stack)}, "
              f"Redo: {len(self._redo_stack)}")
        for i, m in enumerate(self._undo_stack, 1):
            print(f"    {i}. {m}")


# ============================================================
# ТОЧКА ВХОДА + ОТВЕТ НА ВОПРОС
# ============================================================
if __name__ == "__main__":
    cart = ShoppingCart()
    caretaker = Caretaker(max_history=10)

    # ---- Действие 1: добавляем смартфон ----
    caretaker.backup(cart.save("start"))
    cart.add_item(CartItem(1, "Смартфон X", 49990, 1))
    print("\nПосле добавления смартфона:")
    cart.show()

    # ---- Действие 2: добавляем наушники ----
    caretaker.backup(cart.save("после наушников"))
    cart.add_item(CartItem(2, "Наушники Y", 7990, 2))
    print("\nПосле добавления наушников:")
    cart.show()

    # ---- Действие 3: меняем количество наушников ----
    caretaker.backup(cart.save("изменение кол-ва"))
    cart.change_quantity(2, 3)
    print("\nПосле изменения количества наушников:")
    cart.show()

    # ---- Отмена последнего действия ----
    print("\n--- Undo ---")
    caretaker.undo(cart)
    cart.show()

    # ---- Ещё отмена ----
    print("\n--- Undo ---")
    caretaker.undo(cart)
    cart.show()

    # ---- Redo ----
    print("\n--- Redo ---")
    caretaker.redo(cart)
    cart.show()

    print("\nИстория caretaker:")
    caretaker.show_history()

    # ============================================================
    # ОТВЕТ НА ВОПРОС:
    #
    # 1. Как хранить НЕСКОЛЬКО точек сохранения?
    #    -> Caretaker использует СТЕК мементов (LIFO).
    #       Каждое действие -> push нового снимка.
    #       undo() -> pop() и restore().
    #       Для многократной отмены достаточно стека нужной глубины.
    #       Для реализации redo — второй стек (redo_stack):
    #       при undo текущее состояние пушится в redo, при redo —
    #       наоборот. Это даёт классическую пару undo/redo
    #       (как в редакторах).
    #
    # 2. Ограничения паттерна Memento:
    #    a) ПАМЯТЬ: каждый снимок — полная копия состояния.
    #       Для больших корзин/каталогов это дорого.
    #       Решения: лимит истории (max_history), снимки
    #       инкрементальные (хранить дельты), сериализация на диск.
    #    b) ПРОИЗВОДИТЕЛЬНОСТЬ: deepcopy при каждом save() может
    #       быть медленным. Решение: copy-on-write, ленивые снимки.
    #    c) ИНКАПСУЛЯЦИЯ: Memento должен быть неизменяемым снаружи.
    #       Мы храним tuple + deepcopy в get_items(), чтобы
    #       никто не мог испортить снимок.
    #    d) ЖИЗНЕННЫЙ ЦИКЛ: Caretaker не знает, когда освобождать
    #       мементы. Нужна политика: лимит, TTL, ручная очистка.
    #    e) СЕРИАЛИЗАЦИЯ: если состояние содержит сложные объекты
    #       (ссылки, соединения), снимок нельзя просто скопировать —
    #       нужна сериализация в устойчивый формат.
    #    f) КОНСИСТЕНТНОСТЬ: если между save() и restore() менялись
    #       внешние данные (цены), восстановление может дать
    #       «устаревшее» состояние — нужно решать, что считать истиной.
    # ============================================================