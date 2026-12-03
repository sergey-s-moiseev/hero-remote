extends Node3D

signal impact
signal sound_cue(name: String)

const EncounterModel = preload("res://encounter_model.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")
const CombatFx = preload("res://combat_fx.gd")
const SpellVisuals = preload("res://spell_visuals.gd")

const ATTACKS := ["attack", "strike", "magic"]
const HERO_CONTACT := 0.24
const ENEMY_CONTACT := 0.62
const ROUND_TIME := 0.95

var round_age := ROUND_TIME
var round_end := ROUND_TIME
var hero_contact := HERO_CONTACT
var enemy_defeated := false
var hero_defeated := false
var opponent_exit := ""
var exit_copy: Node3D
var hero_action := "idle"
var enemy_action := "idle"
var opponent_id := ""
var opponent_slot: Variant
var damage := {}
var assistance := {}
var elite_skill := ""
var opponent: Node3D
var opponent_position := Vector3.ZERO
var opponent_arm: Node3D
var opponent_arm_base := 0.0
var opponent_lid: Node3D
var opponent_lid_base := 0.0
var talker: Node3D
var talk_arm: Node3D
var talk_arm_base := 0.0
var talk_age := 0.0
var speech: Sprite3D
var impact_overlays := Node3D.new()
var overlays_visible := true
var movesets := {}
var spells: Array = []
var book_styles := {}
var care := {}
var allies := {}
var blood := true
var less_motion := false
var fx := CombatFx.new()


func _ready() -> void:
	add_child(impact_overlays)
	add_child(fx)
	var cloud := SubViewport.new()
	cloud.size = Vector2i(96, 64)
	cloud.transparent_bg = true
	cloud.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(cloud)
	var paper := Color("#fff1cc")
	var outline := Color("#69452f")
	var tail := Polygon2D.new()
	tail.color = outline
	tail.polygon = PackedVector2Array([Vector2(36, 42), Vector2(61, 42), Vector2(47, 62)])
	cloud.add_child(tail)
	var fill := Polygon2D.new()
	fill.color = paper
	fill.polygon = PackedVector2Array([Vector2(40, 42), Vector2(57, 42), Vector2(47, 57)])
	cloud.add_child(fill)
	var body := Panel.new()
	body.position = Vector2(2, 2)
	body.size = Vector2(92, 45)
	var style := StyleBoxFlat.new()
	style.bg_color = paper
	style.border_color = outline
	style.set_border_width_all(3)
	style.set_corner_radius_all(20)
	body.add_theme_stylebox_override("panel", style)
	cloud.add_child(body)
	var dots := Label.new()
	dots.text = "•••"
	dots.size = body.size
	dots.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	dots.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	dots.add_theme_color_override("font_color", outline)
	dots.add_theme_font_size_override("font_size", 26)
	body.add_child(dots)
	speech = Sprite3D.new()
	speech.texture = cloud.get_texture()
	speech.pixel_size = 0.006
	speech.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(speech)
	speech.hide()


func set_overlays_visible(are_visible: bool) -> void:
	overlays_visible = are_visible
	impact_overlays.visible = are_visible
	speech.hide()


func round_active() -> bool:
	return round_age < round_end and is_instance_valid(opponent) and not opponent.is_queued_for_deletion()


