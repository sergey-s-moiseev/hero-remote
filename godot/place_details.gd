extends Node3D

const WOOD := Color("#674431")
const TIMBER := Color("#93684c")
const INK := Color("#443128")
const PAPER := Color("#f5d69c")
const BRASS := Color("#c49451")
const TROPHY_CLOTH := Color("#82524e")
const BOOK_COVERS := [Color("#496763"), Color("#71526e"), Color("#aa765a")]
const ROOM_COLORS := {
	"archive": Color("#50636a"), "antechamber": Color("#76544b"), "boss_room": Color("#794f59"),
	"pantry": Color("#736052"), "records_vault": Color("#595b7d"), "cistern": Color("#365b65"),
	"maintenance": Color("#656359"), "pump_room": Color("#747154"), "reliquary": Color("#754d55"),
	"warden_room": Color("#3f615a"), "overseer_room": Color("#555067"),
}
const BIOME_PALETTES := {
	"bastion": [Color("#5a5963"), Color("#716875"), Color("#7b5e62"), Color("#5e595b")],
	"foundry": [Color("#594347"), Color("#866155"), Color("#a56348"), Color("#645055")],
	"depths": [Color("#3d465e"), Color("#677c9e"), Color("#627b8a"), Color("#535273")],
}
const TABLES := [Vector3(58.65, 0, 19.03), Vector3(62.15, 0, 20.28)]

var quest_text: Label3D
var group_text: Label3D


func build_guild(parent: Node3D, board_position: Vector3, furnishings: Array) -> void:
	var board := Node3D.new()
	parent.add_child(board)
	board.position = board_position + Vector3(0, 0, -1.25)
	_box(board, Vector3(0, 1.48, 0), Vector3(3.12, 1.66, 0.22), WOOD)
	for side in [-1, 1]:
		_box(board, Vector3(side * 1.44, 1.02, 0), Vector3(0.19, 2.04, 0.32), WOOD)
		_box(board, Vector3(side * 0.74, 1.48, 0.129), Vector3(1.29, 1.41, 0.032), PAPER)
		_box(board, Vector3(side * 0.74, 1.55, 0.154), Vector3(1.13, 0.025, 0.018), TIMBER)
	_title(board, "Наряды на подвиг", Vector3(-0.74, 1.91, 0.158), 0.0036)
	_title(board, "Соучастники", Vector3(0.74, 1.91, 0.158), 0.0036)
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
		_cup(parent, center + Vector3(-0.94, 0.87, -0.22), TIMBER)
		_cup(parent, center + Vector3(0.97, 0.87, 0.23), TIMBER)
	for item in furnishings:
		_furnish_guild(parent, item)


func _furnish_guild(parent: Node3D, item: Array) -> void:
	var center := Vector3(item[1], 0, item[2])
	var size := Vector2(item[3], item[4]) * 2.0
	match item[0]:
		"table", "trophies":
			_box(parent, center + Vector3.UP * 0.82, Vector3(size.x, 0.13, size.y), TIMBER)
			for x in [-1.0, 1.0]:
				for z in [-1.0, 1.0]:
					var leg := Vector3(x * (size.x * 0.5 - 0.14), 0.38, z * (size.y * 0.5 - 0.12))
					_box(parent, center + leg, Vector3(0.15, 0.76, 0.15), WOOD)
			if item[0] == "trophies":
				_box(parent, center + Vector3.UP * 0.891, Vector3(size.x - 0.13, 0.013, size.y - 0.09), TROPHY_CLOTH)
				for offset in [-0.60, 0.0, 0.60]:
					var base := center + Vector3(offset, 0.907, 0.015)
					_box(parent, base + Vector3.UP * 0.041, Vector3(0.36, 0.082, 0.30), INK)
					_box(parent, base + Vector3(0, 0.051, 0.153), Vector3(0.19, 0.043, 0.016), BRASS)
					_trophy(parent, base + Vector3.UP * 0.083, int(round(offset * 5.0)) + 3)
			else:
				for offset in [-0.80, 0.0, 0.83]:
					_cup(parent, center + Vector3(offset, 0.89, -0.1), BRASS if offset == 0.0 else TIMBER)
				_box(parent, center + Vector3(-0.42, 0.899, 0.18), Vector3(0.30, 0.028, 0.24), PAPER)
		"bench":
			_box(parent, center + Vector3.UP * 0.40, Vector3(size.x, 0.12, size.y), TIMBER)
			for side in [-1.0, 1.0]:
				_box(parent, center + Vector3(side * (size.x * 0.5 - 0.17), 0.17, 0),
					Vector3(0.16, 0.34, size.y - 0.05), WOOD)
		"archives":
			for side in [-1.0, 1.0]:
				_box(parent, center + Vector3(side * 0.78, 0.96, 0), Vector3(0.12, 1.92, size.y), WOOD)
			for row in range(4):
				var base := center + Vector3.UP * (0.14 + row * 0.45)
				_box(parent, base, Vector3(size.x, 0.07, size.y), TIMBER)
				if row < 3:
					for book in range(7):
						_box(parent, base + Vector3(-0.63 + book * 0.19, 0.18, -0.03),
							Vector3(0.13, 0.29, 0.28), BOOK_COVERS[(row + book) % BOOK_COVERS.size()])
		"equipment":
			_box(parent, center + Vector3.UP * 0.55, Vector3(size.x, 1.10, size.y), WOOD)
			_box(parent, center + Vector3.UP * 1.12, Vector3(size.x, 0.10, size.y), TIMBER)
			_trophy(parent, center + Vector3.UP * 1.18, 2)
		"banner":
			_box(parent, center + Vector3.UP * 0.08, Vector3(size.x, 0.16, size.y), WOOD)
			_box(parent, center + Vector3.UP * 1.20, Vector3(0.08, 2.40, 0.08), TIMBER)
			_box(parent, center + Vector3(0, 1.85, 0.07), Vector3(0.67, 0.97, 0.04), TROPHY_CLOTH)
			_box(parent, center + Vector3(0, 1.85, 0.10), Vector3(0.25, 0.25, 0.02), BRASS).rotation.z = PI / 4.0


