from __future__ import annotations
from dataclasses import dataclass
from abc import ABC, abstractmethod
from typing import Dict, Type


# ============================================================
# 1. Абстрактные продукты (Product)
# ============================================================
class AudioTrack(ABC):
    language: str = ""

    @abstractmethod
    def play(self) -> str:
        ...


class Subtitles(ABC):
    language: str = ""

    @abstractmethod
    def show(self) -> str:
        ...


# ============================================================
# 2. Конкретные продукты — русский
# ============================================================
class RussianAudio(AudioTrack):
    language = "ru"

    def play(self) -> str:
        return "[RU] Звуковая дорожка на русском языке"


class RussianSubtitles(Subtitles):
    language = "ru"

    def show(self) -> str:
        return "[RU] Субтитры на русском языке"


# ============================================================
# 3. Конкретные продукты — английский
# ============================================================
class EnglishAudio(AudioTrack):
    language = "en"

    def play(self) -> str:
        return "[EN] Audio track in English"


class EnglishSubtitles(Subtitles):
    language = "en"

    def show(self) -> str:
        return "[EN] Subtitles in English"


# ============================================================
# 4. Конкретные продукты — немецкий
# ============================================================
class GermanAudio(AudioTrack):
    language = "de"

    def play(self) -> str:
        return "[DE] Audiospur auf Deutsch"


class GermanSubtitles(Subtitles):
    language = "de"

    def show(self) -> str:
        return "[DE] Untertitel auf Deutsch"


# ============================================================
# 5. Abstract Factory
# ============================================================
class FilmFactory(ABC):
    """Абстрактная фабрика: создаёт согласованное семейство продуктов."""

    @abstractmethod
    def create_audio(self) -> AudioTrack:
        ...

    @abstractmethod
    def create_subtitles(self) -> Subtitles:
        ...


# ============================================================
# 6. Конкретные фабрики
# ============================================================
class RussianFactory(FilmFactory):
    def create_audio(self) -> AudioTrack:
        return RussianAudio()

    def create_subtitles(self) -> Subtitles:
        return RussianSubtitles()


class EnglishFactory(FilmFactory):
    def create_audio(self) -> AudioTrack:
        return EnglishAudio()

    def create_subtitles(self) -> Subtitles:
        return EnglishSubtitles()


class GermanFactory(FilmFactory):
    def create_audio(self) -> AudioTrack:
        return GermanAudio()

    def create_subtitles(self) -> Subtitles:
        return GermanSubtitles()


# Реестр фабрик по коду языка — удобно расширять
FACTORY_REGISTRY: Dict[str, Type[FilmFactory]] = {
    "ru": RussianFactory,
    "en": EnglishFactory,
    "de": GermanFactory,
}


def get_factory(lang: str) -> FilmFactory:
    lang = lang.lower()
    if lang not in FACTORY_REGISTRY:
        raise ValueError(f"Язык '{lang}' не поддерживается. Доступны: {list(FACTORY_REGISTRY)}")
    return FACTORY_REGISTRY[lang]()


# ============================================================
# 7. Клиент — сам «Кинопрокат»
# ============================================================
@dataclass
class Film:
    """Описание киноленты (метаданные, не зависит от языка)."""
    title: str
    year: int


class FilmRental:
    """
    Клиент Abstract Factory.
    Хранит выбранный фильм и текущий язык комплекта (аудио + субтитры).
    Смена языка пересоздаёт ОБА продукта через фабрику.
    """

    def __init__(self):
        self._film: Film | None = None
        self._language: str | None = None
        self._audio: AudioTrack | None = None
        self._subtitles: Subtitles | None = None
        self._factory: FilmFactory | None = None

    def order(self, film: Film, language: str) -> None:
        """Оформить заказ: фильм + язык (одновременно для аудио и субтитров)."""
        self._film = film
        self._apply_language(language)

    def change_language(self, language: str) -> None:
        """Смена языка — одинаково меняет и аудио, и субтитры."""
        if self._film is None:
            raise RuntimeError("Сначала оформите заказ фильма")
        self._apply_language(language)

    def _apply_language(self, language: str) -> None:
        """Внутренний метод: строит новую согласованную пару продуктов."""
        self._factory = get_factory(language)
        self._audio = self._factory.create_audio()
        self._subtitles = self._factory.create_subtitles()
        self._language = language.lower()
        # Постусловие-инвариант: языки должны совпадать
        assert self._audio.language == self._subtitles.language, \
            "Abstract Factory вернула несогласованные продукты!"

    # --- доступ к характеристикам ---
    @property
    def audio(self) -> AudioTrack:
        if self._audio is None:
            raise RuntimeError("Заказ не оформлен")
        return self._audio

    @property
    def subtitles(self) -> Subtitles:
        if self._subtitles is None:
            raise RuntimeError("Заказ не оформлен")
        return self._subtitles

    @property
    def language(self) -> str:
        return self._language or ""

    def info(self) -> str:
        if self._film is None:
            return "Заказ не оформлен"
        return (
            f"Фильм: {self._film.title} ({self._film.year})\n"
            f"Язык комплекта: {self.language}\n"
            f"  {self.audio.play()}\n"
            f"  {self.subtitles.show()}"
        )


# ============================================================
# 8. Демонстрация
# ============================================================
def main():
    catalog = {
        1: Film("Интерстеллар", 2014),
        2: Film("Начало", 2010),
        3: Film("Матрица", 1999),
    }

    print("=== Каталог фильмов ===")
    for i, f in catalog.items():
        print(f"  {i}. {f.title} ({f.year})")

    rental = FilmRental()

    # Заказ: фильм + язык
    rental.order(catalog[1], "ru")
    print("\n=== После заказа (ru) ===")
    print(rental.info())

    # Смена языка аудио — субтитры меняются автоматически (и наоборот)
    rental.change_language("en")
    print("\n=== Смена языка на en ===")
    print(rental.info())

    rental.change_language("de")
    print("\n=== Смена языка на de ===")
    print(rental.info())

    # Инвариант: аудио и субтитры всегда на одном языке
    assert rental.audio.language == rental.subtitles.language
    print("\n[OK] Инвариант соблюдён: аудио и субтитры на одном языке")

    # Ошибка при неподдерживаемом языке
    try:
        rental.change_language("fr")
    except ValueError as e:
        print(f"\n[ERROR] {e}")


if __name__ == "__main__":
    main()