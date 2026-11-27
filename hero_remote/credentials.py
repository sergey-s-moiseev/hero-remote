"""Доступ к ключам провайдеров локального стенда."""
from pathlib import Path


_KEY_DIR = Path(__file__).resolve().parents[1] / ".keys"
_FILES = {"jev": "jev.ai", "deepseek": "deepseek.api"}


def load_credentials() -> dict[str, str]:
    credentials = {}
    for name, filename in _FILES.items():
        try:
            token = (_KEY_DIR / filename).read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError):
            raise ValueError(f"Не удалось прочитать ключ {name}") from None
        if not token or not token.isascii() or not token.isprintable() or " " in token:
            raise ValueError(f"Проверьте формат ключа {name}")
        credentials[name] = token
    return credentials
