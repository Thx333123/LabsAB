from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


# ============================================================
# ИЕРАРХИЯ ТОВАРОВ (Element)
# ============================================================
class OrderElement(ABC):
    """
    Базовый элемент заказа.
    Ключевой момент: accept(visitor) — «двойная диспетчеризация».
    Элемент сам решает, какой метод посетителя вызвать.
    """

    @abstractmethod
    def accept(self, visitor: "Visitor") -> float:
        """Принять посетителя и вернуть результат его работы."""
        pass

    @abstractmethod
    def get_name(self) -> str:
        pass


class Product(OrderElement):
    """Товар — листовой элемент."""

    def __init__(self, name: str, price: float, weight: float,
                 category: str = "general", is_discounted: bool = False):
        self.name = name
        self.price = price
        self.weight = weight
        self.category = category
        self.is_discounted = is_discounted

    def accept(self, visitor: "Visitor") -> float:
        # Двойная диспетчеризация: вызывается конкретный метод посетителя
        return visitor.visit_product(self)

    def get_name(self) -> str:
        return self.name

    def __str__(self) -> str:
        return (f"Product({self.name}, {self.price:.2f} ₽, "
                f"{self.weight:.2f} кг, cat={self.category})")


class Box(OrderElement):
    """
    Контейнер (композит из лаб. №2).
    Может содержать товары и другие коробки.
    """

    def __init__(self, name: str, children: Optional[List[OrderElement]] = None):
        self.name = name
        self.children: List[OrderElement] = children or []

    def add(self, element: OrderElement) -> None:
        self.children.append(element)

    def remove(self, element: OrderElement) -> None:
        self.children.remove(element)

    def accept(self, visitor: "Visitor") -> float:
        return visitor.visit_box(self)

    def get_name(self) -> str:
        return self.name

    def __str__(self) -> str:
        return f"Box({self.name}, children={len(self.children)})"


# ============================================================
# АБСТРАКТНЫЙ ПОСЕТИТЕЛЬ
# ============================================================
class Visitor(ABC):
    """
    Интерфейс посетителя.
    Методы для каждого типа элемента + специализированные
    методы для скидок и налогов.
    """

    @abstractmethod
    def visit_product(self, product: Product) -> float:
        """Обработка товара."""
        pass

    @abstractmethod
    def visit_box(self, box: Box) -> float:
        """Обработка коробки (контейнера)."""
        pass

    @abstractmethod
    def visit_discount(self, product: Product) -> float:
        """Расчёт скидки для товара."""
        pass

    @abstractmethod
    def visit_tax(self, product: Product) -> float:
        """Расчёт налога для товара."""
        pass

    def get_total(self) -> float:
        """Итоговая сумма после обхода (по умолчанию 0)."""
        return 0.0


# ============================================================
# КОНКРЕТНЫЕ ПОСЕТИТЕЛИ
# ============================================================
class DeliveryCostCalculator(Visitor):
    """
    Расчёт стоимости доставки.
    Для коробки — базовая ставка + обход вложенных элементов.
    Для товара — вес * тариф по категории.
    """

    BASE_BOX_FEE = 50.0
    RATES = {
        "general": 10.0,
        "electronics": 15.0,
        "fragile": 25.0,
        "clothes": 8.0,
    }

    def __init__(self):
        self.total = 0.0
        self._depth = 0

    def visit_product(self, product: Product) -> float:
        rate = self.RATES.get(product.category, self.RATES["general"])
        cost = product.weight * rate
        self.total += cost
        return cost

    def visit_box(self, box: Box) -> float:
        box_fee = self.BASE_BOX_FEE * (1 + self._depth * 0.2)
        cost = box_fee
        self._depth += 1
        for child in box.children:
            cost += child.accept(self)
        self._depth -= 1
        return cost

    def visit_discount(self, product: Product) -> float:
        return 0.0  # доставка не учитывает скидки

    def visit_tax(self, product: Product) -> float:
        return 0.0  # налоги считает другой посетитель

    def get_total(self) -> float:
        return self.total


class TaxCalculator(Visitor):
    """
    Расчёт налогов.
    НДС 20% по умолчанию, пониженная ставка 10% для некоторых категорий.
    """

    VAT_DEFAULT = 0.20
    VAT_REDUCED = 0.10
    REDUCED_CATEGORIES = {"food", "books", "kids"}

    def __init__(self):
        self.total = 0.0

    def _tax_rate(self, product: Product) -> float:
        if product.category in self.REDUCED_CATEGORIES:
            return self.VAT_REDUCED
        return self.VAT_DEFAULT

    def visit_product(self, product: Product) -> float:
        tax = product.price * self._tax_rate(product)
        self.total += tax
        return tax

    def visit_box(self, box: Box) -> float:
        # Налог считается только по товарам, не по упаковке
        cost = 0.0
        for child in box.children:
            cost += child.accept(self)
        return cost

    def visit_discount(self, product: Product) -> float:
        return 0.0

    def visit_tax(self, product: Product) -> float:
        return self.visit_product(product)

    def get_total(self) -> float:
        return self.total


