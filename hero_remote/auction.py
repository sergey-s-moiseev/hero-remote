"""A deterministic surface auction. Lots hold their original inventory stacks."""

from dataclasses import asdict, dataclass
from random import Random

from .inventory import Stack, roll_properties
from .npc_brain import HOUR_TICKS, VILLAGERS
from .world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS

LOTS_PER_SESSION = 3
BIDDERS_PER_LOT = 3
LOT_TICKS = 12
MAX_QUEUE = 30
TRADERS = ("auctioneer", "arrow_merchant", "herbalist", "fishmonger", "potter")
TRADER_GOODS = {
    "arrow_merchant": ("bow.2.1",),
    "herbalist": ("amulet.2.1",),
    "fishmonger": ("round_shield.2.1",),
    "potter": ("spell_robe.2.1",),
}


@dataclass
class Lot:
    id: int
    seller: str
    stack: Stack
    reserve: int

    def snapshot(self):
        return {"id": self.id, "seller": self.seller, "reserve": self.reserve, "item": self.stack.item,
                "quantity": self.stack.quantity, "rarity": self.stack.rarity}


def is_open(tick):
    return tick % DAY_CYCLE_TICKS < DAYLIGHT_TICKS


def commission(price):
    return (price + 9) // 10


class MarketAuction:
    def __init__(self, seed=0):
        self.pending = []
        self.lots = []
        self.claims = []
        self.next_id = 1
        self.session_tick = None
        self.lot_tick = None
        self.bids = []
        self.last_result = None
        self.fee_gold = 0
        self.last_hour = -1
        self.trader_gold = dict.fromkeys(TRADERS, 200)
        self.trader_gold.update({villager.id: 20 for villager in VILLAGERS})
        self.trader_stock = {actor: [Stack(item, rarity="green", property_ids=roll_properties(
            item, "green", seed=f"{seed}:{actor}:{item}")) for item in TRADER_GOODS.get(actor, ())]
                             for actor in self.trader_gold}
        self.trader_stock["herbalist"].append(Stack("potion", 12))

    def submit(self, seller, stack, reserve, tick):
        if not is_open(tick) or len(self.pending) >= MAX_QUEUE or stack.quantity <= 0 or reserve < 1:
            return None
        lot = Lot(self.next_id, seller, stack, reserve)
        self.next_id += 1
        self.pending.append(lot)
        return lot

    def _start_lot(self, seed, tick, offers):
        lot = self.lots[0]
        candidates = [(actor, limit) for actor, limit in offers(lot)
                      if actor != lot.seller and limit >= lot.reserve]
        rng = Random(f"market:{seed}:{self.session_tick}:{lot.id}")
        candidates.sort()
        rng.shuffle(candidates)
        self.bids = sorted(candidates[:BIDDERS_PER_LOT], key=lambda bid: -bid[1])
        self.lot_tick = tick

    def advance(self, seed, tick, offers, settle, return_lot):
        """Settle receives (lot, buyer, price, fee). Return callbacks may defer claims."""
        if self.claims and tick % HOUR_TICKS == 0:
            self.claims = [lot for lot in self.claims if not return_lot(lot)]
        if not is_open(tick):
            if self.lots:
                self.pending = self.lots + self.pending
                self.lots, self.bids, self.lot_tick = [], [], None
            return None
        hour = tick // HOUR_TICKS
        if not self.lots:
            phase = tick % DAY_CYCLE_TICKS
            if (not self.pending or tick % HOUR_TICKS or hour == self.last_hour
                    or phase + LOT_TICKS >= DAYLIGHT_TICKS):
                return None
            self.session_tick = tick
            self.last_hour = hour
            self.lots, self.pending = self.pending[:LOTS_PER_SESSION], self.pending[LOTS_PER_SESSION:]
            self._start_lot(seed, tick, offers)
        if tick < self.lot_tick + LOT_TICKS:
            return None
        lot = self.lots[0]
        result = {**lot.snapshot(), "buyer": None, "state": "returned", "price": 0, "fee": 0, "tick": tick}
        for index, (buyer, limit) in enumerate(self.bids):
            next_limit = self.bids[index + 1][1] if index + 1 < len(self.bids) else lot.reserve - 1
            price = max(lot.reserve, min(limit, next_limit + 1))
            fee = commission(price)
            if settle(lot, buyer, price, fee):
                self.fee_gold += fee
                result.update(buyer=buyer, state="sold", price=price, fee=fee)
                break
        if result["state"] == "returned" and not return_lot(lot):
            self.claims.append(lot)
        self.lots.pop(0)
        self.last_result = result
        self.bids, self.lot_tick = [], None
        if self.lots:
            self._start_lot(seed, tick, offers)
        return result

    def snapshot(self, tick):
        current = None
        if self.lots:
            lot = self.lots[0]
            reserve = lot.reserve
            top = self.bids[0][1] if self.bids else reserve
            target = min(top, self.bids[1][1] + 1) if len(self.bids) > 1 else reserve
            elapsed = min(LOT_TICKS, max(0, tick - self.lot_tick))
            current = {**lot.snapshot(), "price": reserve + (target - reserve) * elapsed // LOT_TICKS,
                       "end_tick": self.lot_tick + LOT_TICKS}
        return {"open": is_open(tick), "queued": len(self.pending), "session_tick": self.session_tick,
                "lot": current, "last_result": self.last_result.copy() if self.last_result else None}

    def dump(self):
        return {**vars(self), **{key: [asdict(lot) for lot in getattr(self, key)]
                                 for key in ("pending", "lots", "claims")},
                "trader_stock": {actor: [asdict(stack) for stack in stock]
                                 for actor, stock in self.trader_stock.items()}}

    @classmethod
    def load(cls, data):
        market = cls()
        for key, value in data.items():
            if key in ("pending", "lots", "claims"):
                value = [Lot(**{**row, "stack": Stack(**row["stack"])}) for row in value]
            if key == "bids":
                value = [tuple(bid) for bid in value]
            if key == "trader_stock":
                value = {actor: [Stack(**row) for row in stock] for actor, stock in value.items()}
            setattr(market, key, value)
        return market
