extends Node3D

signal impact

const EncounterModel = preload("res://encounter_model.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")

const ATTACKS := ["attack", "strike", "magic"]
const HERO_CONTACT := 0.28
const ENEMY_CONTACT := 0.62
const ROUND_TIME := 0.95

var round_age := ROUND_TIME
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


func _ready() -> void:
	add_child(impact_overlays)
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
	return round_age < ROUND_TIME


func play_round(details: Dictionary, enemy: Node3D, enemy_id: String, ranged := false) -> void:
	_reset_opponent()
	stop_talk()
	round_age = 0.0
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
	elite_skill = str(details.get("elite_skill", "")) if details.get("elite_skill") != null else ""


func play_talk(actor: Node3D) -> void:
	stop_talk()
	talker = actor
	talk_age = 0.0
	talk_arm = actor.find_child("ArmR", true, false) as Node3D
	if talk_arm != null:
		talk_arm_base = talk_arm.rotation.x


func stop_talk() -> void:
	if talk_arm != null:
		talk_arm.rotation.x = talk_arm_base
	talk_arm = null
	talker = null
	speech.hide()


func _reset_opponent() -> void:
	if opponent != null:
		opponent.position = opponent_position
		opponent.rotation.x = 0.0
		if opponent is EncounterModel:
			opponent.reset_round()
	if opponent_arm != null:
		opponent_arm.rotation.x = opponent_arm_base
	if opponent_lid != null:
		opponent_lid.rotation.x = opponent_lid_base
	opponent = null
	opponent_arm = null
	opponent_lid = null


func animate_round(delta: float, hero: Node3D) -> void:
	if not round_active() or opponent == null:
		return
	var previous := round_age
	round_age += delta
	var direction := hero.position.direction_to(opponent_position)
	var hero_strike := _accent(round_age, HERO_CONTACT, 0.17, 0.22) if hero_action in ATTACKS else 0.0
	var enemy_strike := _accent(round_age, ENEMY_CONTACT, 0.18, 0.24) if enemy_action in ATTACKS else 0.0
	var hero_recoil := _accent(round_age, ENEMY_CONTACT + 0.043, 0.04, 0.19) if damage.has("hero") else 0.0
	var enemy_recoil := _accent(round_age, HERO_CONTACT + 0.045, 0.04, 0.23) if damage.has(opponent_id) else 0.0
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
		var guard := _accent(round_age, HERO_CONTACT, 0.17, 0.23) if enemy_action == "defend" else 0.0
		opponent_arm.rotation.x = opponent_arm_base + 0.68 * windup - 1.49 * enemy_strike - 0.62 * guard
	if opponent_lid != null:
		var windup := _accent(round_age, ENEMY_CONTACT - 0.15, 0.14, 0.14) if enemy_action in ATTACKS else 0.0
		opponent_lid.rotation.x = opponent_lid_base - 0.43 * windup + 0.78 * enemy_strike
	if previous < HERO_CONTACT and round_age >= HERO_CONTACT and damage.has(opponent_id):
		var color := Color("#b6f2f2") if hero_action == "magic" else Color("#ffd888")
		_impact(opponent.position + Vector3.UP * 1.1, int(damage[opponent_id]), color)
	if previous < ENEMY_CONTACT and round_age >= ENEMY_CONTACT:
		if not elite_skill.is_empty():
			_elite_pulse(opponent.position, elite_skill)
		if damage.has("hero"):
			_impact(hero.position + Vector3.UP * 1.23, int(damage.hero), Color("#ffc0a3"))
	if not round_active():
		_reset_opponent()
		hero.present(Vector3.ZERO, 0.0)


func _elite_pulse(at: Vector3, skill: String) -> void:
	var ring := MeshInstance3D.new()
	var shape := TorusMesh.new()
	shape.inner_radius = 0.42
	shape.outer_radius = 0.50
	shape.rings = 28
	shape.ring_segments = 6
	ring.mesh = shape
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var tint := Color("#fdb35d") if skill == "quake" else Color("#7ae0b3")
	if skill == "mend_interrupted":
		tint = Color("#a8a6b4")
	material.albedo_color = tint
	ring.material_override = material
	add_child(ring)
	ring.position = at + Vector3.UP * (0.09 if skill == "quake" else 0.48)
	var pulse := ring.create_tween().set_parallel()
	pulse.tween_property(ring, "scale", Vector3(6, 0.4, 6) if skill == "quake" else Vector3(2, 1, 2), 0.32)
	pulse.tween_property(material, "albedo_color:a", 0.0, 0.32)
	pulse.chain().tween_callback(ring.queue_free)


func animate_talk(delta: float, hero: Node3D) -> void:
	if talker == null:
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
