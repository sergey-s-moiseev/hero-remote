extends Node3D

const ENERGY := preload("res://assets/fx/spell_energy.gdshader")
const WARD := preload("res://assets/fx/spell_ward.gdshader")
const PALETTES := {
	"arcane": [0, Color("#ce97fb"), Color("#785abb")],
	"fire": [1, Color("#ffbf62"), Color("#ec623e")],
	"ice": [2, Color("#baf5fa"), Color("#6aa7e9")],
	"water": [3, Color("#89eff1"), Color("#448dcf")],
	"storm": [4, Color("#b6cfff"), Color("#6f88ff")],
	"light": [5, Color("#fff2a8"), Color("#efb94d")],
	"nature": [6, Color("#c1f2a7"), Color("#75c592")],
	"strike": [7, Color("#ffdeaa"), Color("#be8058")],
	"dust": [8, Color("#c5a887"), Color("#866c55")],
}
const BRANCHES := {
	"mage_damage": ["fire", "projectile"], "mage_pierce": ["ice", "projectile"],
	"mage_swift": ["storm", "projectile"], "mage_interrupt": ["arcane", "projectile"],
	"mage_ward": ["arcane", "ward"], "healer_heal": ["water", "heal"],
	"healer_ward": ["light", "ward"], "healer_renew": ["nature", "heal"],
	"healer_aegis": ["light", "ward"], "healer_radiance": ["light", "projectile"],
}
const ELEMENT_VARIANTS := {
	"mage_ward_1": "fire", "mage_ward_2": "dust", "mage_ward_4": "fire",
	"mage_ward_6": "fire", "mage_ward_7": "ice", "mage_ward_8": "ice", "mage_ward_9": "light",
	"mage_pierce_8": "arcane", "mage_interrupt_6": "storm", "mage_interrupt_8": "storm",
	"healer_heal_1": "light", "healer_heal_3": "nature", "healer_heal_4": "nature",
	"healer_heal_5": "light", "healer_heal_8": "light", "healer_heal_10": "light",
	"healer_renew_2": "light", "healer_renew_6": "light", "healer_renew_7": "light",
}
const MAX_EFFECTS := 34

var active: Array[MeshInstance3D] = []
var sphere := SphereMesh.new()
var reduced := false:
	set(value):
		reduced = value
		if reduced:
			for effect in active:
				if is_instance_valid(effect):
					effect.queue_free()
			active.clear()


static func profile(spell: String) -> Array:
	var separator := spell.rfind("_")
	if separator < 0:
		return []
	var branch: Array = BRANCHES.get(spell.left(separator), [])
	if branch.is_empty():
		return []
	var tier := clampi(int(spell.substr(separator + 1)), 1, 10)
	return [ELEMENT_VARIANTS.get(spell, branch[0]), branch[1], lerpf(.85, 1.28, float(tier - 1) / 9.0)]


func _ready() -> void:
	sphere.radial_segments = 24
	sphere.rings = 12


func _mesh(shape: Mesh, shader: Shader, at: Vector3, tint: Color, alpha: float) -> MeshInstance3D:
	active = active.filter(func(effect): return is_instance_valid(effect) and not effect.is_queued_for_deletion())
	if active.size() >= MAX_EFFECTS:
		active.pop_front().queue_free()
	var effect := MeshInstance3D.new()
	var paint := ShaderMaterial.new()
	paint.shader = shader
	paint.set_shader_parameter("tint", tint)
	paint.set_shader_parameter("intensity", alpha)
	effect.mesh = shape
	effect.material_override = paint
	effect.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(effect)
	effect.global_position = at
	active.append(effect)
	return effect


func _quad(at: Vector3, shape: int, tint: Color, size: float, flat: bool, alpha: float) -> MeshInstance3D:
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * size
	var effect := _mesh(mesh, ENERGY, at, tint, alpha)
	var paint := effect.material_override as ShaderMaterial
	paint.set_shader_parameter("shape", shape)
	paint.set_shader_parameter("billboard", not flat)
	if flat:
		effect.rotation.x = -PI / 2.0
	return effect


func _fade(effect: MeshInstance3D, seconds: float) -> void:
	var paint := effect.material_override as ShaderMaterial
	var pulse := effect.create_tween()
	pulse.tween_method(func(value: float): paint.set_shader_parameter("age", value), 0.0, 1.0, seconds)
	pulse.tween_callback(effect.queue_free)


func pulse(at: Vector3, element: String, size: float, lifetime: float, flat := false, alpha := .77,
		tint := Color.TRANSPARENT) -> void:
	if reduced:
		return
	var palette: Array = PALETTES[element]
	var effect := _quad(at, palette[0], tint if tint.a > 0.0 else palette[1], size, flat, alpha)
	_fade(effect, lifetime)


func projectile(origin: Vector3, target: Vector3, element: String, power: float) -> void:
	if reduced:
		return
	var palette: Array = PALETTES[element]
	var bolt := _quad(origin, palette[0], palette[1], .52 * power, false, .88)
	var flight := bolt.create_tween()
	flight.tween_method(_fly.bind(bolt, origin, target, element), 0.0, 1.0, .20)
	flight.tween_callback(impact.bind(target, element, power))
	flight.tween_callback(bolt.queue_free)


func _fly(progress: float, bolt: MeshInstance3D, origin: Vector3, target: Vector3, element: String) -> void:
	bolt.global_position = origin.lerp(target, progress) + Vector3.UP * (sin(progress * PI) * .15)
	var paint := bolt.material_override as ShaderMaterial
	paint.set_shader_parameter("age", .30 + progress * .20)
	var trail := floori(progress * 4.0)
	if not reduced and trail > int(bolt.get_meta("trail", 0)):
		bolt.set_meta("trail", trail)
		pulse(bolt.global_position, element, .32, .20, false, .35, PALETTES[element][2])


func impact(at: Vector3, element: String, power: float) -> void:
	pulse(at, element, 1.22 * power, .44)
	if not reduced:
		pulse(at - Vector3.UP * .16, element, .62 * power, .36, false, .39)


func ward(at: Vector3, element: String, power: float) -> void:
	if reduced:
		return
	var palette: Array = PALETTES[element]
	var shield := _mesh(sphere, WARD, at + Vector3.UP * .93, palette[1], .82)
	shield.scale = Vector3(1.18, 1.95, 1.18) * power
	_fade(shield, .72)
	pulse(at + Vector3.UP * .055, element, 1.75 * power, .62, true, .50)


func heal(at: Vector3, element: String, power: float) -> void:
	pulse(at + Vector3.UP * .055, element, 1.56 * power, .73, true, .65)
	if not reduced:
		pulse(at + Vector3.UP * 1.0, element, .92 * power, .54, false, .56)
