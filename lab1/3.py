from __future__ import annotations
import random
import copy
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Type


Cell = Tuple[int, int]  # (row, col)


# ============================================================
# 1. Prototype: абстрактная фигура
# ============================================================
class Figure(ABC):
    """Абстрактная фигура. Реализует интерфейс Prototype (clone)."""

    def __init__(self, name: str, cells: List[Cell]):
        self.name = name
        self.cells: List[Cell] = list(cells)

    # --- Prototype ---
    @abstractmethod
    def clone(self) -> "Figure":
        """Глубокая копия фигуры."""
        ...

    # --- вспомогательное ---
    @property
    def size(self) -> int:
        return len(self.cells)

    def is_super(self) -> bool:
        return self.size > FigureFactory.NORMAL_SIZE

    def __repr__(self) -> str:
        kind = "SUPER" if self.is_super() else "normal"
        return f"<{self.__class__.__name__} '{self.name}' size={self.size} [{kind}]>"

    def render(self) -> str:
        """Текстовая визуализация фигуры на минимальной сетке."""
        rows = max(r for r, _ in self.cells) + 1
        cols = max(c for _, c in self.cells) + 1
        grid = [["." for _ in range(cols)] for _ in range(rows)]
        for r, c in self.cells:
            grid[r][c] = "#"
        return "\n".join("".join(row) for row in grid)


# ============================================================
# 2. Конкретные Prototype-фигуры (обычные — 4 клетки)
# ============================================================
class Tetromino(Figure):
    """Обычная фигура (4 клетки)."""

    def clone(self) -> "Tetromino":
        # глубокая копия списка клеток
        return Tetromino(self.name, copy.deepcopy(self.cells))


# ============================================================
# 3. Конкретные Prototype-фигуры (супер — 5+ клеток)
# ============================================================
class SuperFigure(Figure):
    """Супер-фигура (больше 4 клеток)."""

    def __init__(self, name: str, cells: List[Cell], bonus: int = 0):
        super().__init__(name, cells)
        self.bonus = bonus  # доп. характеристика супер-фигуры

    def clone(self) -> "SuperFigure":
        return SuperFigure(self.name, copy.deepcopy(self.cells), self.bonus)

    def __repr__(self) -> str:
        base = super().__repr__()
        return f"{base[:-1]} bonus={self.bonus}>"


# ============================================================
# 4. Реестр прототипов
# ============================================================
class PrototypeRegistry:
    """Хранит эталонные фигуры и умеет их клонировать."""

    def __init__(self):
        self._normal: List[Figure] = []
        self._super: List[Figure] = []

    def register(self, figure: Figure) -> None:
        if figure.size > FigureFactory.NORMAL_SIZE:
            self._super.append(figure)
        else:
            self._normal.append(figure)

    def normal_prototypes(self) -> List[Figure]:
        return self._normal

    def super_prototypes(self) -> List[Figure]:
        return self._super


# ============================================================
# 5. Factory Method: абстрактная фабрика фигур
# ============================================================
class FigureFactory(ABC):
    """Абстрактная фабрика с методом create_figure() (Factory Method)."""

    NORMAL_SIZE = 4  # порог: <=4 — обычная, >4 — супер

    def __init__(self, registry: PrototypeRegistry):
        self._registry = registry

    @abstractmethod
    def create_figure(self) -> Figure:
        """Factory Method: создать (клонировать) фигуру."""
        ...


class NormalFigureFactory(FigureFactory):
    """Создаёт обычные фигуры (4 клетки), клонируя прототипы."""

    def create_figure(self) -> Figure:
        protos = self._registry.normal_prototypes()
        if not protos:
            raise RuntimeError("Нет зарегистрированных обычных фигур")
        return random.choice(protos).clone()


class SuperFigureFactory(FigureFactory):
    """Создаёт супер-фигуры (>4 клеток), клонируя прототипы."""

    def create_figure(self) -> Figure:
        protos = self._registry.super_prototypes()
        if not protos:
            raise RuntimeError("Нет зарегистрированных супер-фигур")
        return random.choice(protos).clone()


# ============================================================
# 6. Клиент — случайный выбор фигуры
# ============================================================
class FigureSpawner:
    """
    Случайно выбирает фабрику (обычная/супер) и через её Factory Method
    получает клонированную фигуру из реестра прототипов.
    """

    def __init__(self, registry: PrototypeRegistry,
                 super_probability: float = 0.3):
        self._normal_factory = NormalFigureFactory(registry)
        self._super_factory = SuperFigureFactory(registry)
        self._super_probability = super_probability

    def _pick_factory(self) -> FigureFactory:
        return (self._super_factory
                if random.random() < self._super_probability
                else self._normal_factory)

    def spawn(self) -> Figure:
        factory = self._pick_factory()
        return factory.create_figure()


# ============================================================
# 7. Заполнение реестра прототипами
# ============================================================
def build_default_registry() -> PrototypeRegistry:
    reg = PrototypeRegistry()

    # --- обычные тетромино (4 клетки) ---
    reg.register(Tetromino("I", [(0, 0), (0, 1), (0, 2), (0, 3)]))
    reg.register(Tetromino("O", [(0, 0), (0, 1), (1, 0), (1, 1)]))
    reg.register(Tetromino("T", [(0, 0), (0, 1), (0, 2), (1, 1)]))
    reg.register(Tetromino("L", [(0, 0), (1, 0), (2, 0), (2, 1)]))
    reg.register(Tetromino("S", [(0, 1), (0, 2), (1, 0), (1, 1)]))

    # --- супер-фигуры (5+ клеток) ---
    reg.register(SuperFigure("Plus", [
        (0, 1), (1, 0), (1, 1), (1, 2), (2, 1)
    ], bonus=10))
    reg.register(SuperFigure("U", [
        (0, 0), (0, 2), (1, 0), (1, 1), (1, 2)
    ], bonus=15))
    reg.register(SuperFigure("Long-L", [
        (0, 0), (1, 0), (2, 0), (3, 0), (3, 1)
    ], bonus=20))
    reg.register(SuperFigure("Cross", [
        (0, 0), (1, 0), (1, 1), (1, 2), (2, 0), (2, 2)
    ], bonus=25))  # 6 клеток

    return reg


# ============================================================
# 8. Демонстрация
# ============================================================
def main():
    random.seed(42)  # для воспроизводимости вывода

    registry = build_default_registry()
    spawner = FigureSpawner(registry, super_probability=0.4)

    print("=== Случайный выбор 8 фигур ===")
    figures = [spawner.spawn() for _ in range(8)]
    for i, f in enumerate(figures, 1):
        print(f"{i}. {f}")

    # --- демонстрация Prototype: клоны независимы от оригинала ---
    print("\n=== Проверка Prototype (глубокое копирование) ===")
    original = registry.normal_prototypes()[0]
    clone = original.clone()
    print(f"Оригинал : {original}, cells id={id(original.cells)}")
    print(f"Клон     : {clone},    cells id={id(clone.cells)}")
    clone.cells[0] = (99, 99)  # меняем клон
    print(f"После изменения клона оригинал не тронут: {original.cells[:1]}")
    assert original.cells != clone.cells, "Клон должен быть независим!"
    print("[OK] Клоны независимы — глубокое копирование работает")

    # --- визуализация пары фигур ---
    print("\n=== Визуализация ===")
    normal = registry.normal_prototypes()[2].clone()   # T
    super_ = registry.super_prototypes()[0].clone()    # Plus
    for f in (normal, super_):
        print(f"\n{f.name} ({f.size} клеток):")
        print(f.render())


if __name__ == "__main__":
    main()