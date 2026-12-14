from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Callable


# ============================================================
# МОДЕЛЬ ДАННЫХ
# ============================================================
@dataclass
class Product:
    id: int
    name: str
    category: str
    price: float
    popularity: int  # условный рейтинг / число продаж

    def __str__(self) -> str:
        return (f"#{self.id} {self.name} [{self.category}] "
                f"— {self.price:.2f} ₽ (поп. {self.popularity})")


# ============================================================
# ИНТЕРФЕЙС ИТЕРАТОРА
# ============================================================
class CatalogIterator(ABC):
    """
    Общий интерфейс обхода каталога.
    has_next() / next() / next(count) / reset() / get_next(count)
    """

    @abstractmethod
    def has_next(self) -> bool:
        """Есть ли ещё элементы."""
        pass

    @abstractmethod
    def next(self) -> Optional[Product]:
        """Вернуть следующий элемент (или None, если кончились)."""
        pass

    @abstractmethod
    def next_batch(self, count: int) -> List[Product]:
        """
        Вернуть следующие `count` элементов одним списком.
        (это и есть Next(int count) / GetNext(int count) из задания)
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """Сбросить позицию в начало."""
        pass


# ============================================================
# БАЗОВЫЙ ИТЕРАТОР (общая логика)
# ============================================================
class BaseCatalogIterator(CatalogIterator):
    """
    Родитель для конкретных итераторов.
    Инкапсулирует позицию, has_next(), next(), next_batch(), reset().
    """

    def __init__(self, products: List[Product]):
        self._items: List[Product] = list(products)
        self._position: int = 0

    def has_next(self) -> bool:
        return self._position < len(self._items)

    def next(self) -> Optional[Product]:
        if not self.has_next():
            return None
        item = self._items[self._position]
        self._position += 1
        return item

    def next_batch(self, count: int) -> List[Product]:
        """Следующие `count` элементов (или сколько осталось)."""
        batch: List[Product] = []
        for _ in range(count):
            if not self.has_next():
                break
            batch.append(self.next())
        return batch

    def reset(self) -> None:
        self._position = 0

    @property
    def remaining(self) -> int:
        return len(self._items) - self._position

    def is_empty(self) -> bool:
        return len(self._items) == 0


# ============================================================
# КОНКРЕТНЫЕ ИТЕРАТОРЫ
# ============================================================
class CategoryIterator(BaseCatalogIterator):
    """
    Обход по категориям.
    Позволяет фильтровать по одной категории или по порядку категорий.
    """

    def __init__(self, products: List[Product],
                 category: Optional[str] = None,
                 category_order: Optional[List[str]] = None):
        if category is not None:
            filtered = [p for p in products if p.category == category]
        elif category_order is not None:
            filtered = sorted(
                [p for p in products if p.category in category_order],
                key=lambda p: category_order.index(p.category)
            )
        else:
            filtered = sorted(products, key=lambda p: p.category)
        super().__init__(filtered)


class PriceIterator(BaseCatalogIterator):
    """Обход по возрастанию цены (можно задать диапазон)."""

    def __init__(self, products: List[Product],
                 min_price: Optional[float] = None,
                 max_price: Optional[float] = None,
                 descending: bool = False):
        filtered = [
            p for p in products
            if (min_price is None or p.price >= min_price)
            and (max_price is None or p.price <= max_price)
        ]
        filtered.sort(key=lambda p: p.price, reverse=descending)
        super().__init__(filtered)


class PopularityIterator(BaseCatalogIterator):
    """Обход по убыванию популярности."""

    def __init__(self, products: List[Product],
                 min_popularity: int = 0):
        filtered = [p for p in products if p.popularity >= min_popularity]
        filtered.sort(key=lambda p: p.popularity, reverse=True)
        super().__init__(filtered)


# ============================================================
# КАТАЛОГ (контекст / агрегат)
# ============================================================
class Catalog:
    """
    Каталог товаров. Хранит данные и умеет выдавать подходящий итератор.
    Клиентский код работает только через интерфейс CatalogIterator.
    """

    def __init__(self, products: Optional[List[Product]] = None):
        self._products: List[Product] = products or []
        self._current_iterator: Optional[CatalogIterator] = None

    # ---------- Управление данными ----------
    def add_product(self, product: Product) -> None:
        self._products.append(product)

    def get_products(self) -> List[Product]:
        return list(self._products)

    @property
    def size(self) -> int:
        return len(self._products)

    # ---------- Фабричные методы итераторов ----------
    def category_iterator(self, category: Optional[str] = None) -> CatalogIterator:
        return CategoryIterator(self._products, category=category)

    def price_iterator(self, min_price: Optional[float] = None,
                       max_price: Optional[float] = None,
                       descending: bool = False) -> CatalogIterator:
        return PriceIterator(self._products, min_price, max_price, descending)

    def popularity_iterator(self, min_popularity: int = 0) -> CatalogIterator:
        return PopularityIterator(self._products, min_popularity)

    # ---------- Работа с текущим итератором ----------
    def set_iterator(self, iterator: CatalogIterator) -> None:
        self._current_iterator = iterator

    def traverse(self, batch_size: Optional[int] = None) -> List[Product]:
        """
        Обойти каталог текущим итератором.
        Если задан batch_size — используется next_batch().
        Возвращает список пройденных товаров.
        """
        if self._current_iterator is None:
            raise RuntimeError("Итератор не установлен")
        if not self._current_iterator.has_next():
            print("[Catalog] ВНИМАНИЕ: нет товаров, удовлетворяющих критерию")
            return []

        if batch_size:
            return self._current_iterator.next_batch(batch_size)

        result = []
        while self._current_iterator.has_next():
            result.append(self._current_iterator.next())
        return result


# ============================================================
# ТОЧКА ВХОДА + ОТВЕТ НА ВОПРОС
# ============================================================
if __name__ == "__main__":
    # ---------- Демонстрация ----------
    catalog = Catalog([
        Product(1, "Смартфон X", "Электроника", 49990, 950),
        Product(2, "Наушники Y", "Электроника", 7990, 1200),
        Product(3, "Футболка Z", "Одежда", 1990, 300),
        Product(4, "Джинсы W", "Одежда", 4990, 700),
        Product(5, "Книга V", "Книги", 890, 450),
    ])

    print("--- Обход по категории 'Электроника' ---")
    catalog.set_iterator(catalog.category_iterator("Электроника"))
    for p in catalog.traverse():
        print(" ", p)

    print("\n--- Обход по цене (по возрастанию, батчами по 2) ---")
    catalog.set_iterator(catalog.price_iterator())
    it = catalog._current_iterator
    while it.has_next():
        for p in it.next_batch(2):
            print(" ", p)

    print("\n--- Обход по популярности (топ-3) ---")
    catalog.set_iterator(catalog.popularity_iterator())
    for p in catalog.traverse(batch_size=3):
        print(" ", p)

    # ============================================================
    # ОТВЕТ НА ВОПРОС:
    # «Как обрабатывать ситуацию, когда в каталоге нет товаров,
    #  соответствующих критерию? Какие изменения внести?»
    #
    # 1. Пустой итератор — это валидное состояние, а НЕ ошибка.
    #    BaseCatalogIterator корректно работает с пустым списком:
    #    has_next() -> False, next() -> None, next_batch() -> [].
    #    Клиент обязан проверять has_next() перед next() — это
    #    контракт паттерна Iterator.
    #
    # 2. Явная проверка в Catalog.traverse():
    #    если итератор пуст — выводится предупреждение и возвращается [].
    #    Так пользователь видит «нет товаров», а не пустой экран.
    #
    # 3. Изменения в системе для удобства:
    #    a) Метод is_empty() в итераторе — быстрая проверка «пусто/нет».
    #    b) Свойство remaining — сколько осталось (для UI-пагинации).
    #    c) В Catalog.traverse() — fallback: если пусто, можно вернуть
    #       пустой список ИЛИ бросить исключение EmptyResultError
    #       (по выбору клиента через параметр strict).
    #    d) В UI-слое — показывать сообщение «Товары не найдены»
    #       и предлагать сбросить фильтры.
    #    e) Опционально: Null Object Pattern — NullIterator,
    #       который всегда has_next()=False, next()=None.
    #       Тогда клиенту не нужно делать отдельную проверку на None.
    #
    # 4. Инвариант: next() НИКОГДА не бросает исключение при конце
    #    коллекции — возвращает None. Это позволяет безопасно
    #    использовать итератор в циклах и батчах.
    # ============================================================