func _cup(parent: Node3D, base: Vector3, color: Color) -> void:
	var cup := CylinderMesh.new()
	cup.radial_segments = 8
	cup.top_radius = 0.080
	cup.bottom_radius = 0.064
	cup.height = 0.13
	_mesh(parent, cup, base + Vector3.UP * 0.065, color)


func _trophy(parent: Node3D, base: Vector3, variant: int) -> void:
	if variant == 3:
		var bowl := CylinderMesh.new()
		bowl.radial_segments = 10
		bowl.top_radius = 0.134
		bowl.bottom_radius = 0.071
		bowl.height = 0.18
		_box(parent, base + Vector3.UP * 0.085, Vector3(0.057, 0.17, 0.057), BRASS)
		_mesh(parent, bowl, base + Vector3.UP * 0.24, BRASS)
	else:
		var shield := CylinderMesh.new()
		shield.radial_segments = 8
		shield.top_radius = 0.19
		shield.bottom_radius = 0.19
		shield.height = 0.062
		var disk := _mesh(parent, shield, base + Vector3.UP * 0.215, BRASS if variant == 2 else TROPHY_CLOTH)
		disk.rotation.x = PI * 0.44
		_box(parent, base + Vector3(0, 0.216, 0.047), Vector3(0.12, 0.12, 0.04), BRASS).rotation.z = PI / 4.0


func build_kennel(parent: Node3D, center: Vector3) -> void:
	var rest := center + Vector3(-0.78, 0, -0.88)
	_box(parent, rest + Vector3.UP * 0.025, Vector3(1.23, 0.05, 0.87), Color("#64735e"))
	for x in [-0.18, 0.18]:
		_box(parent, rest + Vector3(x, 0.075, -0.34), Vector3(0.26, 0.13, 0.23), TIMBER)


func update_board(quest: Variant, adventurers: Array) -> void:
	if not is_instance_valid(quest_text):
		return
	quest_text.text = "У распорядителя" if quest == null else "[%s] %s" % [quest.get("level", "·"), quest.title]
	var offers := PackedStringArray()
	for member in adventurers:
		if member.looking_for_group:
			offers.append(member.name + " · " + member.role)
	group_text.text = "Добровольцев нет" if offers.is_empty() else "\n".join(offers)


