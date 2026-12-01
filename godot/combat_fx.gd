extends Node3D

const EquipmentVisual = preload("res://equipment_visuals.gd")
const ATLAS_PATH := "res://assets/fx/atlas.png"
const FRAME := Vector2(64, 56)
const MAX_SPRITES := 12
const STATUS_ORBIT_SECONDS := 12.0
const STATUS_MARKER := preload("res://assets/fx/status_marker.gdshader")
const IMPACT_FLARE := preload("res://assets/fx/impact_flare.gdshader")
const COLORS := {"rat": "#9c454b", "bat": "#9c454b", "boar": "#9c454b", "mimic": "#9c454b",
	"dungeon": "#9c454b", "warden": "#9c454b", "fungus": "#70734f", "sporeling": "#70734f",
	"forest": "#70734f", "crawler": "#b9aa6f", "training": "#d3bf76"}

var atlas: Texture2D
var sprites: Array[Sprite3D] = []
var status_icons: Array[MeshInstance3D] = []
var status_signature: Array = []
var status_angle := 0.0
var reduced := false


func burst(at: Vector3, band: int, tint: Color, lifetime: float, size: float) -> void:
	if not reduced and band in [0, 5, 8]:
		_flare(at, tint, size * (1.9 if band == 8 else 2.2), maxf(.22, lifetime), band == 5)
	var effect := _sprite(at, band, 0, tint, size)
	if effect == null:
		return
	var timeline := effect.create_tween().set_parallel()
	timeline.tween_method(_frame.bind(effect, band), 0.0, 7.99, lifetime)
	timeline.tween_property(effect, "modulate:a", 0.0, lifetime * .55).set_delay(lifetime * .45)
	timeline.chain().tween_callback(effect.queue_free)


func _flare(at: Vector3, tint: Color, size: float, lifetime: float, circular: bool) -> void:
	var paint := ShaderMaterial.new()
	paint.shader = IMPACT_FLARE
	paint.set_shader_parameter("tint", tint)
	paint.set_shader_parameter("circular", circular)
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * size
	var flare := MeshInstance3D.new()
	flare.mesh = quad
	flare.material_override = paint
	flare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(flare)
	flare.position = at
	var pulse := flare.create_tween()
	pulse.tween_method(func(age: float): paint.set_shader_parameter("age", age), 0.0, 1.0, lifetime)
	pulse.tween_callback(flare.queue_free)


func splatter(at: Vector3, direction: Vector3, enemy_kind: String, blood: bool, defeated: bool) -> void:
	var tint := Color(COLORS.get(enemy_kind, "#d7b285"))
	if reduced or not blood or not COLORS.has(enemy_kind) or enemy_kind == "training":
		burst(at, 2, tint, .35, .44)
		return
	var count := 9 if defeated else 6
	var floor_point := at - Vector3.UP * 0.845
	for index in range(count):
		var side := float(index) / float(count - 1) - 0.5
		var drop := _sprite(at, 7, index % 4, tint, .10)
		if drop == null:
			break
		var drift := direction * (0.15 + absf(side) * 0.7) + direction.cross(Vector3.UP) * side * 1.2
		var path := drop.create_tween()
		path.tween_property(drop, "position", at + drift + Vector3.UP * (0.11 - absf(side) * .12), .12)
		path.tween_property(drop, "position", floor_point + drift * 1.5, .28).set_ease(Tween.EASE_IN)
		path.tween_callback(drop.queue_free)
	var stain := _sprite(floor_point, 7, 7, tint.darkened(0.12), 0.32)
	if stain != null:
		stain.billboard = BaseMaterial3D.BILLBOARD_DISABLED
		stain.rotation.x = -PI / 2
		var fade := stain.create_tween()
		fade.tween_property(stain, "modulate:a", 0.0, 5.0).set_delay(10.0)
		fade.tween_callback(stain.queue_free)


func throw_object(shape: String, origin: Vector3, target: Vector3, color: Color) -> void:
	var projectile: Node3D
	if shape == "knight_spark":
		projectile = _sprite(origin, 0, 4, color, .22, false)
		if projectile == null:
			burst(target, 0, color, .24, .32)
			return
	else:
		projectile = EquipmentVisual.projectile(self, shape)
	projectile.position = origin
	var flight := projectile.create_tween()
	flight.tween_method(_flight.bind(projectile, origin, target, color), 0.0, 1.0, 0.20)
	flight.tween_callback(projectile.queue_free)


func flash(at: Vector3, strength: float) -> void:
	if reduced:
		return
	var light := OmniLight3D.new()
	light.omni_range = 2.4
	light.light_color = Color("#fff8ea")
	light.light_energy = strength * 1.45
	add_child(light)
	light.position = at
	var glow := light.create_tween()
	glow.tween_property(light, "light_energy", 0.0, .16)
	glow.tween_callback(light.queue_free)


