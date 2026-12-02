"""Account presence and active deity age."""

from calendar import monthrange
from dataclasses import dataclass, replace
from datetime import UTC, datetime


def limbo_deadline(last_entry_at):
    entry = datetime.fromtimestamp(last_entry_at, UTC)
    year, month = divmod(entry.year * 12 + entry.month - 1 + 3, 12)
    month += 1
    return entry.replace(year=year, month=month, day=min(entry.day, monthrange(year, month)[1])).timestamp()


@dataclass(frozen=True)
class GodPresence:
    id: str
    name: str
    created_at: float
    last_entry_at: float
    limbo_started_at: float | None = None
    limbo_seconds: float = 0

    def expire(self, now):
        if self.limbo_started_at is not None or now < (deadline := limbo_deadline(self.last_entry_at)):
            return self
        return replace(self, limbo_started_at=deadline)

    def enter(self, now):
        presence = self.expire(now)
        interval = 0 if presence.limbo_started_at is None else max(0, now - presence.limbo_started_at)
        return replace(presence, last_entry_at=max(now, self.last_entry_at),
                       limbo_started_at=None, limbo_seconds=self.limbo_seconds + interval)

    def public(self, now):
        active_until = now if self.limbo_started_at is None else self.limbo_started_at
        return {"id": self.id, "name": self.name,
                "age_seconds": int(max(0, active_until - self.created_at - self.limbo_seconds))}
