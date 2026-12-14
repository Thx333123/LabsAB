from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List


# ==================== Базовый компонент ====================
class WarehouseComponent(ABC):
    """Общий интерфейс для продуктов и коробок (и заказов)."""

    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @abstractmethod
    def get_price(self) -> float:
        """Возвращает суммарную стоимость компонента."""
        ...

    def add(self, component: "WarehouseComponent") -> None:
        raise NotImplementedError("Нельзя добавить вложенный элемент")

    def remove(self, component: "WarehouseComponent") -> None:
        raise NotImplementedError("Нельзя удалить вложенный элемент")

    def __str__(self) -> str:
        return f"{self.__class__.__name__}('{self._name}')"


# ==================== Лист: Продукт ====================
class Product(WarehouseComponent):
    """Простой продукт — конечный элемент дерева."""

    def __init__(self, name: str, price: float):
        super().__init__(name)
        if price < 0:
            raise ValueError("Цена не может быть отрицательной")
        self._price = price

    def get_price(self) -> float:
        return self._price


# ==================== Контейнер: Коробка ====================
class Box(WarehouseComponent):
    """Составной компонент — может содержать продукты и другие коробки."""

    def __init__(self, name: str):
        super().__init__(name)
        self._children: List[WarehouseComponent] = []

    def add(self, component: WarehouseComponent) -> None:
        self._children.append(component)

    def remove(self, component: WarehouseComponent) -> None:
        self._children.remove(component)

    def get_price(self) -> float:
        # Рекурсивно суммируем стоимость всех вложенных элементов
        return sum(child.get_price() for child in self._children)

    def __iter__(self):
        return iter(self._children)

    def __len__(self) -> int:
        return len(self._children)


# ==================== Заказ ====================
class Order(WarehouseComponent):
    """Заказ — тоже контейнер, но со своей спецификой (например, доставка)."""

    def __init__(self, name: str, delivery_cost: float = 0.0):
        super().__init__(name)
        self._children: List[WarehouseComponent] = []
        self._delivery_cost = delivery_cost

    def add(self, component: WarehouseComponent) -> None:
        self._children.append(component)

    def remove(self, component: WarehouseComponent) -> None:
        self._children.remove(component)

    def get_price(self) -> float:
        total = sum(child.get_price() for child in self._children)
        return total + self._delivery_cost

    def get_products_price(self) -> float:
        """Стоимость только товаров (без доставки)."""
        return sum(child.get_price() for child in self._children)


# ==================== Демонстрация ====================
def print_tree(component: WarehouseComponent, indent: int = 0) -> None:
    """Красивый вывод дерева для наглядности."""
    prefix = "  " * indent
    if isinstance(component, (Box, Order)):
        print(f"{prefix}📦 {component.name} — {component.get_price():.2f} ₽")
        for child in component._children:
            print_tree(child, indent + 1)
    else:
        print(f"{prefix}🛒 {component.name} — {component.get_price():.2f} ₽")


if __name__ == "__main__":
    # --- Собираем склад ---
    # Продукты
    milk = Product("Молоко", 89.90)
    bread = Product("Хлеб", 45.00)
    cheese = Product("Сыр", 350.00)
    apple = Product("Яблоко", 30.00)
    cola = Product("Кола", 120.00)
    chips = Product("Чипсы", 99.90)

    # Маленькая коробка с молочкой
    dairy_box = Box("Молочные продукты")
    dairy_box.add(milk)
    dairy_box.add(cheese)

    # Коробка со снеками
    snacks_box = Box("Снеки")
    snacks_box.add(chips)

    # Большая коробка с продуктами и вложенными коробками
    big_box = Box("Продуктовая коробка")
    big_box.add(bread)
    big_box.add(apple)
    big_box.add(dairy_box)
    big_box.add(cola)

    # --- Формируем заказы ---
    order1 = Order("Заказ №1", delivery_cost=300.0)
    order1.add(big_box)
    order1.add(snacks_box)

    # Заказ с продуктами без упаковки
    order2 = Order("Заказ №2", delivery_cost=150.0)
    order2.add(bread)
    order2.add(milk)

    # Заказ, содержащий другой заказ (как часть — например, опт)
    wholesale = Order("Оптовый заказ", delivery_cost=0.0)
    wholesale.add(order1)
    wholesale.add(order2)

    # --- Выводим результат ---
    print("=" * 50)
    print("СТРУКТУРА ЗАКАЗА:")
    print("=" * 50)
    print_tree(wholesale)

    print("\n" + "=" * 50)
    print(f"Стоимость заказа №1:        {order1.get_price():>10.2f} ₽")
    print(f"Стоимость заказа №2:        {order2.get_price():>10.2f} ₽")
    print(f"Общая стоимость (опт):      {wholesale.get_price():>10.2f} ₽")
    print("=" * 50)