func build_dungeon_room(parent: Node3D, room: String, fixtures: Array, biome: String, supply: bool) -> void:
	if BIOME_PALETTES.has(biome):
		var palette: Array = BIOME_PALETTES[biome]
		for index in range(fixtures.size()):
			if index == 0 and supply:
				continue
			var point: Array = fixtures[index]
			var at := Vector3(point[0], 0, point[1])
			if index == 0:
				_dungeon_torch(parent, at, palette[0], biome == "depths")
				continue
			match biome:
				"bastion":
					_box(parent, at + Vector3.UP * 0.70, Vector3(0.45, 1.40, 0.51), palette[0])
					_box(parent, at + Vector3(0, 0.92, 0.27), Vector3(0.38, 0.63, 0.08), palette[2])
					_box(parent, at + Vector3(0, 1.19, 0.29), Vector3(0.44, 0.08, 0.10), BRASS)
				"foundry":
					_box(parent, at + Vector3.UP * 0.32, Vector3(0.71, 0.64, 0.69), palette[0])
					var grate := _box(parent, at + Vector3.UP * 0.65, Vector3(0.54, 0.04, 0.53), palette[2])
					grate.material_override.emission_enabled = true
					grate.material_override.emission = Color("#b54b2a")
					for bar in [-0.16, 0.0, 0.16]:
						_box(parent, at + Vector3(bar, 0.69, 0), Vector3(0.05, 0.05, 0.62), palette[0])
				"depths":
					for shard in range(3):
						var crystal := _box(parent, at + Vector3(shard * 0.19 - 0.19, 0.26 + shard * 0.10, 0),
							Vector3(0.17, 0.62 + shard * 0.16, 0.17), palette[1])
						crystal.rotation.z = (shard - 1) * 0.29
						crystal.rotation.y = shard * 0.65
						crystal.material_override.emission_enabled = true
						crystal.material_override.emission = Color("#29526a")
		return
	var shade: Color = ROOM_COLORS.get(room, Color("#5e595c"))
	for index in range(fixtures.size()):
		var point: Array = fixtures[index]
		var at := Vector3(point[0], 0, point[1])
		if index == 0:
			# The first pocket is reserved for the chest in supply rooms.
			if room not in ["pantry", "records_vault", "cistern"]:
				_dungeon_torch(parent, at, shade, room == "pump_room" or room == "warden_room")
		elif index == 1:
			_dungeon_torch(parent, at, shade, room in ["cistern", "pump_room", "warden_room"])
		else:
			match room:
				"cistern", "warden_room":
					_box(parent, at + Vector3.UP * 0.035, Vector3(0.63, 0.06, 0.68), Color("#467c85"))
				"boss_room", "overseer_room", "reliquary":
					_box(parent, at + Vector3.UP * 0.29, Vector3(0.56, 0.58, 0.55), shade)
					_box(parent, at + Vector3.UP * 0.61, Vector3(0.66, 0.12, 0.63), shade.lightened(0.22))
				_:
					_box(parent, at + Vector3.UP * 0.27, Vector3(0.62, 0.54, 0.65), WOOD)
					_box(parent, at + Vector3.UP * 0.55, Vector3(0.65, 0.065, 0.65), TIMBER)


func _dungeon_torch(parent: Node3D, at: Vector3, shade: Color, cold: bool) -> void:
	_box(parent, at + Vector3.UP * 0.30, Vector3(0.29, 0.60, 0.29), shade.darkened(0.30))
	_box(parent, at + Vector3.UP * 0.61, Vector3(0.38, 0.12, 0.38), Color("#423d4a"))
	var flame := SphereMesh.new()
	flame.radius = 0.12
	flame.height = 0.32
	flame.radial_segments = 8
	flame.rings = 5
	var light_color := Color("#78c9d9") if cold else Color("#f4a75f")
	var glow := _mesh(parent, flame, at + Vector3.UP * 0.79, light_color)
	glow.material_override.emission_enabled = true
	glow.material_override.emission = light_color
	var light := OmniLight3D.new()
	light.light_color = light_color
	light.light_energy = 1.55
	light.omni_range = 5.4
	parent.add_child(light)
	light.position = at + Vector3.UP * 1.11