func play_round(details: Dictionary, enemy: Node3D, enemy_id: String, ranged := false, actors: Dictionary = {}) -> void:
	_reset_opponent()
	stop_talk()
	round_age = 0.0
	round_end = ROUND_TIME
	opponent_id = enemy_id
	opponent_slot = details.get("room_slot")
	opponent = enemy
	opponent_position = enemy.position
	opponent_arm = enemy.find_child("ArmR", true, false) as Node3D
	if opponent_arm != null:
		opponent_arm_base = opponent_arm.rotation.x
	opponent_lid = enemy.find_child("Lid", true, false) as Node3D
	if opponent_lid != null:
		opponent_lid_base = opponent_lid.rotation.x
	hero_action = details.choices.get("hero", "idle")
	if ranged and hero_action == "attack":
		hero_action = "shoot"
	enemy_action = details.choices.get(enemy_id, "idle")
	damage = details.damage
	assistance = details.get("assistance", {})
	movesets = details.get("movesets", {})
	var spell: Variant = details.get("spell", [])
	spells = spell if spell is Array else []
	book_styles.clear()
	var casts: Dictionary = details.get("spellbook_casts", {})
	for actor in casts:
		var style := SpellVisuals.profile(str(casts[actor]))
		if not style.is_empty():
			book_styles[actor] = style
	care = details.get("care", {})
	allies = actors
	enemy_defeated = bool(details.get("enemy_defeated", false))
	hero_defeated = bool(details.get("hero_defeated", false))
	opponent_exit = "defeated" if enemy_defeated else "hero_fled" if "hero" in details.get("escaped", []) else ""
	var hero_spell: Array = book_styles.get("hero", [])
	if not hero_spell.is_empty() and hero_spell[1] == "projectile":
		hero_contact = SpellVisuals.contact_time(hero_spell[0])
	elif hero_action == "magic" or (not spells.is_empty() and not hero_action in ATTACKS):
		hero_contact = 0.44
	elif hero_action == "shoot":
		hero_contact = 0.18
	elif movesets.get("hero", "blunt") in ["two_handed", "polearm"]:
		hero_contact = 0.34
	else:
		hero_contact = HERO_CONTACT
	if enemy is EncounterModel and not opponent_exit.is_empty():
		var began := hero_contact if enemy_defeated else 0.0
		round_end = maxf(ROUND_TIME, began + enemy.exit_duration(opponent_exit))
	elif enemy_defeated:
		round_end = hero_contact + 0.90
	if hero_defeated:
		round_end = maxf(round_end, ENEMY_CONTACT + .90)
	elite_skill = str(details.get("elite_skill", "")) if details.get("elite_skill") != null else ""


func round_action(actor: String, fallback: String) -> String:
	var style: Array = book_styles.get(actor, [])
	return fallback if style.is_empty() else SpellVisuals.animation_action(style)


func play_talk(actor: Node3D) -> void:
	stop_talk()
	talker = actor
	talk_age = 0.0
	if actor is HeroAvatar:
		actor.speaking = true
	if not (actor is HeroAvatar and actor.uses_mixamo()):
		talk_arm = actor.find_child("ArmR", true, false) as Node3D
	if talk_arm != null:
		talk_arm_base = talk_arm.rotation.x


func stop_talk() -> void:
	if is_instance_valid(talker) and talker is HeroAvatar:
		talker.speaking = false
	if is_instance_valid(talk_arm):
		talk_arm.rotation.x = talk_arm_base
	talk_arm = null
	talker = null
	speech.hide()


func _reset_opponent() -> void:
	if is_instance_valid(exit_copy):
		exit_copy.queue_free()
	exit_copy = null
	if is_instance_valid(opponent):
		opponent.position = opponent_position
		opponent.rotation.x = 0.0
		if opponent is EncounterModel:
			opponent.reset_round()
	if is_instance_valid(opponent_arm):
		opponent_arm.rotation.x = opponent_arm_base
	if is_instance_valid(opponent_lid):
		opponent_lid.rotation.x = opponent_lid_base
	opponent = null
	opponent_arm = null
	opponent_lid = null


func interrupt_round() -> void:
	round_age = round_end
	_reset_opponent()


