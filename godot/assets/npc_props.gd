class_name NpcProps
extends RefCounted

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const EquipmentVisual = preload("res://equipment_visuals.gd")
const ClothWind := preload("res://cloth_wind.gd")
const IDS := [&"hammer", &"axe", &"shovel", &"chisel", &"flag", &"rope", &"mooring_pole",
	&"ledger", &"quill", &"lectern", &"mug", &"cloth", &"broom", &"bandage", &"training_weapon", &"tray", &"basket"]

const WOOD := Color("#715032")
const WOOD_EDGE := Color("#a57647")
const STEEL := Color("#798588")
const PAPER := Color("#e6d6ac")
const CLOTH := Color("#83a99d")
const ROPE := Color("#b99a62")
static var _materials: Dictionary = {}


class GripSpan:
	extends Node3D

	var left: Node3D
	var right: Node3D

	func _process(_delta: float) -> void:
		if not is_instance_valid(left) or not is_instance_valid(right):
			hide()
			return
		var span := right.global_position - left.global_position
		visible = span.length_squared() > 0.00001
		if not visible:
			return
		var axis := span.normalized()
		var across := Vector3.FORWARD if absf(axis.dot(Vector3.RIGHT)) > 0.9 else Vector3.RIGHT
		var normal := across.cross(axis).normalized()
		global_basis = Basis(axis.cross(normal), span, normal)
		global_position = (left.global_position + right.global_position) * 0.5


static func hold(avatar: HeroAvatar, id: StringName, side := "R") -> Node3D:
	if side not in ["R", "L"] or not avatar.uses_mixamo():
		return null
	var prop := build(id)
	if prop:
		avatar.hold_prop(prop, side)
	return prop


static func place(avatar: HeroAvatar, id: StringName, anchor: Vector3, yaw := 0.0) -> Node3D:
	if not avatar.uses_mixamo():
		return null
	var prop := build(id)
	if prop:
		prop.top_level = true
		avatar.place_prop(prop, anchor, yaw)
	return prop


static func link(avatar: HeroAvatar, id: StringName, anchor: Vector3) -> Node3D:
	if id != &"rope" or not avatar.uses_mixamo():
		return null
	var rope := build(id)
	avatar.link_prop(rope, anchor)
	var span := GripSpan.new()
	span.left = avatar.meshy.hand_sockets["L"]
	span.right = avatar.meshy.hand_sockets["R"]
	span.top_level = true
	_cylinder(span, Vector3.ZERO, 0.016, 1.0, ROPE)
	rope.add_child(span)
	return rope


