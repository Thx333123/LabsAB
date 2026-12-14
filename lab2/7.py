"""
Паттерн Proxy (Заместитель) на Python.
Каждый пример — самостоятельный и запускаемый.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Optional, List
import time


# =====================================================================
#  ПРИМЕР 1: Виртуальный прокси (Virtual Proxy) — ленивая загрузка
#  Классический сценарий: тяжёлый объект создаётся только при первом
#  обращении. Так работает, например, ленивая загрузка изображений.
# =====================================================================
class Image(ABC):
    @abstractmethod
    def display(self) -> str: ...


class RealImage(Image):
    """Тяжёлый объект — реальная загрузка с диска."""

    def __init__(self, filename: str):
        self.filename = filename
        self._load_from_disk()

    def _load_from_disk(self) -> None:
        print(f"    [RealImage] загрузка '{self.filename}' с диска... (долго)")
        time.sleep(0.01)   # имитация долгой операции

    def display(self) -> str:
        return f"🖼  показ '{self.filename}'"


class ImageProxy(Image):
    """Виртуальный прокси: создаёт RealImage только при первом display()."""

    def __init__(self, filename: str):
        self.filename = filename
        self._real: Optional[RealImage] = None

    def display(self) -> str:
        if self._real is None:
            self._real = RealImage(self.filename)   # ленивая инициализация
        return self._real.display()


# =====================================================================
#  ПРИМЕР 2: Защитный прокси (Protection Proxy) — контроль доступа
#  Так работают, например, обёртки над API с проверкой ролей.
# =====================================================================
class Document(ABC):
    @abstractmethod
    def read(self, user: str) -> str: ...

    @abstractmethod
    def write(self, user: str, text: str) -> str: ...


class RealDocument(Document):
    def __init__(self, title: str, content: str = ""):
        self.title = title
        self.content = content

    def read(self, user: str) -> str:
        return f"📄 '{self.title}': {self.content!r}"

    def write(self, user: str, text: str) -> str:
        self.content += text
        return f"✏  '{self.title}' обновлён"


class ProtectionProxy(Document):
    """Разрешает чтение всем, запись — только администратору."""

    def __init__(self, document: Document, admin_users: List[str]):
        self._doc = document
        self._admins = set(admin_users)

    def read(self, user: str) -> str:
        return self._doc.read(user)          # читать можно всем

    def write(self, user: str, text: str) -> str:
        if user not in self._admins:
            return f"⛔ '{user}' не имеет прав на запись в '{self._doc.title}'"
        return self._doc.write(user, text)


# =====================================================================
#  ПРИМЕР 3: Кэширующий прокси (Caching Proxy)
#  Так устроены, например, декораторы кэша в веб-клиентах:
#  httpx-cache, requests-cache, django-cache-machine.
# =====================================================================
class WeatherService(ABC):
    @abstractmethod
    def get_weather(self, city: str) -> str: ...


class RealWeatherService(WeatherService):
    """Медленный внешний API — каждый вызов «ходит в сеть»."""

    def get_weather(self, city: str) -> str:
        print(f"    [API] запрос погоды для '{city}'...")
        time.sleep(0.01)
        return f"☀  {city}: +22°C, ясно"


class CachingProxy(WeatherService):
    """Кэширует ответы — повторный запрос того же города бесплатен."""

    def __init__(self, service: WeatherService, ttl_seconds: float = 60.0):
        self._service = service
        self._ttl = ttl_seconds
        self._cache: Dict[str, tuple[float, str]] = {}

    def get_weather(self, city: str) -> str:
        now = time.time()
        if city in self._cache:
            ts, value = self._cache[city]
            if now - ts < self._ttl:
                print(f"    [CACHE] попадание для '{city}'")
                return value

        value = self._service.get_weather(city)
        self._cache[city] = (now, value)
        return value


# =====================================================================
#  ПРИМЕР 4: Удалённый прокси (Remote Proxy)
#  Так работают gRPC-стабы, XML-RPC-клиенты, Pyro, RPyC, Refit в .NET.
#  Клиент думает, что вызывает локальный метод, — а на деле идёт
#  сериализация и сетевой вызов.
# =====================================================================
class Calculator(ABC):
    @abstractmethod
    def add(self, a: int, b: int) -> int: ...


class RealCalculator(Calculator):
    """Настоящий объект, который живёт на «сервере»."""

    def add(self, a: int, b: int) -> int:
        return a + b


class RemoteCalculatorProxy(Calculator):
    """
    Прокси, который «притворяется» локальным объектом, но
    на самом деле сериализует вызов и отправляет его «по сети».
    Здесь сеть имитируется словарём — в реальности был бы HTTP/gRPC.
    """

    _SERVER = RealCalculator()   # условный «удалённый» объект

    def add(self, a: int, b: int) -> int:
        print(f"    [REMOTE] → сериализация add({a}, {b})")
        result = RemoteCalculatorProxy._SERVER.add(a, b)
        print(f"    [REMOTE] ← десериализация результата {result}")
        return result


# =====================================================================
#  ПРИМЕР 5: Логирующий прокси (Logging Proxy) — как unittest.mock / Moq
#  Перехватывает вызовы и записывает их. Именно так работают
#  Mock-объекты в тестах: unittest.mock.Mock — это динамический прокси.
# =====================================================================
class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: float) -> bool: ...


class StripeGateway(PaymentGateway):
    def charge(self, amount: float) -> bool:
        print(f"    [Stripe] списание {amount} ₽")
        return True


class LoggingProxy(PaymentGateway):
    """Записывает все вызовы — для аудита или тестов."""

    def __init__(self, gateway: PaymentGateway):
        self._gateway = gateway
        self.calls: List[tuple[str, tuple]] = []

    def charge(self, amount: float) -> bool:
        self.calls.append(("charge", (amount,)))
        print(f"    [LOG] charge({amount}) вызван")
        result = self._gateway.charge(amount)
        print(f"    [LOG] charge({amount}) → {result}")
        return result


# =====================================================================
#  ДЕМОНСТРАЦИЯ ВСЕХ ПЯТИ ПРОКСИ
# =====================================================================
def demo_section(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


if __name__ == "__main__":

    # ---------- 1. Virtual Proxy ----------
    demo_section("1. ВИРТУАЛЬНЫЙ ПРОКСИ (ленивая загрузка)")
    images: List[Image] = [ImageProxy("cat.jpg"), ImageProxy("dog.jpg")]
    print("  Объекты созданы, но тяжёлая загрузка ещё НЕ произошла.")
    print("  " + images[0].display())          # здесь грузится cat.jpg
    print("  " + images[0].display())          # второй раз — уже без загрузки
    print("  " + images[1].display())          # грузится dog.jpg

    # ---------- 2. Protection Proxy ----------
    demo_section("2. ЗАЩИТНЫЙ ПРОКСИ (контроль доступа)")
    doc = ProtectionProxy(RealDocument("Отчёт"), admin_users=["admin"])
    print("  " + doc.read("alice"))
    print("  " + doc.write("alice", " попытка взлома"))
    print("  " + doc.write("admin", " ОК"))
    print("  " + doc.read("alice"))

    # ---------- 3. Caching Proxy ----------
    demo_section("3. КЭШИРУЮЩИЙ ПРОКСИ")
    weather = CachingProxy(RealWeatherService(), ttl_seconds=60)
    print("  " + weather.get_weather("Москва"))
    print("  " + weather.get_weather("Москва"))   # из кэша
    print("  " + weather.get_weather("Казань"))

    # ---------- 4. Remote Proxy ----------
    demo_section("4. УДАЛЁННЫЙ ПРОКСИ (как gRPC/XML-RPC/Pyro)")
    calc = RemoteCalculatorProxy()
    print(f"  Результат: {calc.add(2, 3)}")

    # ---------- 5. Logging Proxy ----------
    demo_section("5. ЛОГИРУЮЩИЙ ПРОКСИ (как Mock в тестах)")
    logging_gw = LoggingProxy(StripeGateway())
    logging_gw.charge(1500)
    logging_gw.charge(2500)
    print(f"  Журнал вызовов: {logging_gw.calls}")