func bandage(at: Vector3) -> void:
	var mesh := TorusMesh.new()
	mesh.inner_radius = 0.31
	mesh.outer_radius = 0.35
	mesh.rings = 18
	mesh.ring_segments = 5
	var tape := MeshInstance3D.new()
	tape.mesh = mesh
	tape.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var fabric := StandardMaterial3D.new()
	fabric.albedo_color = Color("#fbf0d8")
	fabric.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tape.material_override = fabric
	add_child(tape)
	tape.position = at
	tape.rotation.x = -0.28
	tape.scale = Vector3(1, 0.60, 0.67)
	var wrap := tape.create_tween().set_parallel()
	wrap.tween_property(tape, "position:y", at.y + 0.24, .60)
	wrap.tween_property(tape, "rotation:y", TAU, .60)
	wrap.tween_property(tape, "scale", Vector3(0.62, .14, .50), .60)
	wrap.chain().tween_callback(tape.queue_free)


func show_statuses(ring: Node3D, effects: Array) -> void:
	var kinds := {}
	for effect in effects:
		if effect.get("id", "") == "fortress_key":
			continue
		var family := String(effect.get("kind", ""))
		if effect.get("id") == "ember_mark":
			family = "burn"
		elif effect.get("id") == "renewal":
			family = "heal"
		kinds[family] = true
	var signature := kinds.keys()
	signature.sort()
	if signature == status_signature:
		return
	status_signature = signature
	for icon in status_icons:
		icon.queue_free()
	status_icons.clear()
	var icons := {"blessing": Color("#ffe497"), "heal": Color("#8cf4bf"),
		"curse": Color("#e2a8ff"), "burn": Color("#ffae70")}
	var quad := QuadMesh.new()
	quad.size = Vector2(0.41, 0.41)
	var families := icons.keys()
	for symbol in families.size():
		var family: String = families[symbol]
		if not kinds.has(family):
			continue
		var marker := MeshInstance3D.new()
		var material := ShaderMaterial.new()
		material.shader = STATUS_MARKER
		material.set_shader_parameter("symbol", symbol)
		material.set_shader_parameter("tint", icons[family])
		marker.mesh = quad
		marker.material_override = material
		marker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		marker.rotation.x = -PI / 2.0
		ring.add_child(marker)
		status_icons.append(marker)


func orbit_statuses(radius: float, delta: float, less_motion: bool) -> void:
	if status_icons.is_empty():
		return
	status_angle = 0.0 if less_motion else fposmod(status_angle + delta * TAU / STATUS_ORBIT_SECONDS, TAU)
	for index in status_icons.size():
		var angle := PI / 2.0 + status_angle + TAU * index / status_icons.size()
		status_icons[index].position = Vector3(cos(angle) * radius, 0.055, sin(angle) * radius)


func _flight(progress: float, projectile: Node3D, origin: Vector3, target: Vector3, tint: Color) -> void:
	var trail := mini(5, floori(float(projectile.get_meta("trail", 0))))
	if not reduced and floori(progress * 6.0) > trail:
		projectile.set_meta("trail", trail + 1)
		burst(projectile.position, 3, tint, .20, .13)
	projectile.position = origin.lerp(target, progress) + Vector3.UP * (0.19 * sin(progress * PI))
	projectile.rotation = Vector3(progress * 5.1, progress * 4.3, progress * 3.2)


func _sprite(at: Vector3, band: int, frame: int, tint: Color, size: float, managed := true) -> Sprite3D:
	if atlas == null:
		atlas = load(ATLAS_PATH) if ResourceLoader.exists(ATLAS_PATH) else null
	if atlas == null:
		return null
	sprites = sprites.filter(func(sprite): return is_instance_valid(sprite) and not sprite.is_queued_for_deletion())
	if managed and sprites.size() >= (5 if reduced else MAX_SPRITES):
		var oldest: Sprite3D = sprites.pop_front()
		oldest.queue_free()
	var effect := Sprite3D.new()
	effect.texture = atlas
	effect.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	effect.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	effect.region_enabled = true
	effect.pixel_size = size / FRAME.x
	effect.modulate = tint
	_frame(frame, effect, band)
	add_child(effect)
	effect.position = at
	if managed:
		sprites.append(effect)
	return effect


func _frame(frame: float, effect: Sprite3D, band: int) -> void:
	effect.region_rect = Rect2(Vector2(floorf(frame) * FRAME.x, band * FRAME.y), FRAME)
