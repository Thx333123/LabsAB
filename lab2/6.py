from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple


# =====================================================================
#  FLYWEIGHT: внутреннее (разделяемое) состояние
# =====================================================================
@dataclass(frozen=True)          # неизменяемый → безопасно шарить
class ProductType:
    """
    Flyweight. Содержит ТОЛЬКО внутреннее состояние —
    то, что одинаково у всех товаров одного типа.
    """
    category: str
    brand: str
    unit: str
    tax_rate: float              # например, 0.20 — НДС
    warranty_months: int
    country: str


# =====================================================================
#  FACTORY: пул (кэш) флайвейтов
# =====================================================================
class ProductTypeFactory:
    """
    Фабрика с кэшем. Гарантирует, что для одинакового набора
    параметров возвращается ОДИН и тот же объект ProductType.
    """

    def __init__(self):
        self._cache: Dict[Tuple, ProductType] = {}
        self._hits = 0
        self._misses = 0

    def get_type(self, category: str, brand: str, unit: str,
                 tax_rate: float, warranty_months: int,
                 country: str) -> ProductType:
        key = (category, brand, unit, tax_rate, warranty_months, country)
        if key in self._cache:
            self._hits += 1
            return self._cache[key]

        self._misses += 1
        fw = ProductType(*key)
        self._cache[key] = fw
        return fw

    # --- статистика для демонстрации эффективности ---
    @property
    def size(self) -> int:
        return len(self._cache)

    def stats(self) -> str:
        total = self._hits + self._misses
        ratio = (self._hits / total * 100) if total else 0
        return (f"Flyweight-пул: {self.size} уникальных типов, "
                f"запросов: {total}, попаданий в кэш: {self._hits} "
                f"({ratio:.1f}%), промахов: {self._misses}")


# =====================================================================
#  CONTEXT: внешнее (уникальное) состояние
# =====================================================================
@dataclass
class Product:
    """
    Конкретный товар. Хранит ТОЛЬКО внешнее состояние
    (sku, цена, остаток) + ССЫЛКУ на разделяемый ProductType.
    """
    sku: str
    name: str
    price: float
    quantity: int
    type: ProductType            # ← ссылка на flyweight

    def total_price(self) -> float:
        """Цена с учётом налога — налог берётся из flyweight."""
        return round(self.price * self.quantity * (1 + self.type.tax_rate), 2)

    def describe(self) -> str:
        t = self.type
        return (f"{self.sku} | {self.name} | {self.price} ₽ × {self.quantity} "
                f"= {self.total_price()} ₽ "
                f"[{t.category}, {t.brand}, {t.unit}, "
                f"НДС {t.tax_rate:.0%}, гарантия {t.warranty_months} мес., {t.country}]")


# =====================================================================
#  КЛИЕНТ: корзина / каталог
# =====================================================================
class Catalog:
    def __init__(self, factory: ProductTypeFactory):
        self._factory = factory
        self._products: List[Product] = []

    def add_product(self, sku: str, name: str, price: float, quantity: int,
                    *, category: str, brand: str, unit: str,
                    tax_rate: float, warranty_months: int, country: str) -> Product:
        # получаем (или создаём) разделяемый тип
        ptype = self._factory.get_type(
            category, brand, unit, tax_rate, warranty_months, country
        )
        p = Product(sku, name, price, quantity, ptype)
        self._products.append(p)
        return p

    def print_all(self) -> None:
        for p in self._products:
            print("  " + p.describe())

    @property
    def factory(self) -> ProductTypeFactory:
        return self._factory


# =====================================================================
#  ДЕМОНСТРАЦИЯ
# =====================================================================
if __name__ == "__main__":
    factory = ProductTypeFactory()
    catalog = Catalog(factory)

    # --- Электроника: Apple ---
    catalog.add_product("SKU-001", "iPhone 15",      89990, 1,
                        category="electronics", brand="Apple", unit="шт",
                        tax_rate=0.20, warranty_months=12, country="Китай")
    catalog.add_product("SKU-002", "MacBook Air M3", 129990, 1,
                        category="electronics", brand="Apple", unit="шт",
                        tax_rate=0.20, warranty_months=12, country="Китай")
    catalog.add_product("SKU-003", "AirPods Pro",     24990, 2,
                        category="electronics", brand="Apple", unit="шт",
                        tax_rate=0.20, warranty_months=12, country="Китай")

    # --- Электроника: Samsung (другой бренд → другой flyweight) ---
    catalog.add_product("SKU-004", "Galaxy S24",      79990, 1,
                        category="electronics", brand="Samsung", unit="шт",
                        tax_rate=0.20, warranty_months=12, country="Корея")

    # --- Продукты: молочка, единица «литр», НДС 10% ---
    catalog.add_product("SKU-101", "Молоко 3.2%",        89, 10,
                        category="food", brand="Простоквашино", unit="л",
                        tax_rate=0.10, warranty_months=0, country="Россия")
    catalog.add_product("SKU-102", "Кефир 1%",           79, 5,
                        category="food", brand="Простоквашино", unit="л",
                        tax_rate=0.10, warranty_months=0, country="Россия")
    catalog.add_product("SKU-103", "Сыр Российский",    450, 3,
                        category="food", brand="Простоквашино", unit="кг",
                        tax_rate=0.10, warranty_months=0, country="Россия")

    # --- Книги: бумага, НДС 20%, гарантия не нужна ---
    catalog.add_product("SKU-201", "Чистый код",       1500, 1,
                        category="books", brand="Питер", unit="шт",
                        tax_rate=0.20, warranty_months=0, country="Россия")
    catalog.add_product("SKU-202", "Паттерны проектирования", 1800, 1,
                        category="books", brand="Питер", unit="шт",
                        tax_rate=0.20, warranty_months=0, country="Россия")

    print("=" * 100)
    print("КАТАЛОГ ТОВАРОВ")
    print("=" * 100)
    catalog.print_all()

    print("\n" + "=" * 100)
    print("СТАТИСТИКА FLYWEIGHT")
    print("=" * 100)
    print(f"  Всего товаров в каталоге: {len(catalog._products)}")
    print(f"  {factory.stats()}")
    print(f"  Экономия: вместо {len(catalog._products)} копий ProductType "
          f"хранится {factory.size} уникальных.")

    # --- Доказываем, что объекты реально разделяются ---
    print("\n" + "=" * 100)
    print("ПРОВЕРКА РАЗДЕЛЕНИЯ (одинаковые типы → один и тот же объект)")
    print("=" * 100)
    iphone = catalog._products[0]
    macbook = catalog._products[1]
    milk = catalog._products[4]
    kefir = catalog._products[5]

    print(f"  iPhone.type is MacBook.type: {iphone.type is macbook.type}")  # True
    print(f"  Молоко.type is Кефир.type:   {milk.type is kefir.type}")      # True
    print(f"  iPhone.type is Молоко.type:  {iphone.type is milk.type}")     # False
    print(f"  id(iphone.type) = {id(iphone.type)}")
    print(f"  id(macbook.type) = {id(macbook.type)}  ← тот же объект")