class DiscountCalculator(Visitor):
    """
    Расчёт скидок (пример расширения без правки существующих классов).
    Скидка 10% на электронику, 5% на одежду, 0% на остальное.
    """

    DISCOUNTS = {
        "electronics": 0.10,
        "clothes": 0.05,
    }

    def __init__(self):
        self.total = 0.0

    def visit_product(self, product: Product) -> float:
        if product.is_discounted:
            return 0.0
        rate = self.DISCOUNTS.get(product.category, 0.0)
        discount = product.price * rate
        self.total += discount
        return discount

    def visit_box(self, box: Box) -> float:
        total = 0.0
        for child in box.children:
            total += child.accept(self)
        return total

    def visit_discount(self, product: Product) -> float:
        return self.visit_product(product)

    def visit_tax(self, product: Product) -> float:
        return 0.0

    def get_total(self) -> float:
        return self.total


# ============================================================
# ОТЧЁТ-ПОСЕТИТЕЛЬ (для наглядной демонстрации)
# ============================================================
class ReportVisitor(Visitor):
    """Печатает дерево заказа с расчётами по каждому товару."""

    def __init__(self):
        self.lines: List[str] = []
        self._indent = 0

    def _pad(self) -> str:
        return "  " * self._indent

    def visit_product(self, product: Product) -> float:
        self.lines.append(f"{self._pad()}- {product}")
        return product.price

    def visit_box(self, box: Box) -> float:
        self.lines.append(f"{self._pad()}+ {box}")
        self._indent += 1
        for child in box.children:
            child.accept(self)
        self._indent -= 1
        return 0.0

    def visit_discount(self, product: Product) -> float:
        return 0.0

    def visit_tax(self, product: Product) -> float:
        return 0.0

    def print(self) -> None:
        print("\n".join(self.lines))


# ============================================================
# ТОЧКА ВХОДА + ОТВЕТ НА ВОПРОС
# ============================================================
if __name__ == "__main__":
    # ---------- Строим дерево заказа (композит) ----------
    main_box = Box("Основная посылка", [
        Product("Смартфон X", 49990, 0.3, "electronics"),
        Box("Коробка с аксессуарами", [
            Product("Чехол", 990, 0.1, "electronics"),
            Product("Наушники Y", 7990, 0.2, "electronics"),
        ]),
        Product("Книга V", 890, 0.4, "books"),
        Product("Футболка Z", 1990, 0.2, "clothes", is_discounted=True),
    ])

    # ---------- Обход разными посетителями ----------
    print("=== Структура заказа ===")
    main_box.accept(ReportVisitor())  # для отображения дерева нужен отдельный вызов

    report = ReportVisitor()
    main_box.accept(report)
    print("\n=== Дерево заказа ===")
    report.print()

    delivery = DeliveryCostCalculator()
    main_box.accept(delivery)
    print(f"\nСтоимость доставки: {delivery.get_total():.2f} ₽")

    tax = TaxCalculator()
    main_box.accept(tax)
    print(f"Сумма налога (НДС): {tax.get_total():.2f} ₽")

    discount = DiscountCalculator()
    main_box.accept(discount)
    print(f"Сумма скидок: {discount.get_total():.2f} ₽")

    # ============================================================
    # ОТВЕТ НА ВОПРОС:
    #
    # 1. Как расширять систему новыми типами расчётов (скидки)?
    #    -> Создать нового посетителя, наследующего Visitor,
    #       и реализовать в нём visit_product()/visit_box()/
    #       visit_discount()/visit_tax() под новую логику.
    #       В нашем примере так и появился DiscountCalculator —
    #       он был добавлен БЕЗ изменения Product, Box,
    #       DeliveryCostCalculator, TaxCalculator.
    #
    # 2. Какие изменения потребуются в коде?
    #    -> Только ДВА шага:
    #       a) Написать новый класс-посетитель (например,
    #          DiscountCalculator или PromoCodeVisitor).
    #       b) В клиентском коде вызвать:
    #             visitor = DiscountCalculator()
    #             main_box.accept(visitor)
    #             print(visitor.get_total())
    #       Иерархия элементов (Product, Box) и существующие
    #       посетители НЕ меняются — это соблюдение OCP.
    #
    # 3. Важное ограничение (trade-off) паттерна Visitor:
    #    -> Легко добавлять новые ОПЕРАЦИИ (посетителей),
    #       но ТРУДНО добавлять новые ТИПЫ ЭЛЕМЕНТОВ:
    #       при появлении нового класса, например GiftCard,
    #       придётся добавить метод visit_gift_card() во ВСЕ
    #       существующие посетители (интерфейс Visitor).
    #       Поэтому Visitor применяют, когда иерархия элементов
    #       стабильна, а операции над ней часто добавляются.
    #
    # 4. Двойная диспетчеризация:
    #    -> element.accept(visitor) -> visitor.visit_product(product).
    #       Элемент знает свой тип, посетитель — свою операцию;
    #       вместе они выбирают правильный метод во время выполнения.
    #
    # 5. Для скидок также можно комбинировать посетителей:
    #    -> Сначала DiscountCalculator (считает скидку),
    #       затем TaxCalculator с учётом скидки — если передать
    #       сумму скидки в конструктор TaxCalculator.
    #       Это позволяет строить цепочки расчётов без правки
    #       элементов заказа.
    # ============================================================