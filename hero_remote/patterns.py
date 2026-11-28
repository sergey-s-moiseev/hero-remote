"""Подтверждение знакомой тактики или решения в разных эпизодах."""

CONFIRMATIONS_REQUIRED = 3
MAX_PATTERNS = 256


def is_familiar(history, pattern):
    return history.get(pattern, (0, None))[0] >= CONFIRMATIONS_REQUIRED


def confirm(history, pattern, episode):
    count, latest = history.get(pattern, (0, None))
    if count >= CONFIRMATIONS_REQUIRED or latest == episode:
        return
    if pattern not in history and len(history) >= MAX_PATTERNS:
        del history[next(iter(history))]
    history[pattern] = (count + 1, episode)
