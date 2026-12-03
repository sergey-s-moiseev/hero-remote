class_name AnimationSet
extends RefCounted

const BASE_STANCE := &"idle"
const WALK_RATE_RANGE := Vector2(0.7, 1.6)
const LIMP_HEALTH_FRACTION := 0.5
const VARIATION_INTERVAL := Vector2(8.0, 18.0)
const NIGHT_YAWN_WEIGHT := 2.0
const GESTURE_INTERVAL := Vector2(6.0, 10.0)
const DRINK_PAUSE := Vector2(4.0, 7.0)
const SERVICE_STOP_SECONDS := 6.0
const BACKGROUND_ROUND_SECONDS := 1.5

# Descriptor keys name the mixer layer. Optional keys describe contextual choices.
const HERO := {
	"idle": {"variations": [&"look_around", &"search_pockets", &"stretch", &"yawn"]},
	"walk": {"gait": &"walk", "injured_gait": &"injured_walk"},
	"run": {"gait": &"run"},
	"combat": {"ranged_stance": &"aim"},
	"hunt": {"overlay": &"scan_horizon", "loop": true},
	"chest": {"return_gait": &"walk", "inspect_overlay": &"inspect"},
	"pray": {"stance": &"kneel_pray", "anchor": &"prayer"},
	"sleep": {"stance": &"sleep", "anchor": &"bed", "room": &"tavern_upper"},
	"recover": {"stance": &"lay", "fallback_stance": &"sit_idle", "anchor": &"bed", "room": &"hospital"},
	"drink": {"stance": &"sit_idle", "overlay": &"drink", "mask": &"upper",
		"pause": DRINK_PAUSE, "anchor": &"seat", "held": {"R": &"mug"}},
	"cards": {"stance": &"sit_idle", "overlay": &"cards", "mask": &"upper", "loop": true, "anchor": &"seat"},
	"talk": {"seated_stance": &"sit_idle", "overlay_choices": [&"talk_a", &"talk_b"], "loop": true,
		"gestures": [&"laugh", &"agree", &"no", &"shrug"], "seated_anchor": &"seat"},
	"listen": {"seated_stance": &"sit_idle", "gestures": [&"agree", &"no", &"shrug"], "seated_anchor": &"seat"},
}

# Independent adventurers and guests use HERO. Party members use these poses.
const PARTY := {
	"idle": HERO["idle"],
	"walk": {"gait": &"walk"},
	"combat": {},
	"sit": {"stance": &"sit_idle", "anchor": &"seat", "variations": [&"look_around", &"search_pockets"],
		"variation_masks": {&"look_around": &"upper"}},
}
const BACKGROUND_COMBAT := {
	"class_mage": &"cast",
	"class_healer": &"heal",
	"class_knight": &"slash",
	"class_hunter": &"shoot",
	"class_trickster": &"shoot",
}

const NPC := {
	"hammer": {"overlay": &"hammer", "loop": true, "interlude": &"inspect", "interlude_every": 4,
		"held": {"R": &"hammer"}},
	"chop": {"overlay": &"hammer", "loop": true, "speed": 0.7, "held": {"R": &"axe"}},
	"sweep": {"overlay": &"sweep", "loop": true, "held": {"R": &"broom"},
		"actor_props": {"innkeeper": {"R": &"cloth"}}},
	"tend_bar": {"overlay": &"bartend", "loop": true, "held": {"R": &"mug"}},
	"write": {"indoor_stance": &"write", "actor_stances": {"guild_ranker": &"type"},
		"outdoor_overlay": &"write", "mask": &"upper", "loop": true,
		"held": {"R": &"quill"}, "placed": &"ledger", "outdoor_station_prop": &"lectern"},
	"pull": {"overlay": &"pull", "loop": true, "linked": &"rope", "station_prop": &"mooring_pole"},
	"point": {"overlay": &"point", "repeat": 4.0},
	"scan": {"overlay": &"scan_horizon", "loop": true},
	"salute": {"overlay": &"salute", "repeat": 6.0},
	"wave": {"overlay": &"wave", "loop": true, "held": {"R": &"flag"}},
	"beckon": {"overlay": &"beckon", "repeat": 4.0},
	"dig": {"overlay": &"dig", "loop": true, "held": {"R": &"shovel"}},
	"harvest": {"overlay": &"harvest", "loop": true, "held": {"L": &"basket"}},
	"pet": {"overlay": &"pet", "loop": true},
	"inspect": {"overlay": &"inspect", "repeat": 4.0, "held": {"R": &"bandage"}},
	"drill": {"overlay": &"slash", "repeat": 1.5, "interlude": &"point",
		"held": {"R": &"training_weapon"}},
	"serve": {"stance": BASE_STANCE, "gait": &"carry_walk", "service_overlay": &"bartend",
		"service_stop": SERVICE_STOP_SECONDS, "carrying_pose": &"tray", "held": {"L": &"tray"}},
	"social": {"stance": BASE_STANCE, "seated_stance": &"sit_idle", "seated_anchor": &"seat",
		"phase_overlays": [&"drink", &"talk_a"], "held": {"R": &"mug"}},
	"cower": {"overlay": &"startle", "loop": true},
	"pray": HERO["pray"],
	"sleep": HERO["sleep"],
	"sit": {"seated_stance": &"sit_idle", "seated_anchor": &"seat"},
	"walk": HERO["walk"],
}