func animate_round(delta: float, hero: Node3D) -> void:
	if not round_active():
		return
	var previous := round_age
	round_age += delta
	var direction := hero.position.direction_to(opponent_position)
	if previous == 0.0:
		_present_round_start(hero)
	var hero_strike := _accent(round_age, hero_contact, 0.17, 0.22) if hero_action in ["attack", "strike"] else 0.0
	var enemy_strike := _accent(round_age, ENEMY_CONTACT, 0.18, 0.24) if enemy_action in ATTACKS else 0.0
	var hero_recoil := _accent(round_age, ENEMY_CONTACT + 0.043, 0.04, 0.19) if damage.has("hero") else 0.0
	var enemy_recoil := _accent(round_age, hero_contact + 0.045, 0.04, 0.23) if damage.has(opponent_id) else 0.0
	var hero_range := minf(hero.position.distance_to(opponent_position) * 0.32, 0.72)
	hero.present(direction * (hero_range * hero_strike - 0.19 * hero_recoil),
		0.26 * hero_strike - 0.34 * hero_recoil)
	var next_position := opponent_position - direction * (hero_range * enemy_strike - 0.31 * enemy_recoil)
	if opponent is EncounterModel:
		opponent.animate_round(delta, round_age, opponent.position.distance_to(next_position), enemy_strike)
	opponent.position = next_position
	opponent.rotation.x = 0.27 * enemy_strike - 0.31 * enemy_recoil
	if opponent_arm != null:
		var windup := _accent(round_age, ENEMY_CONTACT - 0.14, 0.10, 0.14) if enemy_action in ATTACKS else 0.0
		var guard := _accent(round_age, hero_contact, 0.17, 0.23) if enemy_action == "defend" else 0.0
		opponent_arm.rotation.x = opponent_arm_base + 0.68 * windup - 1.49 * enemy_strike - 0.62 * guard
	if opponent_lid != null:
		var windup := _accent(round_age, ENEMY_CONTACT - 0.15, 0.14, 0.14) if enemy_action in ATTACKS else 0.0
		opponent_lid.rotation.x = opponent_lid_base - 0.43 * windup + 0.78 * enemy_strike
	if opponent is EncounterModel:
		_present_opponent_motion(opponent, direction, enemy_strike, enemy_recoil)
	_present_spells(previous, hero)
	if previous < 0.50 and round_age >= 0.50 and _legacy_care():
		var tint := Color("#ffe993") if care.get("hero") == "knight_ward" else Color("#a8e5bd")
		fx.burst(hero.position + Vector3.UP * 1.05, 5, tint, .43, .54)
		sound_cue.emit("combat_heal")
	if previous < hero_contact and round_age >= hero_contact and damage.has(opponent_id):
		var color := Color("#b6f2f2") if hero_action == "magic" else Color("#ffd888")
		if book_styles.has("hero"):
			color = SpellVisuals.PALETTES[book_styles.hero[0]][1]
			sound_cue.emit("projectile_hit")
		else:
			_present_hit(opponent, direction, opponent_id.get_slice("-", 0), enemy_action == "defend")
		_impact(opponent.position + Vector3.UP * 1.1, int(damage[opponent_id]), color)
	if previous < ENEMY_CONTACT and round_age >= ENEMY_CONTACT:
		if not elite_skill.is_empty():
			_elite_pulse(opponent.position, elite_skill)
		if damage.has("hero"):
			_impact(hero.position + Vector3.UP * 1.23, int(damage.hero), Color("#ffc0a3"))
			if book_styles.has(opponent_id):
				sound_cue.emit("projectile_hit")
			else:
				_present_hit(hero, -direction, "hero", hero_action == "defend")
			if hero_defeated and hero is HeroAvatar:
				hero.play_presentation_clip(&"death_back")
	if not round_active():
		_reset_opponent()
		hero.present(Vector3.ZERO, 0.0)


func _present_opponent_motion(model: Node3D, direction: Vector3, strike: float, recoil: float) -> void:
	var windup := _accent(round_age, ENEMY_CONTACT - .16, .21, .15) if enemy_action in ATTACKS else 0.0
	var guard := _accent(round_age, hero_contact, .18, .26) if enemy_action == "defend" else 0.0
	var skid := _accent(round_age, ENEMY_CONTACT + .08, .06, .20) if not damage.has("hero") else 0.0
	model.present_combat_motion(windup, strike, guard, recoil, skid)
	var start := hero_contact if opponent_exit == "defeated" else 0.0
	if opponent_exit.is_empty() or round_age < start or model.exit_duration(opponent_exit) <= 0.0:
		return
	if not is_instance_valid(exit_copy):
		exit_copy = model.departure_copy()
		model.get_parent().add_child(exit_copy)
	model.hide()
	exit_copy.animate_exit(opponent_exit, round_age - start, direction)