# Held props use the origin as the grip. Placed props rest at Y = 0.
static func build(id: StringName) -> Node3D:
	if id not in IDS:
		return null
	var prop := Node3D.new()
	prop.name = id
	match id:
		&"hammer":
			_gear(prop, "main_hand", "hammer", 0.65)
		&"axe":
			_gear(prop, "main_hand", "axe", 0.68)
		&"basket":
			_gear(prop, "off_hand", "basket", 0.78)
		&"shovel":
			_cylinder(prop, Vector3(0, 0.27, 0), 0.027, 0.85, WOOD)
			_box(prop, Vector3(0, 0.75, 0), Vector3(0.22, 0.21, 0.045), STEEL)
			_box(prop, Vector3(0, 0.85, 0), Vector3(0.15, 0.07, 0.035), STEEL)
		&"chisel":
			_cylinder(prop, Vector3.ZERO, 0.032, 0.16, WOOD)
			_box(prop, Vector3(0, 0.145, 0), Vector3(0.034, 0.19, 0.025), STEEL)
		&"flag":
			_cylinder(prop, Vector3(0, 0.24, 0), 0.019, 0.73, WOOD)
			var flag := QuadMesh.new()
			flag.size = Vector2(.32, .22)
			flag.subdivide_width = 8
			flag.subdivide_depth = 5
			var panel := MeshInstance3D.new()
			panel.mesh = flag
			panel.position = Vector3(.16, .45, 0)
			var fabric := ClothWind.painted(CLOTH, .085, ClothWind.Attachment.SIDE)
			fabric.set_shader_parameter("stripe", PAPER)
			panel.material_override = fabric
			panel.extra_cull_margin = .09
			prop.add_child(panel)
		&"rope":
			# HeroAvatar stretches this unit strand from the hands to the anchor.
			_cylinder(prop, Vector3.ZERO, 0.018, 1.0, ROPE)
		&"mooring_pole":
			_cylinder(prop, Vector3(0, 0.30, 0), 0.075, 0.60, WOOD)
			_cylinder(prop, Vector3(0, 0.55, 0), 0.086, 0.08, STEEL)
		&"ledger":
			_box(prop, Vector3(0, 0.026, 0), Vector3(0.30, 0.035, 0.20), PAPER)
			_box(prop, Vector3(0, 0.012, 0), Vector3(0.32, 0.022, 0.22), WOOD)
			_box(prop, Vector3(0, 0.045, 0), Vector3(0.015, 0.009, 0.19), WOOD_EDGE)
		&"quill":
			_cylinder(prop, Vector3(0, 0.019, 0), 0.008, 0.20, PAPER)
			var feather := _box(prop, Vector3(0.012, 0.108, 0), Vector3(0.041, 0.13, 0.009), PAPER)
			feather.rotation.z = -0.22
		&"lectern":
			_box(prop, Vector3(0, 0.035, 0), Vector3(0.41, 0.07, 0.34), WOOD)
			_box(prop, Vector3(0, 0.47, 0), Vector3(0.093, 0.92, 0.093), WOOD)
			_box(prop, Vector3(0, 0.94, 0), Vector3(0.49, 0.065, 0.34), WOOD_EDGE).rotation.x = -0.17
		&"mug":
			_cylinder(prop, Vector3(0.050, 0.051, 0), 0.058, 0.104, WOOD_EDGE)
			_cylinder(prop, Vector3(0.050, 0.095, 0), 0.061, 0.018, WOOD)
			_cylinder(prop, Vector3(0.050, 0.104, 0), 0.048, 0.010, PAPER)
			_box(prop, Vector3(-0.020, 0.046, 0), Vector3(0.029, 0.072, 0.028), WOOD)
		&"cloth":
			_box(prop, Vector3(0, 0, 0.023), Vector3(0.16, 0.105, 0.035), CLOTH)
			_box(prop, Vector3(0.062, -0.008, 0.040), Vector3(0.022, 0.087, 0.015), PAPER)
		&"broom":
			_cylinder(prop, Vector3(0, -0.15, 0), 0.020, 1.08, WOOD)
			_box(prop, Vector3(0, -0.74, 0), Vector3(0.22, 0.19, 0.086), ROPE)
			_box(prop, Vector3(0, -0.68, 0), Vector3(0.22, 0.042, 0.091), WOOD_EDGE)
		&"bandage":
			_cylinder(prop, Vector3.ZERO, 0.058, 0.091, PAPER).rotation.z = PI / 2.0
			_box(prop, Vector3(0, -0.077, 0.034), Vector3(0.083, 0.090, 0.014), PAPER)
		&"training_weapon":
			_box(prop, Vector3.ZERO, Vector3(0.052, 0.16, 0.052), WOOD)
			_box(prop, Vector3(0, 0.086, 0), Vector3(0.19, 0.039, 0.059), WOOD)
			_box(prop, Vector3(0, 0.32, 0), Vector3(0.071, 0.44, 0.042), WOOD_EDGE)
		&"tray":
			_cylinder(prop, Vector3(0, 0.043, 0), 0.215, 0.036, WOOD)
			_cylinder(prop, Vector3(0, 0.062, 0), 0.200, 0.015, WOOD_EDGE)
	return prop


static func _gear(parent: Node3D, slot: String, shape: String, size: float) -> void:
	EquipmentVisual.build(parent, slot, {"shape": shape, "color": STEEL,
		"accent": WOOD_EDGE, "scale": size, "level": 1}, false)


static func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _part(parent, mesh, at, color)


static func _cylinder(parent: Node3D, at: Vector3, radius: float, height: float, color: Color) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 8
	mesh.rings = 0
	return _part(parent, mesh, at, color)


static func _part(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	if not _materials.has(color):
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.roughness = 0.84
		_materials[color] = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = _materials[color]
	instance.position = at
	parent.add_child(instance)
	return instance