# Offsets are measured from the existing NPC placement. Yaws are in radians.
# The three rope offsets are starting positions to verify in the live scene.
const DEFAULT_STATION := {"offset": Vector3.ZERO, "yaw": -0.16, "rope_anchor": null}
const STATIONS := {
	"blacksmith": DEFAULT_STATION,
	"clerk": DEFAULT_STATION,
	"guild_registrar": DEFAULT_STATION,
	"guild_ranker": DEFAULT_STATION,
	"quarry_master": DEFAULT_STATION,
	"harbor_master": {"offset": Vector3.ZERO, "yaw": -0.16, "rope_anchor": Vector3(0.35, 0.6, 0.85)},
	"innkeeper": DEFAULT_STATION,
	"tavern_server": DEFAULT_STATION,
	"guild_server": DEFAULT_STATION,
	"ferryman": {"offset": Vector3.ZERO, "yaw": -0.16, "rope_anchor": Vector3(0.35, 0.6, 0.85)},
	"dockworker": {"offset": Vector3.ZERO, "yaw": -0.16, "rope_anchor": Vector3(0.35, 0.6, 0.85)},
	"guard": {"offset": Vector3.ZERO, "yaw": 0.36, "rope_anchor": null},
	"west_ranger": DEFAULT_STATION,
	"east_lookout": DEFAULT_STATION,
	"charcoal_burner": DEFAULT_STATION,
	"forest_keeper": DEFAULT_STATION,
	"caretaker": DEFAULT_STATION,
	"physician": DEFAULT_STATION,
	"guild_instructor": DEFAULT_STATION,
	"guild_pet_trainer": DEFAULT_STATION,
}

const ROUND_CLIPS := {
	"attack": &"slash",
	"assist_attack": &"slash",
	"strike": &"strike_down",
	"magic": &"cast",
	"assist_spell": &"cast",
	"spell_fire": &"cast",
	"spell_ice": &"punch",
	"spell_storm": &"strike_down",
	"spell_arcane": &"inspect",
	"spell_light": &"point",
	"spell_water": &"heal",
	"spell_nature": &"beckon",
	"spell_bless": &"salute",
	"spell_ward": &"guard",
	"shoot": &"shoot",
	"assist_shoot": &"shoot",
	"assist_hunt": &"shoot",
	"defend": &"guard",
	"assist_guard": &"guard",
	"potion": &"drink",
	"first_aid": &"heal",
	"assist_heal": &"heal",
	"distract": &"inspect",
	"flee": &"startle",
}
const ROUND_LENGTH_CLIP := &"guard"

# Vector2(in, out) in seconds. The mixer changes the layer weight linearly.
const TRANSITIONS := {
	"gait": Vector2(0.25, 0.25),
	"anchored_stance": Vector2(0.45, 0.35),
	"aim": Vector2(0.25, 0.25),
	"overlay_loop": Vector2(0.20, 0.30),
	"round": Vector2(0.06, 0.18),
	"variation": Vector2(0.40, 0.40),
}

# Arm replacements use the legacy armature-space Euler convention.
const ARM_POSES := {
	"shield_carry": {"upper_arm.L": Vector3(-0.08, 0.0, -0.29), "forearm.L": Vector3(-0.25, 0.0, 0.0)},
	"shield_guard": {"upper_arm.L": Vector3(-0.46, 0.0, -0.31), "forearm.L": Vector3(-0.48, 0.0, 0.0)},
	"bow": {"upper_arm.L": Vector3(-0.4248, 0.0, -0.23), "forearm.L": Vector3(-0.3029, 0.0, 0.0)},
	"tray": {"upper_arm.L": Vector3(-0.90, 0.0, -0.23), "forearm.L": Vector3(-0.5075, 0.0, 0.0)},
}
const HAND_ROLL := 1.10
const HAND_ROLL_SIGN := {"R": -1.0, "L": 1.0}
const TWO_HANDED_ROUND_WEIGHT := 0.6
const SEAT_HIPS_HEIGHT := 0.635
const SLEEP_YAW_OFFSET := 0.0


static func round_clip(action: String, armed: bool, ranged: bool, seed := 0) -> StringName:
	if action in ["attack", "assist_attack"]:
		if ranged:
			return &"shoot"
		if not armed:
			return &"punch"
		return &"slash" if posmod(seed, 2) == 0 else &"slash_alt"
	return ROUND_CLIPS.get(action, &"")


static func two_handed_pose(torso: int) -> Dictionary:
	var right := -0.97 if torso == 2 else -1.13
	var left := right - 0.13
	return {
		"upper_arm.R": Vector3(right * 0.72, 0.0, 0.66),
		"upper_arm.L": Vector3(left * 0.72, 0.0, -0.66),
		"forearm.R": Vector3(-0.12 - maxf(0.0, -right) * 0.31, 0.0, 0.0),
		"forearm.L": Vector3(-0.12 - maxf(0.0, -left) * 0.31, 0.0, 0.0),
	}
