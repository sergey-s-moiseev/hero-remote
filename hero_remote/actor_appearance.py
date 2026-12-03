"""Role-specific, save-stable looks for actors using the creator's weighted rigs."""
from dataclasses import dataclass, replace
from random import Random


@dataclass(frozen=True)
class ActorLook:
    gender: str
    build: int
    face: int
    hair: int
    color: str
    accent: str
    skin: tuple[int, ...]
    hair_color: tuple[int, ...]
    outfit: str = "workwear"
    hand: tuple[str, str, str, str, float] | None = None


def _look(gender, build, face, hair, color, accent, outfit="workwear",
          skin=(0, 1, 2, 3), hair_color=(0, 1, 2, 3), hand=None):
    return ActorLook(gender, build, face, hair, color, accent, skin, hair_color, outfit, hand)


TOWN_LOOKS = {
    "clerk": _look("male", 1, 6, 4, "#656286", "#c6a66c", "scholar"),
    "innkeeper": _look("female", 2, 5, 6, "#955545", "#d1b88f"),
    "caretaker": _look("male", 1, 7, 1, "#79735b", "#beae7c", "scholar"),
    "physician": _look("female", 0, 5, 0, "#c1b89c", "#718d72", "healer", (1, 2), (0, 1),
                       ("off_hand", "tome", "#816960", "#ad995f", .70)),
    "guard": _look("female", 2, 3, 5, "#415b76", "#c5a269", "guard"),
    "guild_registrar": _look("male", 1, 8, 7, "#526b70", "#b3ad83", "scholar"),
    "guild_instructor": _look("female", 2, 4, 9, "#6f4848", "#c2a378", "guard"),
    "guild_ranker": _look("male", 2, 2, 6, "#533c57", "#c5a466", "guard"),
    "guild_pet_trainer": _look("male", 2, 5, 0, "#686e4f", "#bc9a60", "scout", (0, 2), (1, 3),
                               ("off_hand", "tome", "#6c5946", "#a48364", .67)),
    "blacksmith": _look("male", 2, 3, 1, "#735146", "#ae805c", "workwear", (2, 3), (0,),
                        ("main_hand", "hammer", "#5a5755", "#82746d", .65)),
    "tavern_server": _look("female", 1, 1, 4, "#955d5a", "#dfc6a1"),
    "guild_server": _look("male", 0, 5, 5, "#727148", "#ad8c5d"),
    "ferryman": _look("female", 2, 3, 8, "#38636c", "#b69267", "workwear", (2, 3), (0, 2),
                       ("off_hand", "lantern", "#8e724f", "#775951", .73)),
    "quarry_master": _look("male", 0, 3, 8, "#8a7054", "#c0a778", "workwear", (0, 2), (1, 2),
                            ("off_hand", "lantern", "#665c52", "#948271", .77)),
    "harbor_master": _look("female", 1, 7, 6, "#285b68", "#dfb979", "scholar", (1, 3), (0, 2),
                           ("off_hand", "tome", "#705247", "#b38d57", .68)),
    "dockworker": _look("male", 2, 6, 7, "#805329", "#d9c68e", "workwear", (2, 3), (2, 3),
                        ("off_hand", "lantern", "#587171", "#b58a53", .72)),
    "west_ranger": _look("male", 1, 9, 3, "#526947", "#b9ac70", "scout"),
    "charcoal_burner": _look("female", 2, 8, 7, "#65504b", "#b9896f"),
    "forest_keeper": _look("male", 2, 4, 9, "#596147", "#af8b56", "scout"),
    "east_lookout": _look("female", 1, 6, 2, "#7c6343", "#bbad7b", "scout"),
    "auctioneer": _look("male", 2, 3, 4, "#715034", "#b29155", "scholar"),
    "arrow_merchant": _look("male", 0, 8, 5, "#605e3d", "#ab9e66"),
    "herbalist": _look("female", 1, 4, 7, "#4f7455", "#cebc8e", "healer"),
    "fishmonger": _look("female", 2, 1, 5, "#455e74", "#9fae99"),
    "potter": _look("male", 1, 6, 8, "#947053", "#bea07a"),
}
STREET_LOOKS = {
    "villager_basket": _look("female", 2, 4, 6, "#876354", "#c5ad7a", "workwear",
                            hand=("off_hand", "basket", "#986e47", "#c5a575", .78)),
    "villager_herbs": _look("female", 1, 5, 2, "#75586e", "#baa477", "scout",
                           hand=("off_hand", "herbs", "#527240", "#83984b", 1.0)),
}
ADVENTURER_LOOKS = {
    "party_taya": (1, 3, 5, (0, 1), (2, 3)),
    "party_klim": (0, 8, 7, (2, 3), (0, 1)),
    "party_vara": (2, 9, 6, (1, 3), (0, 2)),
    "party_miron": (2, 3, 1, (0, 2), (1, 3)),
    "party_lada": (1, 0, 8, (0, 2), (1, 2)),
    "party_neveya": (0, 7, 2, (1, 1), (2, 2)),
    "party_velmir": (1, 4, 7, (2, 2), (3, 3)),
    "party_zlata": (2, 8, 1, (0, 0), (1, 1)),
}


def _appearance(build, face, hair, skin, hair_color, rng):
    return {"model": "catalog", "torso": build, "arms": build, "legs": build,
            "head": 0, "face": face, "hair": hair,
            "skin": rng.choice(skin), "hair_color": rng.choice(hair_color)}


def hero_look(seed):
    rng = Random(f"hero-appearance:{seed}")
    return _appearance(rng.randrange(3), rng.randrange(10), rng.randrange(10),
                       range(4), range(4), rng)


def _civilian(look, seed, actor):
    rng = Random(f"civilian-look-v1:{seed}:{actor}")
    appearance = _appearance(look.build, look.face, look.hair, look.skin, look.hair_color, rng)
    equipment = {"outfit": "starter_outfit", "main_hand": None, "off_hand": None}
    details = {"outfit": {"visual": {"color": look.color, "accent": look.accent, "style": look.outfit}}}
    if look.hand:
        slot, shape, color, accent, scale = look.hand
        equipment[slot] = f"npc_{shape}"
        details[slot] = {"visual": {"shape": shape, "color": color, "accent": accent, "level": 1, "scale": scale}}
    return {"gender": look.gender, "appearance": appearance, "equipment": equipment, "equipment_details": details}


def npc_look(seed, actor):
    look = TOWN_LOOKS.get(actor)
    return _civilian(look, seed, actor) if look else None


def street_looks(seed):
    rng = Random(f"street-look-v1:{seed}")
    return {actor: dict(_civilian(replace(look, face=rng.randrange(10), hair=rng.randrange(10)), seed, actor),
                        activity="errand")
            for actor, look in STREET_LOOKS.items()}


def adventurer_look(seed, actor):
    return _appearance(*ADVENTURER_LOOKS[actor], Random(f"adventurer-look-v1:{seed}:{actor}"))
