extends Node3D

const InteriorLighting := preload("res://interior_lighting.gd")
const Terrain := preload("res://terrain_view.gd")
const SurfaceMaterials := preload("res://surface_materials.gd")
const ApproachDoor := preload("res://approach_door.gd")
const PARTITION_PLASTER := preload("res://assets/interiors/room_plaster_panel.glb")
const PARTITION_TIMBER := preload("res://assets/interiors/room_timber_beam.glb")
const CELLAR_ENTRY := preload("res://assets/environment/cellar-entrance.glb")
const CELLAR_WALL := preload("res://assets/environment/cellar-wall.glb")
const CELLAR_TILE := preload("res://assets/environment/cellar-tile.glb")
const CELLAR_STEPS := preload("res://assets/environment/cellar-steps.glb")
const LANTERN := preload("res://assets/environment/lantern.glb")
const MUSHROOMS := preload("res://assets/environment/mushrooms.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const ARCHIVE_LODGE := preload("res://assets/environment/archive-lodge.glb")
const ARCHIVE_WEB := preload("res://assets/interiors/archive_corner_web.glb")
const ARCHIVE_DEBRIS := [
	preload("res://assets/interiors/archive_fallen_folios.glb"),
	preload("res://assets/interiors/archive_rolled_parchment.glb"),
	preload("res://assets/interiors/archive_damaged_bindings.glb"),
]
const FORTRESS := preload("res://assets/environment/fortress.glb")
const PORTCULLIS := preload("res://assets/environment/portcullis.glb")

const INK := Color("#443128")
const PROPS := {
	"guild_board": preload("res://assets/interiors/guild_board.glb"),
	"seated_table": preload("res://assets/interiors/seated_table.glb"),
	"guild_table": preload("res://assets/interiors/guild_table.glb"),
	"guild_trophies": preload("res://assets/interiors/guild_trophies.glb"),
	"guild_bench": preload("res://assets/interiors/guild_bench.glb"),
	"guild_archives": preload("res://assets/interiors/guild_archives.glb"),
	"guild_equipment": preload("res://assets/interiors/guild_equipment.glb"),
	"guild_banner": preload("res://assets/interiors/guild_banner.glb"),
	"kennel": preload("res://assets/interiors/kennel.glb"),
	"torch": preload("res://assets/interiors/torch.glb"),
	"cold_torch": preload("res://assets/interiors/cold_torch.glb"),
	"bastion": preload("res://assets/interiors/bastion.glb"),
	"foundry": preload("res://assets/interiors/foundry.glb"),
	"depths": preload("res://assets/interiors/depths.glb"),
	"crate": preload("res://assets/interiors/crate.glb"),
	"pool": preload("res://assets/interiors/pool.glb"),
	"altar": preload("res://assets/interiors/altar.glb"),
	"portal": preload("res://assets/interiors/portal.glb"),
	"fog_module": preload("res://assets/interiors/fog_module.glb"),
	"crypt_ashlar": preload("res://assets/interiors/crypt_ashlar.glb"),
	"crypt_coping": preload("res://assets/interiors/crypt_coping.glb"),
	"crypt_paving": preload("res://assets/interiors/crypt_paving.glb"),
	"moss_module": preload("res://assets/interiors/moss_module.glb"),
	"rubble_module": preload("res://assets/interiors/rubble_module.glb"),
}
const BIOME_PALETTES := {
	"bastion": [Color("#5a5963"), Color("#716875"), Color("#7b5e62"), Color("#5e595b")],
	"foundry": [Color("#594347"), Color("#866155"), Color("#a56348"), Color("#645055")],
	"depths": [Color("#3d465e"), Color("#677c9e"), Color("#627b8a"), Color("#535273")],
}
const ARCHIVE_PAVING := [Color("#918671"), Color("#938773"), Color("#8e826f"), Color("#958975")]
const TABLES := [Vector3(58.65, 0, 19.03), Vector3(62.15, 0, 20.28), Vector3(59.35, 0, 22.70)]
const GUILD_SEATS := [Vector3(0.60, 0, 0.86), Vector3(0.60, 0, -0.86),
	Vector3(-0.60, 0, 0.86), Vector3(-0.60, 0, -0.86)]

var quest_text: Label3D
var group_text: Label3D
var doors: Array[ApproachDoor] = []


func build_guild(parent: Node3D, board_position: Vector3, furnishings: Array) -> void:
	var board := _indoor_prop(parent, "guild_board", board_position + Vector3(0, 0, -1.25))
	_title(board, "Наряды на подвиг", Vector3(-0.74, 1.91, 0.166), 0.0036)
	_title(board, "Соучастники", Vector3(0.74, 1.91, 0.166), 0.0036)
	quest_text = _title(board, "", Vector3(-0.74, 1.37, 0.166), 0.0028)
	group_text = _title(board, "", Vector3(0.74, 1.37, 0.166), 0.0028)
	for center in TABLES.slice(0, 2):
		_indoor_prop(parent, "seated_table", center)
		var opposite_bench := _indoor_prop(parent, "guild_bench", center + Vector3(0, 0, GUILD_SEATS[1].z))
		opposite_bench.scale = Vector3(2.02, 1, 0.35)
	for item in furnishings:
		var at := Vector3(item[1], 0, item[2])
		_indoor_prop(parent, "guild_" + item[0], at).scale = Vector3(item[3] * 2.0, 1.0, item[4] * 2.0)


static func guild_guest_slot(slot: int, reserved_tables: Array[int]) -> Vector2i:
	var available: Array[int] = []
	for index in range(TABLES.size()):
		if index not in reserved_tables:
			available.append(index)
	if available.is_empty() or slot >= available.size() * GUILD_SEATS.size():
		return Vector2i(-1, -1)
	return Vector2i(available[slot % available.size()], floori(float(slot) / available.size()))


static func guild_seat(table_index: int, seat_index: int) -> Vector3:
	var offset: Vector3 = GUILD_SEATS[seat_index]
	if table_index == 1:
		# Prefer the end clear of the pillar beside this table.
		offset.x = -offset.x
	return TABLES[table_index] + offset


func build_guild_lighting(parent: Node3D) -> void:
	for at: Vector3 in [Vector3(-5, 1.63, -4.70), Vector3(0, 1.63, -7), Vector3(5, 1.63, -4.70),
			Vector3(0, 1.63, 5.80)]:
		_lantern(parent, at + Vector3(0.30, 0, 0.33), 8.6, 2.1, true)
	_lantern(parent, Vector3(-3.06, 2.95, 2.38), 9.7, 1.84, true)
	_lantern(parent, Vector3(3.91, 2.95, 2.80), 9.7, 1.84, true)


func build_guild_partitions(parent: Node3D, walls: Array) -> Node3D:
	var high := Node3D.new()
	parent.add_child(high)
	_add_door(parent, Vector3(-10.23, 0, 0), PI * .5, 2.13, 2.12, true)
	for wall: Array in walls:
		var start := Vector3(wall[0], 0, wall[1]) - parent.global_position
		var end := Vector3(wall[2], 0, wall[3]) - parent.global_position
		var axis := start.direction_to(end)
		var length := start.distance_to(end)
		var yaw := atan2(-axis.z, axis.x)
		var door := float(wall[4])
		var width := float(wall[5])
		var sections := [Vector2(0, length)]
		if width > 0.0:
			sections = [Vector2(0, door - width * .5), Vector2(door + width * .5, length)]
			var center := start + axis * door
			_add_door(parent, center, yaw, width, 2.10)
			for side in [-1.0, 1.0]:
				_module(parent, PARTITION_TIMBER, center + axis * (width * .5 + .035) * side + Vector3.UP * 1.10,
					Vector3(.13, 2.20, .31), yaw)
			_module(high, PARTITION_TIMBER, center + Vector3.UP * 2.22, Vector3(width + .16, .19, .31), yaw)
		for section: Vector2 in sections:
			var span := section.y - section.x
			var center := start + axis * ((section.x + section.y) * .5)
			_module(parent, PARTITION_PLASTER, center + Vector3.UP * .54, Vector3(span, 1.08, .26), yaw)
			_module(parent, PARTITION_TIMBER, center + Vector3.UP * 1.10, Vector3(span, .11, .30), yaw)
			_module(high, PARTITION_PLASTER, center + Vector3.UP * 1.76, Vector3(span, 1.23, .25), yaw)
	InteriorLighting.include(parent)
	high.hide()
	return high


func _module(parent: Node3D, asset: PackedScene, position: Vector3, size: Vector3, yaw: float) -> void:
	_prop(parent, asset, position, yaw).scale = size


func _add_door(parent: Node3D, at: Vector3, yaw: float, width: float, height: float, double_leaf := false) -> void:
	var door := ApproachDoor.new()
	parent.add_child(door)
	door.position = at
	door.rotation.y = yaw
	door.build(width, height, double_leaf)
	doors.append(door)


func advance_doors(positions: Array[Vector3], delta: float) -> void:
	for index in range(doors.size() - 1, -1, -1):
		if is_instance_valid(doors[index]):
			doors[index].advance(positions, delta)
		else:
			doors.remove_at(index)


func build_kennel(parent: Node3D, center: Vector3) -> void:
	_indoor_prop(parent, "kennel", center + Vector3(-0.78, 0, -0.88))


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
	for index in range(fixtures.size()):
		if index == 0 and (supply or room in ["pantry", "records_vault", "cistern"]):
			continue
		var point: Array = fixtures[index]
		var at := Vector3(point[0], 0, point[1])
		if biome == "cellar":
			if index == 0:
				_lantern(parent, at)
			elif room == "cellar_vault":
				_prop(parent, MUSHROOMS, at, float(index) * 1.17)
			else:
				var barrel := _prop(parent, BARREL, at, float(index) * 0.89)
				barrel.scale = Vector3(0.71, 0.85, 0.71)
		elif BIOME_PALETTES.has(biome):
			if index == 0:
				_dungeon_torch(parent, at, biome == "depths")
			else:
				_indoor_prop(parent, biome, at)
		elif index <= 1:
			_dungeon_torch(parent, at, room in ["cistern", "pump_room", "warden_room"])
		else:
			match room:
				"cistern", "warden_room":
					_indoor_prop(parent, "pool", at)
				"boss_room", "overseer_room", "reliquary":
					_indoor_prop(parent, "altar", at)
				_:
					_indoor_prop(parent, "crate", at)


func _dungeon_torch(parent: Node3D, at: Vector3, cold: bool) -> void:
	InteriorLighting.hide_fixture_shadow(_indoor_prop(parent, "cold_torch" if cold else "torch", at))
	var light := OmniLight3D.new()
	light.light_color = Color("#78c9d9") if cold else Color("#f4a75f")
	light.light_energy = 1.55
	light.omni_range = 5.4
	InteriorLighting.lamp_shadows(light)
	parent.add_child(light)
	light.position = at + Vector3.UP * 1.11


func build_dungeon_entrance(parent: Node3D, center: Vector3) -> void:
	var lodge := _prop(parent, ARCHIVE_LODGE, center)
	SurfaceMaterials.apply(lodge, "archive")
	_add_door(lodge, Vector3(0, .08, -1.34), 0.0, 2.04, 1.97, true)
	for side in [-1, 1]:
		_lantern(parent, center + Vector3(side * 1.47, 0, -0.75))


func build_fortress_gate(parent: Node3D, center: Vector3, locked: bool) -> void:
	_prop(parent, FORTRESS, center)
	_prop(parent, PORTCULLIS, center + Vector3(0, 0.10 if locked else 2.88, -1.64))
	for side in [-1, 1]:
		_lantern(parent, center + Vector3(side * 2.26, 0, -0.62))


func build_cellar_entrance(parent: Node3D, center: Vector3) -> void:
	_prop(parent, CELLAR_ENTRY, center)
	_lantern(parent, center + Vector3(1.05, 0.05, -0.71))


func build_cellar_steps(parent: Node3D, center: Vector3) -> void:
	_prop(parent, CELLAR_STEPS, center + Vector3(0, 0, 1.44), PI)


func _lantern(parent: Node3D, at: Vector3, radius := 5.5, energy := 1.65, indoor := false) -> void:
	InteriorLighting.hide_fixture_shadow(_prop(parent, LANTERN, at))
	var light := OmniLight3D.new()
	light.light_color = Color("#ffba6d")
	light.light_energy = energy
	light.omni_range = radius
	if indoor:
		InteriorLighting.restrict(light)
	else:
		InteriorLighting.lamp_shadows(light)
	parent.add_child(light)
	light.position = at + Vector3.UP * 0.99


func _prop(parent: Node3D, scene: PackedScene, at: Vector3, yaw := 0.0) -> Node3D:
	var model: Node3D = scene.instantiate()
	parent.add_child(model)
	model.position = at
	model.rotation.y = yaw
	return model


func build_portal(parent: Node3D, center: Vector3) -> void:
	_indoor_prop(parent, "portal", center)


func build_dungeon_floor(parent: Node3D, tiles: Array, openings: Array, biome: String, nodes: Array = []) -> void:
	var floor_tiles := {}
	for tile in tiles:
		floor_tiles[Vector2i(tile[0], tile[1])] = true
	var fog_edges := {}
	for opening in openings:
		fog_edges[Vector4i(opening[0], opening[1], opening[2], opening[3])] = true
	if biome == "cellar":
		_build_cellar_floor(parent, floor_tiles, fog_edges)
		return
	var fog: Array[Transform3D] = []
	var paving := [[], [], [], []]
	var walls: Array[Transform3D] = []
	var caps: Array[Transform3D] = []
	var rubble: Array[Transform3D] = []
	var moss: Array[Transform3D] = []
	var archive := biome.is_empty()
	for tile: Vector2i in floor_tiles:
		var base := Vector3(tile.x, 0, tile.y)
		var variation := posmod(tile.x * 73 + tile.y * 149, 17)
		var index := posmod(hash(tile), paving.size()) if archive else variation % paving.size()
		var second := 1 + posmod(hash(Vector2i(tile.y, tile.x)), paving.size() - 1) if archive else 1
		if archive:
			paving[index].append(Transform3D(Basis.IDENTITY, base + Vector3.DOWN * .057))
		else:
			var split := 0.40 + variation % 5 * 0.045
			var rotation := Basis(Vector3.UP, PI * 0.5 if variation % 2 == 0 else 0.0)
			paving[index].append(Transform3D(rotation.scaled_local(Vector3(split - 0.025, 1, 1)),
				base + rotation * Vector3((split - 1) * 0.5, -0.058, 0)))
			paving[(index + second) % paving.size()].append(Transform3D(rotation.scaled_local(Vector3(0.97 - split, 1, 1)),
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
	_stone_batch(parent, "fog_module", fog, Vector3(1.01, 0.04, 0.58), Color("#202830"))
	var palette: Array = BIOME_PALETTES.get(biome, [Color("#475054"), Color("#67736d"), Color("#586848"), Color("#64716d")])
	if archive:
		palette = [Color("#545b61"), Color("#5b6268"), palette[2], palette[3]]
	_stone_batch(parent, "moss_module", moss, Vector3(0.15, 0.07, 0.36), palette[2])
	_stone_batch(parent, "rubble_module", rubble, Vector3(0.28, 0.08, 0.37), palette[2].darkened(0.08))
	_stone_batch(parent, "crypt_ashlar", walls, Vector3(1.01, 0.27, 0.39), palette[0],
		_archive_paving_material(palette[0]) if archive else null)
	_stone_batch(parent, "crypt_coping", caps, Vector3(1.02, 0.20, 0.48), palette[1],
		_archive_paving_material(palette[1]) if archive else null)
	var colors := [Color("#64716d"), Color("#535e60"), Color("#4d5a58"), Color("#68665c")]
	if archive:
		colors = ARCHIVE_PAVING
	elif BIOME_PALETTES.has(biome):
		var stone: Color = palette[3]
		colors = [stone, stone.darkened(0.12), stone.darkened(0.20), stone.lightened(0.08)]
	for index in range(paving.size()):
		var material := _archive_paving_material(colors[index]) if archive else null
		_stone_batch(parent, "crypt_paving", paving[index], Vector3(.989, .11, .989 if archive else .968), colors[index], material)
	if archive and not floor_tiles.is_empty():
		_dress_archive(parent, nodes, floor_tiles, fog_edges)


func _archive_paving_material(color: Color) -> ShaderMaterial:
	# The unjointed mineral grain spans slab edges. The meshes provide the actual joints.
	var material := SurfaceMaterials.make(9, color)
	material.set_shader_parameter("grain_scale", 0.24)
	material.set_shader_parameter("grain_strength", 0.25)
	return material


func _dress_archive(parent: Node3D, nodes: Array, floor_tiles: Dictionary, fog_edges: Dictionary) -> void:
	var dressing := Node3D.new()
	dressing.name = "ArchiveDressing"
	parent.add_child(dressing)
	for room: Dictionary in nodes:
		if not room.has("room_extent"):
			continue
		var center := Vector2i(room.x, room.y)
		var extent := Vector2i(room.room_extent[0], room.room_extent[1])
		var north_wall: Array[Vector2i] = []
		var corners: Array[Vector2i] = []
		for dx in range(-extent.x, extent.x + 1):
			for dz in range(-extent.y, extent.y + 1):
				# The main walking lanes leave each room along its central axes.
				var offset := Vector2i(absi(dx), absi(dz))
				if offset.x < 2 or offset.y < 2 or offset == extent:
					continue
				var tile := center + Vector2i(dx, dz)
				if not floor_tiles.has(tile):
					continue
				var exterior := Vector2i(0, signi(dz))
				var wall := not floor_tiles.has(tile + exterior) and not fog_edges.has(
					Vector4i(tile.x, tile.y, exterior.x, exterior.y))
				if not wall:
					continue
				if dz < 0:
					north_wall.append(tile)
				var near_fixture := false
				for fixture: Array in room.get("fixtures", []):
					if Vector2(tile).distance_to(Vector2(fixture[0], fixture[1])) < 1.05:
						near_fixture = true
						break
				if not near_fixture:
					corners.append(tile)
		var by_distance := func(a: Vector2i, b: Vector2i) -> bool:
			return a.distance_squared_to(center) < b.distance_squared_to(center)
		north_wall.sort_custom(by_distance)
		corners.sort_custom(by_distance)
		var variant := posmod(String(room.id).hash(), 6)
		if not north_wall.is_empty():
			var tile := north_wall[0]
			_prop(dressing, ARCHIVE_WEB, Vector3(tile.x, 0.55, tile.y - 0.245),
				PI if tile.x > center.x else 0.0)
		var first := Vector2.INF
		for tile in corners:
			var point := Vector2(tile).move_toward(Vector2(center), 0.30)
			if first.distance_to(point) < 2.7:
				continue
			var second := first != Vector2.INF
			var prop := _prop(dressing, ARCHIVE_DEBRIS[(variant + int(second)) % ARCHIVE_DEBRIS.size()],
				Vector3(point.x, 0.006, point.y), (variant - 2.5) * 0.26 + float(second) * 0.36)
			prop.scale *= 0.96 if second else 1.18
			if second:
				break
			first = point


func _build_cellar_floor(parent: Node3D, tiles: Dictionary, openings: Dictionary) -> void:
	var paving: Array[Transform3D] = []
	var walls: Array[Transform3D] = []
	for tile: Vector2i in tiles:
		var base := Vector3(tile.x, 0, tile.y)
		var turn := float(posmod(tile.x * 71 + tile.y * 151, 4)) * PI * 0.5
		paving.append(Transform3D(Basis(Vector3.UP, turn), base))
		for direction: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if tiles.has(tile + direction) or openings.has(Vector4i(tile.x, tile.y, direction.x, direction.y)):
				continue
			var side := Vector3(direction.x, 0, direction.y)
			var orientation := Basis(Vector3.UP, PI * 0.5 if direction.x else 0.0)
			walls.append(Transform3D(orientation, base + side * 0.5))
	Terrain.batch_scene(parent, CELLAR_TILE, paving, true, 0.0, SurfaceMaterials.make(1, Color("#707871"), true))
	Terrain.batch_scene(parent, CELLAR_WALL, walls, true, 0.0, SurfaceMaterials.make(0, Color("#6a6260"), true, true))


func _stone_batch(parent: Node3D, asset: String, transforms: Array, size: Vector3, color: Color,
		material: Material = null) -> void:
	if transforms.is_empty():
		return
	var model: Node3D = PROPS[asset].instantiate()
	var geometry := model.find_child("Geometry", true, false) as MeshInstance3D
	var mesh := geometry.mesh as ArrayMesh
	if material == null:
		var stone := mesh.surface_get_material(0).duplicate() as StandardMaterial3D
		stone.albedo_color = color
		material = stone
	model.free()
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for index in range(transforms.size()):
		var placement: Transform3D = transforms[index]
		batch.set_instance_transform(index, placement.scaled_local(size))
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = batch
	instance.material_override = material
	parent.add_child(instance)


func _indoor_prop(parent: Node3D, key: String, at: Vector3) -> Node3D:
	var model: Node3D = PROPS[key].instantiate()
	parent.add_child(model)
	model.position = at
	return model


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
