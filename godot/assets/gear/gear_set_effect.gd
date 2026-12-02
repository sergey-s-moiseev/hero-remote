extends Node3D

const PAINT = preload("res://assets/gear/gear_set_effect.gdshader")
const EquipmentVisuals = preload("res://equipment_visuals.gd")

const PATTERNS := {"parade": 1, "laboratory": 2, "sanitary": 3, "unseen": 4, "field": 5}
const ASSEMBLY_SECONDS := 1.4

var _ring: MeshInstance3D
var _accent: MeshInstance3D
var _id := ""
var _count := 0
var _assembled := ""
var _assembly_time := 0.0


func sync(details: Dictionary) -> bool:
	var selected: Dictionary = {}
	for detail: Dictionary in details.values():
		var kit: Dictionary = detail.get("set", {})
		if int(kit.get("count", 0)) > int(selected.get("count", 0)):
			selected = kit
	var key := String(selected.get("id", ""))
	var count := int(selected.get("count", 0))
	if key == _id and count == _count:
		return false
	var completed := count == 6 and key == _id and _count > 0 and _assembled != key
	_id = key
	_count = count
	if count == 6:
		_assembled = key
	_assembly_time = ASSEMBLY_SECONDS if completed else 0.0
	if _count >= 4:
		_sync_meshes(Color(selected.get("color", "#ffd47d")), completed)
	animate(0.0, false)
	return completed


func animate(delta: float, walking: bool) -> void:
	if _ring == null:
		return
	_ring.visible = _count >= 4
	var reduced := EquipmentVisuals.less_motion_enabled()
	var flash := _assembly_time / ASSEMBLY_SECONDS
	_assembly_time = maxf(0.0, _assembly_time - delta)
	_accent.visible = _count >= 6 and not reduced and (flash > 0.0 or walking or _id not in ["unseen", "field"])
	if not _accent.visible:
		return
	var paint := _accent.material_override as ShaderMaterial
	var ground := flash <= 0.0 and _id == "field"
	_accent.rotation.x = -PI / 2 if ground else 0.0
	_accent.position = Vector3(0.0, 0.033 if ground else 1.54 if flash > 0.0 else 1.05, -1.08 if ground else -0.35)
	_accent.scale = Vector3(0.75, 1.25, 1.0) if ground else Vector3(1.0, 1.7 if flash > 0.0 else 1.0, 1.0)
	paint.set_shader_parameter("assembly", flash)


func _sync_meshes(tint: Color, completed: bool) -> void:
	if _ring == null:
		_ring = _effect("SetAura", Vector2(2.1, 2.1))
		_ring.rotation.x = -PI / 2
		_ring.position.y = 0.026
		_accent = _effect("SetSignature", Vector2(1.9, 2.42))
	(_ring.material_override as ShaderMaterial).set_shader_parameter("tint", tint)
	var paint := _accent.material_override as ShaderMaterial
	paint.set_shader_parameter("tint", tint)
	paint.set_shader_parameter("pattern", int(PATTERNS.get(_id, 1)))
	paint.set_shader_parameter("assembly", 1.0 if completed else 0.0)


func _effect(label: String, size: Vector2) -> MeshInstance3D:
	var quad := QuadMesh.new()
	quad.size = size
	var paint := ShaderMaterial.new()
	paint.shader = PAINT
	var effect := MeshInstance3D.new()
	effect.name = label
	effect.mesh = quad
	effect.material_override = paint
	effect.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(effect)
	return effect