func build_dungeon_entrance(parent: Node3D, center: Vector3) -> void:
	var lodge := Node3D.new()
	parent.add_child(lodge)
	lodge.position = center
	var stone := Color("#676c60")
	var rim := Color("#929485")
	var grout := Color("#565b53")
	var slate := Color("#3f504e")
	for row in range(7):
		var y := 0.22 + row * 0.38
		var course := stone.lightened(0.045 * posmod(row * 5, 4))
		_box(lodge, Vector3(0, y, -5.35), Vector3(5.35, 0.36, 0.42), course)
		for side in [-1, 1]:
			_box(lodge, Vector3(side * 2.49, y, -3.30), Vector3(0.39, 0.36, 4.19), course)
			_box(lodge, Vector3(side * 1.86, y, -1.38), Vector3(1.33, 0.36, 0.42), course)
			if row % 2 == 0:
				_box(lodge, Vector3(side * 2.43, y, -1.14), Vector3(0.45, 0.35, 0.71), rim)
	_box(lodge, Vector3(0, 2.70, -1.40), Vector3(4.97, 0.49, 0.46), grout)
	_box(lodge, Vector3(0, 0.11, -3.35), Vector3(5.15, 0.22, 4.24), grout)
	_box(lodge, Vector3(0, 1.26, -2.18), Vector3(2.06, 2.18, 0.18), Color("#161d21"))
	for step in range(3):
		var height := (step + 1) * 0.09
		_box(lodge, Vector3(0, height * 0.5, -0.27 - step * 0.37),
			Vector3(2.21, height, 0.40), rim.darkened(0.07 * step))
	for side in [-1, 1]:
		for row in range(4):
			_box(lodge, Vector3(side * (0.99 - row * 0.04), 0.44 + row * 0.46, -1.26),
				Vector3(0.39, 0.43, 0.58), rim)
		_box(lodge, Vector3(side * 0.65, 2.16, -1.26), Vector3(0.49, 0.38, 0.60), rim).rotation.z = side * -0.34
		_box(lodge, Vector3(side * 1.80, 1.62, -1.13), Vector3(0.25, 0.68, 0.11), Color("#363f38"))
		_box(lodge, Vector3(side * 1.80, 1.29, -1.07), Vector3(0.43, 0.13, 0.29), rim)
	_box(lodge, Vector3(0, 2.38, -1.25), Vector3(0.95, 0.29, 0.61), rim)
	_box(lodge, Vector3(0, 2.98, -3.44), Vector3(5.57, 0.18, 4.62), grout)

	for side in [-1, 1]:
		for row in range(5):
			var x: float = side * (0.27 + 0.54 * row)
			var roof := _box(lodge, Vector3(x, 3.89 - 0.16 * row, -3.43),
				Vector3(0.63, 0.19, 4.72), slate.lightened(0.045 * (row % 3)))
			roof.rotation.z = -side * 0.30
	_box(lodge, Vector3(0, 3.99, -3.43), Vector3(0.31, 0.22, 4.76), slate.darkened(0.17))
	_box(lodge, Vector3(-1.64, 3.91, -4.32), Vector3(0.55, 1.08, 0.62), stone)
	_box(lodge, Vector3(-1.64, 4.50, -4.32), Vector3(0.70, 0.16, 0.76), rim)
	_dungeon_torch(lodge, Vector3(-1.45, 0, -0.76), stone, false)
	_dungeon_torch(lodge, Vector3(1.45, 0, -0.76), stone, false)


func build_fortress_gate(parent: Node3D, center: Vector3, locked: bool) -> void:
	var stone := Color("#5b5c64")
	var iron := Color("#2b3138")
	var bronze := Color("#aa7843")
	for side in [-1, 1]:
		for row in range(10):
			var shade := stone.lightened(0.06 * posmod(row * 7, 4))
			_box(parent, center + Vector3(side * 3.73, 0.23 + row * 0.46, -2.85),
				Vector3(3.55, 0.44, 3.48), shade)
		for crenel in range(3):
			_box(parent, center + Vector3(side * (2.42 + crenel * 1.25), 4.84, -1.38),
				Vector3(0.66, 0.48, 0.75), stone)
		_dungeon_torch(parent, center + Vector3(side * 2.26, 0, -0.62), stone, false)
	_box(parent, center + Vector3(0, 3.66, -1.52), Vector3(4.20, 0.78, 1.04), stone.lightened(0.14))
	_box(parent, center + Vector3(0, 1.60, -4.53), Vector3(4.20, 3.20, 0.40), iron.darkened(0.55))
	_box(parent, center + Vector3(0, 2.20, -5.33), Vector3(10.9, 4.40, 0.72), stone)
	_box(parent, center + Vector3(0, 0.08, -1.31), Vector3(3.92, 0.16, 2.44), stone.darkened(0.20))
	for bar in range(-4, 5):
		var height := 3.20 if locked else 0.46
		_box(parent, center + Vector3(bar * 0.39, 3.34 - height / 2, -1.65),
			Vector3(0.14, height, 0.19), iron)
	if locked:
		_box(parent, center + Vector3(0, 1.49, -1.56), Vector3(3.52, 0.14, 0.17), bronze)
		_box(parent, center + Vector3(0, 1.49, -1.41), Vector3(0.41, 0.43, 0.17), bronze)


