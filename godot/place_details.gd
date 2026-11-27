extends Node3D

const WOOD := Color("#674431")
const TIMBER := Color("#93684c")
const INK := Color("#443128")
const PAPER := Color("#f5d69c")
const ROOM_COLORS := {
	"archive": Color("#50636a"), "antechamber": Color("#76544b"), "boss_room": Color("#794f59"),
	"pantry": Color("#736052"), "records_vault": Color("#595b7d"), "cistern": Color("#365b65"),
	"maintenance": Color("#656359"), "pump_room": Color("#747154"), "reliquary": Color("#754d55"),
}
const TABLES := [Vector3(58.65, 0, 19.03), Vector3(62.15, 0, 20.28)]

var quest_text: Label3D
var group_text: Label3D


func build_guild(parent: Node3D, board_position: Vector3) -> void:
	var board := Node3D.new()
	parent.add_child(board)
	board.position = board_position + Vector3(0, 0, -1.25)
	_box(board, Vector3(0, 1.48, 0), Vector3(3.12, 1.66, 0.22), WOOD)
	for side in [-1, 1]:
		_box(board, Vector3(side * 1.44, 1.02, 0), Vector3(0.19, 2.04, 0.32), WOOD)
		_box(board, Vector3(side * 0.74, 1.48, 0.129), Vector3(1.29, 1.41, 0.032), PAPER)
		_box(board, Vector3(side * 0.74, 1.55, 0.154), Vector3(1.13, 0.025, 0.018), TIMBER)
	_title(board, "Поручения", Vector3(-0.74, 1.91, 0.158), 0.0036)
	_title(board, "Поиск группы", Vector3(0.74, 1.91, 0.158), 0.0036)
	quest_text = _title(board, "", Vector3(-0.74, 1.37, 0.158), 0.0028)
	group_text = _title(board, "", Vector3(0.74, 1.37, 0.158), 0.0028)
	for center in TABLES:
		_box(parent, center + Vector3(0, 0.80, 0), Vector3(2.33, 0.14, 1.02), TIMBER)
		_box(parent, center + Vector3(0, 0.65, 0), Vector3(2.20, 0.19, 0.89), WOOD)
		_box(parent, center + Vector3(0, 0.30, 0.86), Vector3(2.02, 0.12, 0.34), TIMBER)
		for x in [-0.96, 0.96]:
			_box(parent, center + Vector3(x, 0.36, 0), Vector3(0.19, 0.72, 0.65), WOOD)
			_box(parent, center + Vector3(x * 0.84, 0.15, 0.86), Vector3(0.18, 0.30, 0.29), WOOD)
		_box(parent, center + Vector3(-0.49, 0.879, 0.12), Vector3(0.36, 0.021, 0.29), PAPER).rotation.y = -0.37
		_box(parent, center + Vector3(0.65, 0.901, -0.12), Vector3(0.39, 0.064, 0.27), Color("#496763"))


func update_board(quest: Variant, adventurers: Array) -> void:
	if not is_instance_valid(quest_text):
		return
	quest_text.text = "У распорядителя" if quest == null else "[%s] %s" % [quest.get("level", "·"), quest.title]
	var offers := PackedStringArray()
	for member in adventurers:
		if member.looking_for_group:
			offers.append(member.name + " · " + member.role)
	group_text.text = "Нет объявлений" if offers.is_empty() else "\n".join(offers)


func build_dungeon_room(parent: Node3D, room: String, center: Vector3) -> void:
	var shade: Color = ROOM_COLORS.get(room, Color("#5e595c"))
	var paving := CylinderMesh.new()
	paving.top_radius = 1.22
	paving.bottom_radius = 1.22
	paving.height = 0.027
	paving.radial_segments = 8
	_mesh(parent, paving, center + Vector3.DOWN * 0.002, shade)
	var torch := center + Vector3(-1.10, 0, -0.84)
	_box(parent, torch + Vector3.UP * 0.30, Vector3(0.29, 0.60, 0.29), shade.darkened(0.30))
	_box(parent, torch + Vector3.UP * 0.61, Vector3(0.38, 0.12, 0.38), Color("#423d4a"))
	var flame := SphereMesh.new()
	flame.radius = 0.12
	flame.height = 0.32
	flame.radial_segments = 8
	flame.rings = 5
	var light_color := Color("#78c9d9") if room in ["cistern", "pump_room"] else Color("#f4a75f")
	var glow := _mesh(parent, flame, torch + Vector3.UP * 0.79, light_color)
	glow.material_override.emission_enabled = true
	glow.material_override.emission = light_color
	var light := OmniLight3D.new()
	light.light_color = light_color
	light.light_energy = 0.64
	light.omni_range = 3.4
	parent.add_child(light)
	light.position = torch + Vector3.UP * 1.11
	if room == "cistern":
		_box(parent, center + Vector3(0, 0.015, -1.40), Vector3(2.23, 0.047, 1.22), Color("#467c85"))
		for z in [-2.02, -0.79]:
			_box(parent, center + Vector3(0, 0.06, z), Vector3(2.39, 0.13, 0.16), shade)
	elif room == "pump_room":
		_box(parent, center + Vector3(1.05, 0.51, -0.92), Vector3(0.68, 1.02, 0.63), Color("#5f634b"))
		_box(parent, center + Vector3(0.30, 0.88, -0.95), Vector3(1.44, 0.19, 0.22), Color("#81835d"))
	elif room == "reliquary":
		_box(parent, center + Vector3(1.10, 0.41, -0.92), Vector3(0.70, 0.82, 0.64), shade)
		_box(parent, center + Vector3(1.10, 0.86, -0.92), Vector3(0.87, 0.12, 0.77), Color("#9f765e"))
		_box(parent, center + Vector3(1.10, 0.95, -0.92), Vector3(0.34, 0.10, 0.34), Color("#ae5242"))


func build_dungeon_paths(parent: Node3D, paths: Array) -> void:
	for path in paths:
		for index in range(1, path.size()):
			var a := Vector3(path[index - 1][0], 0.007, path[index - 1][1])
			var b := Vector3(path[index][0], 0.007, path[index][1])
			var span := a.distance_to(b)
			if span < 0.12:
				continue
			var slab := _box(parent, (a + b) * 0.5, Vector3(0.67, 0.012, span), Color("#807778"))
			slab.rotation.y = atan2(b.x - a.x, b.z - a.z)


func _title(parent: Node3D, title: String, at: Vector3, pixel_size: float) -> Label3D:
	var label := Label3D.new()
	label.text = title
	label.pixel_size = pixel_size
	label.font_size = 31
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.width = 390
	label.modulate = INK
	label.outline_size = 0
	parent.add_child(label)
	label.position = at
	return label


func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	return _mesh(parent, box, at, color)


func _mesh(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	part.mesh = mesh
	part.material_override = material
	parent.add_child(part)
	part.position = at
	return part
