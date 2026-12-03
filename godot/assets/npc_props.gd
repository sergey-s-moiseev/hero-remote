class_name NpcProps
extends RefCounted

const EquipmentVisual = preload("res://equipment_visuals.gd")
const ClothWind := preload("res://cloth_wind.gd")
const MODELS := {
	&"shovel": preload("res://assets/work/shovel.glb"),
	&"chisel": preload("res://assets/work/chisel.glb"),
	&"flag-pole": preload("res://assets/work/flag-pole.glb"),
	&"flag-cloth": preload("res://assets/work/flag-cloth.glb"),
	&"rope": preload("res://assets/work/rope.glb"),
	&"mooring_pole": preload("res://assets/work/mooring-pole.glb"),
	&"ledger": preload("res://assets/work/ledger.glb"),
	&"quill": preload("res://assets/work/quill.glb"),
	&"lectern": preload("res://assets/work/lectern.glb"),
	&"mug": preload("res://assets/work/mug.glb"),
	&"cloth": preload("res://assets/work/cloth.glb"),
	&"broom": preload("res://assets/work/broom.glb"),
	&"bandage": preload("res://assets/work/bandage.glb"),
	&"training_weapon": preload("res://assets/work/training-weapon.glb"),
	&"tray": preload("res://assets/work/tray.glb"),
	&"apron": preload("res://assets/work/apron.glb"),
	&"fallback-breastplate": preload("res://assets/work/fallback-breastplate.glb"),
	&"fallback-robe-panel": preload("res://assets/work/fallback-robe-panel.glb"),
}
const HELD_GEAR := {&"hammer": ["main_hand", .65], &"axe": ["main_hand", .68], &"basket": ["off_hand", .78]}
const IDS := [&"hammer", &"axe", &"shovel", &"chisel", &"flag", &"rope", &"mooring_pole",
	&"ledger", &"quill", &"lectern", &"mug", &"cloth", &"broom", &"bandage", &"training_weapon", &"tray", &"basket"]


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


static func hold(avatar: Node3D, id: StringName, side := "R") -> Node3D:
	if side not in ["R", "L"] or not avatar.uses_mixamo():
		return null
	var prop := build(id)
	if prop:
		avatar.hold_prop(prop, side)
	return prop


static func place(avatar: Node3D, id: StringName, anchor: Vector3, yaw := 0.0) -> Node3D:
	if not avatar.uses_mixamo():
		return null
	var prop := build(id)
	if prop:
		prop.top_level = true
		avatar.place_prop(prop, anchor, yaw)
	return prop


static func link(avatar: Node3D, id: StringName, anchor: Vector3) -> Node3D:
	if id != &"rope" or not avatar.uses_mixamo():
		return null
	var rope := build(id)
	avatar.link_prop(rope, anchor)
	var span := GripSpan.new()
	span.left = avatar.meshy.hand_sockets["L"]
	span.right = avatar.meshy.hand_sockets["R"]
	span.top_level = true
	asset(span, &"rope")
	rope.add_child(span)
	return rope


# Held props use the origin as the grip. Placed props rest at Y = 0.
static func build(id: StringName) -> Node3D:
	if id not in IDS:
		return null
	var prop := Node3D.new()
	prop.name = id
	if HELD_GEAR.has(id):
		var fit: Array = HELD_GEAR[id]
		EquipmentVisual.build(prop, fit[0], {"shape": String(id), "color": Color("#798588"),
			"accent": Color("#a57647"), "scale": fit[1], "level": 1}, false)
	elif id == &"flag":
		asset(prop, &"flag-pole")
		var flag := asset(prop, &"flag-cloth")
		for panel: MeshInstance3D in flag.find_children("*", "MeshInstance3D", true, false):
			for index in panel.mesh.get_surface_count():
				var material := panel.get_active_material(index) as StandardMaterial3D
				if material:
					var fabric := ClothWind.painted(material.albedo_color, .085, ClothWind.Attachment.SIDE, material)
					panel.set_surface_override_material(index, fabric)
			panel.extra_cull_margin = .09
	else:
		var model := asset(prop, id)
		if id == &"mug":
			model.position.x = .05
			model.scale *= .82
	return prop


static func asset(parent: Node3D, id: StringName, at := Vector3.ZERO) -> Node3D:
	var scene: PackedScene = MODELS[id]
	var model := scene.instantiate() as Node3D
	parent.add_child(model)
	model.position += at
	return model
