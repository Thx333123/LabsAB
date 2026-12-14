from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional


# ============================================================
# АБСТРАКТНАЯ СТРАТЕГИЯ
# ============================================================
class PaymentStrategy(ABC):
    """
    Общий интерфейс для всех стратегий оплаты.
    Любой новый метод оплаты должен реализовать этот интерфейс.
    """

    @abstractmethod
    def process_payment(self, amount: Decimal) -> bool:
        """
        Обрабатывает платёж на указанную сумму.
        Возвращает True при успехе, False при ошибке.
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Человекочитаемое название метода оплаты."""
        pass


# ============================================================
# КОНКРЕТНЫЕ СТРАТЕГИИ
# ============================================================
class CreditCardPayment(PaymentStrategy):
    def __init__(self, card_number: str, cvv: str, holder: str):
        self.card_number = card_number
        self.cvv = cvv
        self.holder = holder

    @property
    def name(self) -> str:
        return "Кредитная карта"

    def process_payment(self, amount: Decimal) -> bool:
        masked = "*" * (len(self.card_number) - 4) + self.card_number[-4:]
        print(f"[CreditCard] Списываем {amount} ₽ с карты {masked} ({self.holder})")
        # Здесь была бы интеграция с платёжным шлюзом
        return True


class PayPalPayment(PaymentStrategy):
    def __init__(self, email: str):
        self.email = email

    @property
    def name(self) -> str:
        return "PayPal"

    def process_payment(self, amount: Decimal) -> bool:
        print(f"[PayPal] Отправляем запрос на оплату {amount} ₽ для {self.email}")
        # Здесь был бы вызов PayPal API
        return True


class CashOnDeliveryPayment(PaymentStrategy):
    def __init__(self, address: str):
        self.address = address

    @property
    def name(self) -> str:
        return "Наличные при получении"

    def process_payment(self, amount: Decimal) -> bool:
        print(f"[CashOnDelivery] Заказ на {amount} ₽ будет оплачен наличными "
              f"при доставке по адресу: {self.address}")
        return True


class SberbankOnlinePayment(PaymentStrategy):
    """
    Стратегия оплаты через Сбербанк Онлайн.
    Требует интеграции с API Sberbank (имитация в примере).
    """

    def __init__(self, api_client, phone: str):
        # api_client — объект-обёртка над Sberbank API.
        # Инжектируется снаружи, чтобы стратегия не знала деталей SDK.
        self.api_client = api_client
        self.phone = phone

    @property
    def name(self) -> str:
        return "Сбербанк Онлайн"

    def process_payment(self, amount: Decimal) -> bool:
        print(f"[SberbankOnline] Создаём платёж на {amount} ₽ для {self.phone}")
        try:
            # Имитация вызова API Sberbank
            response = self.api_client.create_payment(
                amount=amount,
                phone=self.phone,
                description="Оплата заказа в интернет-магазине",
            )
            if response.get("status") == "OK":
                print(f"[SberbankOnline] Успех, id платежа: {response['payment_id']}")
                return True
            print(f"[SberbankOnline] Ошибка: {response}")
            return False
        except Exception as e:
            print(f"[SberbankOnline] Исключение при вызове API: {e}")
            return False


# ============================================================
# КЛАСС ORDER — контекст, использующий стратегию
# ============================================================
class Order:
    def __init__(self, order_id: str, amount: Decimal):
        self.order_id = order_id
        self.amount = amount
        self._payment_strategy: Optional[PaymentStrategy] = None

    def set_payment_strategy(self, strategy: PaymentStrategy) -> None:
        """Динамическая смена метода оплаты."""
        self._payment_strategy = strategy
        print(f"[Order {self.order_id}] Выбран метод оплаты: {strategy.name}")

    def checkout(self) -> bool:
        if self._payment_strategy is None:
            print(f"[Order {self.order_id}] Метод оплаты не выбран!")
            return False

        print(f"[Order {self.order_id}] Оформляем заказ на {self.amount} ₽ "
              f"через '{self._payment_strategy.name}'")
        return self._payment_strategy.process_payment(self.amount)


# ============================================================
# Имитация Sberbank API
# ============================================================
class FakeSberbankAPI:
    def create_payment(self, amount, phone, description):
        return {"status": "OK", "payment_id": f"SB-{hash((amount, phone)) & 0xFFFF:04X}"}


# ============================================================
# ТОЧКА ВХОДА
# ============================================================
if __name__ == "__main__":
    # ==========================================================
    # ИНСТРУКЦИЯ: как добавить новый метод оплаты (например, криптовалюту)
    # ==========================================================
    # 1. Создать новый класс-стратегию, наследующий PaymentStrategy.
    #    Пример:
    #
    #      class CryptoPayment(PaymentStrategy):
    #          def __init__(self, wallet_address: str, currency: str = "USDT"):
    #              self.wallet_address = wallet_address
    #              self.currency = currency
    #
    #          @property
    #          def name(self) -> str:
    #              return f"Криптовалюта ({self.currency})"
    #
    #          def process_payment(self, amount: Decimal) -> bool:
    #              # конвертация amount в криптовалюту по курсу,
    #              # вызов API биржи/платёжного провайдера,
    #              # ожидание подтверждения транзакции в блокчейне
    #              print(f"[Crypto] {amount} ₽ -> {self.currency} на {self.wallet_address}")
    #              return True
    #
    # 2. НИЧЕГО НЕ МЕНЯТЬ в классе Order, в PaymentStrategy
    #    и в существующих стратегиях — Open/Closed Principle соблюдён.
    #
    # 3. В месте выбора метода оплаты (UI, фабрика, конфиг)
    #    добавить создание экземпляра новой стратегии и передать
    #    её в order.set_payment_strategy(...).
    #
    # 4. (Опционально) При наличии фабрики PaymentStrategyFactory —
    #    добавить новый case/ключ в маппинг "код метода -> класс".
    #    Это единственная точка изменения инфраструктурного кода.
    #
    # 5. Добавить юнит-тесты для новой стратегии.
    # ==========================================================

    # Демонстрация работы
    sber_api = FakeSberbankAPI()

    order = Order(order_id="ORD-001", amount=Decimal("4990.00"))

    # Клиент может динамически менять способ оплаты
    order.set_payment_strategy(CreditCardPayment("4111111111111111", "123", "IVAN IVANOV"))
    order.checkout()

    print("-" * 60)

    order.set_payment_strategy(PayPalPayment("client@example.com"))
    order.checkout()

    print("-" * 60)

    order.set_payment_strategy(CashOnDeliveryPayment("г. Москва, ул. Ленина, д. 1"))
    order.checkout()

    print("-" * 60)

    order.set_payment_strategy(SberbankOnlinePayment(sber_api, "+79991234567"))
    order.checkout()