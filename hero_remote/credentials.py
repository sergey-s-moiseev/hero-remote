"""Доступ к ключам провайдеров локального стенда."""
from os import environ
from pathlib import Path


_KEY_DIR = Path(__file__).resolve().parents[1] / ".keys"
_FILES = {"jev": "jev.ai", "deepseek": "deepseek.api"}


def load_credential(name: str) -> str | None:
    secret_path = environ.get(f"HERO_REMOTE_{name.upper()}_API_KEY_FILE")
    path = Path(secret_path) if secret_path else _KEY_DIR / _FILES[name]
    try:
        token = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        if secret_path:
            raise ValueError(f"Файл ключа {name} не найден") from None
        return None
    except (OSError, UnicodeError):
        raise ValueError(f"Не удалось прочитать ключ {name}") from None
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError(f"Проверьте формат ключа {name}")
    return token


def load_credentials() -> dict[str, str]:
    return {name: token for name in _FILES if (token := load_credential(name)) is not None}