func _present_spells(previous: float, hero: Node3D) -> void:
	for spell in spells:
		if book_styles.has(spell.actor):
			continue
		var actor: Node3D = hero if spell.actor == "hero" else opponent if spell.actor == opponent_id else allies.get(spell.actor)
		if not is_instance_valid(actor):
			continue
		var is_enemy := actor == opponent
		var release := 0.42 if is_enemy else 0.24
		var origin := actor.position + Vector3.UP * 1.10
		var target := (hero.position if is_enemy else opponent_position) + Vector3.UP * 0.85
		var tint := Color("#ffc46b") if spell.object == "knight_spark" else Color("#cfa0f2")
		if previous == 0.0:
			fx.burst(origin, 0, tint, release, .42)
			sound_cue.emit("cast_charge")
		if previous < release and round_age >= release:
			fx.throw_object(spell.object, origin, target, tint)
	for caster in book_styles:
		var actor: Node3D = hero if caster == "hero" else opponent if caster == opponent_id else allies.get(caster)
		if not is_instance_valid(actor):
			continue
		var style: Array = book_styles[caster]
		var release: float = SpellVisuals.RELEASE_SECONDS.get(style[0], .24)
		var target := to_global(opponent_position)
		var recipient := hero
		if actor == opponent:
			release = ENEMY_CONTACT - float(SpellVisuals.FLIGHT_SECONDS.get(style[0], .20))
			target = hero.global_position
			recipient = opponent
		present_book_cast(actor, recipient, target, style, previous, round_age, release)


func present_book_cast(actor: Node3D, recipient: Node3D, target: Vector3, style: Array,
		previous: float, age: float, release: float, audible := true) -> void:
	var origin: Vector3 = actor.spell_origin() if actor is HeroAvatar else actor.global_position + Vector3.UP * 1.08
	var element: String = style[0]
	var power: float = style[2]
	if previous == 0.0:
		fx.magic.pulse(origin, element, .82 * power, .32, false, .82)
		if audible:
			sound_cue.emit("cast_charge")
	match style[1]:
		"projectile":
			if previous < release and age >= release:
				fx.magic.book_projectile(origin, target + Vector3.UP * .85, element, power)
		"heal":
			if previous < .32 and age >= .32:
				fx.magic.heal(recipient.global_position, element, power, true)
				if audible:
					sound_cue.emit("combat_heal")
		"ward":
			if previous < .23 and age >= .23:
				fx.magic.ward(recipient.global_position, element, power, true)


func _legacy_care() -> bool:
	for actor in care:
		if not book_styles.has(actor):
			return true
	return false


func _present_round_start(hero: Node3D) -> void:
	if "bandage" in care.values() and _legacy_care():
		fx.bandage(hero.position + Vector3.UP * .74)
	if care.get("hero") == "knight_ward":
		fx.burst(hero.position + Vector3.UP * .84, 0, Color("#ffd875"), .48, .42)
	match hero_action:
		"attack", "strike":
			var heavy: bool = movesets.get("hero", "blunt") in ["blunt", "polearm", "two_handed"]
			sound_cue.emit("whoosh_heavy" if heavy else "whoosh_light")
		"potion":
			fx.burst(hero.position + Vector3.UP * 1.53, 3, Color("#b5f1da"), .60, .39)
		"flee":
			fx.burst(hero.position + Vector3.UP * .13, 2, Color("#d0b492"), .32, .56)
		"distract":
			fx.burst(hero.position + Vector3.UP * 1.88, 1, Color("#ffc075"), .38, .27)


func _present_hit(target: Node3D, direction: Vector3, kind: String, blocked: bool) -> void:
	var at := target.position + Vector3.UP * 0.88
	var moveset: String = movesets.get("hero" if target == opponent else opponent_id, "blunt")
	var magical := hero_action == "magic" if target == opponent else enemy_action == "magic"
	var heavy := moveset in ["blunt", "polearm", "two_handed"]
	var tint := Color("#cfa0f2") if magical else Color("#ffd993")
	fx.burst(at, 5 if blocked else 2 if magical or heavy else 4, tint, .30, .55)
	var flash := 0.25 if less_motion else 0.55
	fx.burst(at, 8, Color(Color("#fff8e9"), flash), .08, .31)
	fx.flash(at, flash)
	fx.splatter(at, direction, kind, blood, enemy_defeated and target == opponent)
	sound_cue.emit("shield_block" if blocked else "projectile_hit" if magical else "impact_wood" if heavy else "whoosh_light")


