import json
import hashlib
from dataclasses import dataclass, asdict, field
from typing import Optional


# ============================================================
# 1. Модель данных (Product)
# ============================================================
@dataclass
class Article:
    title: str = ""
    authors: list = field(default_factory=list)
    text: str = ""
    hash_code: str = ""
    hash_valid: Optional[bool] = None

    def to_dict(self):
        return asdict(self)

    def to_json(self, indent: int = 4) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


# ============================================================
# 2. Builder (абстрактный)
# ============================================================
class ArticleBuilder:
    """Абстрактный строитель статьи."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._article = Article()

    @property
    def article(self) -> Article:
        result = self._article
        self.reset()
        return result

    def set_title(self, title: str):
        raise NotImplementedError

    def set_authors(self, authors: list):
        raise NotImplementedError

    def set_text(self, text: str):
        raise NotImplementedError

    def set_hash(self, hash_code: str):
        raise NotImplementedError

    def verify_hash(self, algo: str = "sha256"):
        raise NotImplementedError


# ============================================================
# 3. ConcreteBuilder — парсит TXT и собирает Article
# ============================================================
class TxtArticleBuilder(ArticleBuilder):
    """Строитель статьи из текстового файла с проверкой хеша."""

    def set_title(self, title: str):
        self._article.title = title.strip()
        return self

    def set_authors(self, authors_raw: str):
        # "Иванов А.А., Петров Б.Б." -> ["Иванов А.А.", "Петров Б.Б."]
        self._article.authors = [a.strip() for a in authors_raw.split(",") if a.strip()]
        return self

    def set_text(self, text: str):
        # сохраняем как есть, но обрезаем крайние пустые строки
        self._article.text = text.strip("\n")
        return self

    def set_hash(self, hash_code: str):
        self._article.hash_code = hash_code.strip()
        return self

    def verify_hash(self, algo: str = "sha256"):
        """Сверяет хеш из файла с хешем от текста статьи."""
        h = hashlib.new(algo)
        h.update(self._article.text.encode("utf-8"))
        actual = h.hexdigest()
        self._article.hash_valid = (actual == self._article.hash_code.lower())
        return self

    # Удобный метод-«режиссёр» для парсинга файла целиком
    @classmethod
    def from_file(cls, path: str) -> Article:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()

        builder = cls()

        # Разделяем по строкам-разделителям "---"
        parts = [p.strip("\n") for p in raw.split("---")]
        if len(parts) < 3:
            raise ValueError("Некорректный формат файла: ожидается 3 блока, разделённых '---'")

        header_block, text_block, hash_block = parts[0], parts[1], parts[2]

        # --- Заголовок и авторы ---
        title, authors = "", ""
        for line in header_block.splitlines():
            line = line.strip()
            if line.lower().startswith("заголовок:"):
                title = line.split(":", 1)[1].strip()
            elif line.lower().startswith("авторы:"):
                authors = line.split(":", 1)[1].strip()

        # --- Текст статьи ---
        text = text_block.strip("\n")

        # --- Хеш ---
        hash_code = ""
        for line in hash_block.splitlines():
            line = line.strip()
            if line.lower().startswith("хеш:"):
                hash_code = line.split(":", 1)[1].strip()

        # --- Сборка через Builder ---
        builder.set_title(title)
        builder.set_authors(authors)
        builder.set_text(text)
        builder.set_hash(hash_code)
        builder.verify_hash()

        return builder.article


# ============================================================
# 4. Director (опционально) — управляет процессом сборки
# ============================================================
class ArticleDirector:
    def __init__(self, builder: ArticleBuilder):
        self._builder = builder

    def build_from_txt(self, path: str) -> Article:
        # Просто делегируем конкретному билдеру
        return self._builder.from_file(path)


# ============================================================
# 5. Точка входа
# ============================================================
def main():
    INPUT = "article.txt"
    OUTPUT = "article.json"

    article = TxtArticleBuilder.from_file(INPUT)

    print("=== Результат парсинга ===")
    print(f"Заголовок : {article.title}")
    print(f"Авторы    : {', '.join(article.authors)}")
    print(f"Текст     : {article.text!r}")
    print(f"Хеш       : {article.hash_code}")
    print(f"Хеш верен : {article.hash_valid}")
    print()

    if article.hash_valid:
        with open(OUTPUT, "w", encoding="utf-8") as f:
            f.write(article.to_json())
        print(f"[OK] JSON сохранён в {OUTPUT}")
    else:
        print("[ERROR] Хеш-код не совпадает с текстом статьи. JSON не сохранён.")


if __name__ == "__main__":
    main()