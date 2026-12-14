from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# =====================================================================
#  ПОДСИСТЕМА 1: контекст БД пользователей
# =====================================================================
class UsersDB:
    """Отдельное подключение к БД пользователей. Клиент её НЕ видит."""

    def __init__(self, dsn: str):
        self.dsn = dsn
        self._users: Dict[int, dict] = {}
        self._next_id = 1
        self._connected = False

    # --- технические методы подключения ---
    def connect(self) -> None:
        if not self._connected:
            self._connected = True
            print(f"[UsersDB] подключено к {self.dsn}")

    def disconnect(self) -> None:
        self._connected = False
        print(f"[UsersDB] отключено от {self.dsn}")

    # --- бизнес-операции ---
    def insert_user(self, name: str, email: str) -> int:
        self.connect()
        uid = self._next_id
        self._next_id += 1
        self._users[uid] = {"id": uid, "name": name, "email": email}
        print(f"[UsersDB] INSERT user id={uid} name={name}")
        return uid

    def select_user(self, uid: int) -> Optional[dict]:
        self.connect()
        user = self._users.get(uid)
        print(f"[UsersDB] SELECT user id={uid} -> {user}")
        return user


# =====================================================================
#  ПОДСИСТЕМА 2: контекст БД заказов
# =====================================================================
class OrdersDB:
    """Отдельное подключение к БД заказов. Другой контекст, другой DSN."""

    def __init__(self, dsn: str):
        self.dsn = dsn
        self._orders: Dict[int, dict] = {}
        self._next_id = 1
        self._connected = False

    def open(self) -> None:
        if not self._connected:
            self._connected = True
            print(f"[OrdersDB] подключено к {self.dsn}")

    def close(self) -> None:
        self._connected = False
        print(f"[OrdersDB] отключено от {self.dsn}")

    def insert_order(self, user_id: int, total: float) -> int:
        self.open()
        oid = self._next_id
        self._next_id += 1
        self._orders[oid] = {"id": oid, "user_id": user_id, "total": total}
        print(f"[OrdersDB] INSERT order id={oid} user_id={user_id} total={total}")
        return oid

    def select_orders_by_user(self, user_id: int) -> List[dict]:
        self.open()
        result = [o for o in self._orders.values() if o["user_id"] == user_id]
        print(f"[OrdersDB] SELECT orders user_id={user_id} -> {len(result)} шт.")
        return result


# =====================================================================
#  ФАСАД: единый шлюз к обеим БД
# =====================================================================
@dataclass
class OrderInfo:
    order_id: int
    user_id: int
    total: float


class DataGateway:
    """
    Фасад (Facade). Скрывает UsersDB и OrdersDB, предоставляя
    клиенту простой высокоуровневый API. Клиент не знает:
      • сколько БД внутри;
      • какие у них методы (connect/open, insert_*);
      • как связывать данные между контекстами.
    """

    def __init__(self, users_dsn: str, orders_dsn: str):
        self._users_db = UsersDB(users_dsn)     # скрытая подсистема 1
        self._orders_db = OrdersDB(orders_dsn)  # скрытая подсистема 2

    # ---------- высокоуровневые операции для клиента ----------

    def register_user(self, name: str, email: str) -> int:
        """Создать пользователя. Клиент не знает, что это UsersDB."""
        return self._users_db.insert_user(name, email)

    def create_order(self, user_id: int, total: float) -> OrderInfo:
        """
        Создать заказ. Фасад сам проверяет, что пользователь существует,
        и координирует ДВЕ БД — клиенту это не видно.
        """
        user = self._users_db.select_user(user_id)
        if user is None:
            raise ValueError(f"Пользователь {user_id} не найден")

        oid = self._orders_db.insert_order(user_id, total)
        return OrderInfo(order_id=oid, user_id=user_id, total=total)

    def get_user_with_orders(self, user_id: int) -> dict:
        """
        Агрегирует данные из ДВУХ контекстов в один ответ.
        Это главный смысл фасада: клиент делает ОДИН вызов.
        """
        user = self._users_db.select_user(user_id)
        if user is None:
            raise ValueError(f"Пользователь {user_id} не найден")

        orders = self._orders_db.select_orders_by_user(user_id)
        total_spent = sum(o["total"] for o in orders)
        return {
            "user": user,
            "orders": orders,
            "orders_count": len(orders),
            "total_spent": total_spent,
        }

    # ---------- управление жизненным циклом подсистем ----------

    def shutdown(self) -> None:
        """Корректно закрыть обе БД одним вызовом."""
        self._users_db.disconnect()
        self._orders_db.close()


# =====================================================================
#  КЛИЕНТ: работает только с фасадом
# =====================================================================
if __name__ == "__main__":
    print("=" * 70)
    print("Клиент видит только DataGateway — обе БД скрыты")
    print("=" * 70)

    gateway = DataGateway(
        users_dsn="postgres://localhost:5432/users",
        orders_dsn="mysql://localhost:3306/orders",
    )

    # 1. Регистрация пользователей
    ivan = gateway.register_user("Иван", "ivan@shop.ru")
    anna = gateway.register_user("Анна", "anna@shop.ru")

    # 2. Создание заказов (фасад сам проверит существование пользователя)
    gateway.create_order(ivan, 4500.0)
    gateway.create_order(ivan, 1290.0)
    gateway.create_order(anna, 780.0)

    # 3. Один вызов — данные из ДВУХ баз
    print("\n" + "-" * 70)
    print("Сводка по пользователю (агрегация из UsersDB + OrdersDB):")
    info = gateway.get_user_with_orders(ivan)
    print(f"  Пользователь: {info['user']['name']} ({info['user']['email']})")
    print(f"  Заказов:      {info['orders_count']}")
    print(f"  Потрачено:    {info['total_spent']:.2f} ₽")

    # 4. Ошибка бизнес-логики — фасад сам её отдаёт клиенту
    print("\n" + "-" * 70)
    try:
        gateway.create_order(user_id=999, total=100)
    except ValueError as e:
        print(f"  ❌ {e}")

    # 5. Одно закрытие — обе подсистемы
    print("\n" + "-" * 70)
    gateway.shutdown()

    print("\n" + "=" * 70)
    print("Клиент НЕ обращался к UsersDB/OrdersDB напрямую — это и есть Facade")
    print("=" * 70)