func camera_kick() -> float:
	if less_motion or HeroAvatar.ANIMATION == "legacy" or not round_active() or not damage.has("hero"):
		return 0.0
	var age := round_age - ENEMY_CONTACT
	return 0.06 * (1.0 - age / .12) if age >= 0.0 and age < .12 else 0.0


func _elite_pulse(at: Vector3, skill: String) -> void:
	var base := to_global(at) + Vector3.UP * .07
	match skill:
		"quake":
			fx.magic.pulse(base, "water", 5.4, .49, true, .69, Color("#e8a46b"))
			fx.magic.pulse(base, "dust", 4.6, .42, true, .32)
		"mend":
			fx.magic.heal(base, "nature", 1.24)
		"mend_interrupted":
			fx.magic.impact(base + Vector3.UP * .86, "arcane", .85)


func animate_talk(delta: float, hero: Node3D) -> void:
	if not is_instance_valid(talker):
		return
	talk_age += delta
	speech.visible = overlays_visible and talker.visible
	if not talker.visible:
		return
	var hero_seated: bool = hero is HeroAvatar and hero.seated
	var talker_seated: bool = talker is HeroAvatar and talker.seated
	var speaker_position: Vector3 = talker.body.global_position if talker_seated else talker.global_position
	var listener_position: Vector3 = hero.body.global_position if hero_seated else hero.global_position
	var facing := speaker_position - listener_position
	if Vector2(facing.x, facing.z).length_squared() > 0.001:
		var yaw := atan2(facing.x, facing.z)
		var turn := 1.0 - exp(-delta * 10.0)
		if not hero_seated:
			hero.rotation.y = lerp_angle(hero.rotation.y, yaw, turn)
		if not talker_seated:
			talker.rotation.y = lerp_angle(talker.rotation.y, yaw + PI, turn)
	if talk_arm != null and not talker_seated:
		var accent := sin(talk_age * 8.0) * 0.12 - 0.20
		talk_arm.rotation.x = lerpf(talk_arm.rotation.x, talk_arm_base + accent, 1.0 - exp(-delta * 13.0))
	speech.global_position = speaker_position + Vector3.UP * (2.28 + 0.035 * sin(talk_age * 8.0))


func _accent(age: float, peak: float, rise: float, fall: float) -> float:
	return smoothstep(peak - rise, peak, age) * (1.0 - smoothstep(peak, peak + fall, age))


func _label(text: String, color: Color, font_size: int, pixel_size: float) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.modulate = color
	label.outline_modulate = Color("#483125")
	label.font_size = font_size
	label.pixel_size = pixel_size
	label.outline_size = 8
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	return label


func _impact(at: Vector3, amount: int, color: Color) -> void:
	impact.emit()
	if not overlays_visible:
		return
	var effect := Node3D.new()
	impact_overlays.add_child(effect)
	effect.position = at
	var damage_label := _label("−%d" % amount, color, 76, 0.0063)
	effect.add_child(damage_label)
	damage_label.position = Vector3.UP * 0.38
	var tween := create_tween().set_parallel(true)
	tween.tween_property(damage_label, "position:y", 1.30, 0.68).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(damage_label, "modulate:a", 0.0, 0.27).set_delay(0.39)
	tween.tween_property(damage_label, "outline_modulate:a", 0.0, 0.27).set_delay(0.39)
	for index in range(5):
		var angle := TAU * index / 5.0
		var star := _label("✦", color, 57, 0.0036)
		effect.add_child(star)
		var drift := Vector3(cos(angle) * 0.83, 0.23 + sin(angle) * 0.54, 0.08 * sin(angle))
		tween.tween_property(star, "position", drift, 0.28).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tween.tween_property(star, "modulate:a", 0.0, 0.20).set_delay(0.08)
		tween.tween_property(star, "outline_modulate:a", 0.0, 0.20).set_delay(0.08)
	tween.chain().tween_callback(effect.queue_free)