func build_portal(parent: Node3D, center: Vector3) -> void:
	var back := center + Vector3(0, 0, -1.25)
	_box(parent, back + Vector3(0, 0.10, 0.76), Vector3(2.75, 0.20, 1.35), Color("#515657"))
	_box(parent, back + Vector3(0, 0.21, 0.45), Vector3(2.75, 0.23, 0.92), Color("#646b68"))
	_box(parent, back + Vector3(0, 1.40, -0.10), Vector3(2.45, 2.80, 0.27), Color("#191d23"))
	for side in [-1, 1]:
		for row in range(4):
			_box(parent, back + Vector3(side * (1.17 - 0.05 * row), 0.38 + row * 0.66, 0.12),
				Vector3(0.46, 0.62, 0.65), Color("#737a72").darkened(row * 0.05))
	_box(parent, back + Vector3.UP * 2.89, Vector3(2.77, 0.42, 0.72), Color("#777f75"))


func build_dungeon_floor(parent: Node3D, tiles: Array, openings: Array, biome: String) -> void:
	var floor_tiles := {}
	for tile in tiles:
		floor_tiles[Vector2i(tile[0], tile[1])] = true
	var fog_edges := {}
	for opening in openings:
		fog_edges[Vector4i(opening[0], opening[1], opening[2], opening[3])] = true
	var fog: Array[Transform3D] = []
	var paving := [[], [], [], []]
	var walls: Array[Transform3D] = []
	var caps: Array[Transform3D] = []
	var rubble: Array[Transform3D] = []
	var moss: Array[Transform3D] = []
	for tile: Vector2i in floor_tiles:
		var base := Vector3(tile.x, 0, tile.y)
		var variation := posmod(tile.x * 73 + tile.y * 149, 17)
		var index := variation % paving.size()
		var split := 0.40 + variation % 5 * 0.045
		var rotation := Basis(Vector3.UP, PI * 0.5 if variation % 2 == 0 else 0.0)
		paving[index].append(Transform3D(rotation.scaled_local(Vector3(split - 0.025, 1, 1)),
			base + rotation * Vector3((split - 1) * 0.5, -0.058, 0)))
		paving[(index + 1) % paving.size()].append(Transform3D(rotation.scaled_local(Vector3(0.97 - split, 1, 1)),
			base + rotation * Vector3(split * 0.5, -0.065, 0)))
		for direction in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if floor_tiles.has(tile + direction):
				continue
			var side := Vector3(direction.x, 0, direction.y)
			var basis := Basis(Vector3.UP, PI * 0.5 if direction.x else 0.0)
			var edge := base + side * 0.50
			if fog_edges.has(Vector4i(tile.x, tile.y, direction.x, direction.y)):
				fog.append(Transform3D(basis, edge + side * 0.20 + Vector3.DOWN * 0.04))
				continue
			for row in range(3):
				var offset := side.cross(Vector3.UP) * (0.07 if row % 2 == 0 else -0.07)
				walls.append(Transform3D(basis, edge + offset + Vector3.UP * (0.18 + row * 0.29)))
			caps.append(Transform3D(basis, edge + Vector3.UP * 0.90))
			if variation % 3 == 0:
				var edge_cover := base + side * 0.28
				rubble.append(Transform3D(Basis(Vector3.UP, variation * 0.6), edge_cover))
				for sprig in range(3):
					var leaf := Basis(Vector3.UP, variation + sprig * 1.9)
					moss.append(Transform3D(leaf, edge_cover + Vector3(0.16 * (sprig - 1), 0.03, 0.08 * sprig)))
	_stone_batch(parent, fog, Vector3(1.01, 0.04, 0.58), Color("#202830"))
	var palette: Array = BIOME_PALETTES.get(biome, [Color("#475054"), Color("#67736d"), Color("#586848"), Color("#64716d")])
	_stone_batch(parent, moss, Vector3(0.15, 0.07, 0.36), palette[2])
	_stone_batch(parent, rubble, Vector3(0.28, 0.08, 0.37), palette[2].darkened(0.08))
	_stone_batch(parent, walls, Vector3(1.01, 0.27, 0.39), palette[0])
	_stone_batch(parent, caps, Vector3(1.02, 0.20, 0.48), palette[1])
	var colors := [Color("#64716d"), Color("#535e60"), Color("#4d5a58"), Color("#68665c")]
	if BIOME_PALETTES.has(biome):
		var stone: Color = palette[3]
		colors = [stone, stone.darkened(0.12), stone.darkened(0.20), stone.lightened(0.08)]
	for index in range(paving.size()):
		_stone_batch(parent, paving[index], Vector3(1.0, 0.11, 0.968), colors[index])


func _stone_batch(parent: Node3D, transforms: Array, size: Vector3, color: Color) -> void:
	if transforms.is_empty():
		return
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	mesh.material = material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for index in range(transforms.size()):
		batch.set_instance_transform(index, transforms[index])
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = batch
	parent.add_child(instance)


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
