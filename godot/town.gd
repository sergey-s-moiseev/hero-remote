extends Node3D

const CREAM := Color("#e8c696")
const WOOD := Color("#805134")
const DARK_WOOD := Color("#563724")
const STONE := Color("#b8aaa0")
const TILE := Color("#ac5238")
const TEAL := Color("#376e74")
const SIGN_FONT := preload("res://assets/sign-serif-bold.ttf")
const SIGN_BRASS := Color("#a77d43")
const SIGN_INK := Color("#ffdb98")
const TAVERN_UPPER := 2.35
const HERO_TAVERN_SEAT := [0.95, -1.82]
const PARTY_TAVERN_SEATS := [[2.78, -3.26], [2.78, -4.70]]


const INTERIORS := {
	"town_hall": preload("res://assets/interior_town_hall.glb"),
	"temple": preload("res://assets/interior_temple.glb"),
	"house_1": preload("res://assets/interior_house_1.glb"),
	"house_2": preload("res://assets/interior_house_2.glb"),
	"house_3": preload("res://assets/interior_house_3.glb"),
	"house_4": preload("res://assets/interior_house_4.glb"),
}
const NPC_INTERIOR_POSTS := {
	"tavern": Vector3(1.31, 0, -3.73),
	"town_hall": Vector3(1.55, 0, -3.17),
	"temple": Vector3(0.9, 0, -2.86),
	"smithy": Vector3(0.97, 0, -2.62),
	"ferry": Vector3(0.76, 0, -2.67),
	"quarry_office": Vector3(0.80, 0, -2.70),
	"hospital": Vector3(1.09, 0, -2.55),
}

var rooms := {}
var active_room := ""
var tavern_upstairs: Node3D
var tavern_ground_visible := false
var points: Dictionary
var buildings: Dictionary


func build(places: Dictionary, layout: Dictionary, labels: Dictionary) -> void:
	points = places
	buildings = layout.town_buildings
	_pave_square()
	_building("tavern", 6.00, 1.86, TILE, labels.get("tavern", ""))
	_building("town_hall", 4.15, 1.65, TEAL, labels.get("town_hall", ""))
	_building("temple", 3.46, 1.63, TEAL, labels.get("temple", ""))
	if points.has("hospital"):
		_building("hospital", 3.27, 1.22, Color("#89584d"), labels.get("hospital", ""))
	_building("house_1", 3.12, 1.31, Color("#a8533b"))
	_building("house_2", 3.03, 1.43, Color("#86633f"))
	_building("house_3", 2.83, 1.28, Color("#616e4b"))
	_building("house_4", 2.91, 1.25, Color("#92574c"))
	if points.has("smithy"):
		_building("smithy", 3.29, 1.33, Color("#554b58"), labels.get("smithy", ""))
	if points.has("ferry"):
		_building("ferry", 2.68, 0.98, TEAL, labels.get("ferry", ""))
		var shelter := _prop(_ground(layout.outpost_props.ferry_shelter))
		for x in [-0.78, 0.78]:
			_box(shelter, Vector3(x, 0.78, 0), Vector3(0.14, 1.56, 0.16), WOOD)
		_box(shelter, Vector3(0, 1.61, 0), Vector3(1.94, 0.13, 1.18), TEAL)
		_bench(shelter, Vector3(0, 0, 0), 1.37)
	if points.has("quarry_office"):
		_building("quarry_office", 2.8, 1.02, Color("#806243"), labels.get("quarry_office", ""))
		var cart := _prop(_ground(layout.outpost_props.quarry_cart))
		_box(cart, Vector3(0, 0.48, 0), Vector3(1.12, 0.51, 0.91), DARK_WOOD)
		for x in [-0.44, 0.44]:
			for z in [-0.42, 0.42]:
				_box(cart, Vector3(x, 0.20, z), Vector3(0.29, 0.40, 0.15), STONE)

	var well := _prop(_ground(layout.town_props.well))
	_pole(well, Vector3(0, 0.29, 0), 0.82, 0.58, STONE)
	_pole(well, Vector3(0, 0.59, 0), 0.68, 0.04, Color("#4b514c"))
	for index in range(12):
		var angle := TAU * index / 12.0
		var block := _box(well, Vector3(sin(angle) * 0.71, 0.65, cos(angle) * 0.71),
			Vector3(0.40, 0.22, 0.24), STONE.lightened(0.08 * (index % 3)))
		block.rotation.y = angle
	for side in [-1.0, 1.0]:
		_box(well, Vector3(side * 0.67, 1.08, 0), Vector3(0.15, 2.16, 0.16), DARK_WOOD)
	_roof(well, Vector3(0, 1.95, 0), 1.78, 1.25, 0.47, WOOD)

	var stall := _prop(_ground(layout.town_props.stall))
	_box(stall, Vector3(0, 0.55, 0), Vector3(2.65, 0.22, 1.12), WOOD)
	for side in [-1.0, 1.0]:
		for depth in [-0.48, 0.48]:
			_box(stall, Vector3(side * 1.17, 0.98, depth), Vector3(0.12, 1.96, 0.12), DARK_WOOD)
	for index in range(8):
		var awning := _box(stall, Vector3((index - 3.5) * 0.36, 1.95, 0.04),
			Vector3(0.36, 0.09, 1.63), CREAM if index % 2 == 0 else TILE)
		awning.rotation.x = 0.23

	_shop_sign(stall, "Аукцион", Vector3(0, 1.49, 0.78), 1.83, Color("#533739"))

	var bench := _prop(_ground(layout.town_props.bench), layout.town_props.bench[2])
	_box(bench, Vector3(0, 0.42, 0), Vector3(1.45, 0.13, 0.45), WOOD)
	_box(bench, Vector3(0, 0.74, -0.22), Vector3(1.45, 0.26, 0.10), WOOD)
	for side in [-1.0, 1.0]:
		_box(bench, Vector3(side * 0.55, 0.22, 0), Vector3(0.13, 0.44, 0.32), DARK_WOOD)

	for spot in layout.town_trees:
		_tree(_ground(spot))
	for spot in layout.town_barrels:
		_barrel(_ground(spot))


func _ground(pair: Array) -> Vector3:
	return Vector3(pair[0], 0.0, pair[1])


func _pave_square() -> void:
	var stone := BoxMesh.new()
	stone.size = Vector3(0.70, 0.11, 0.46)
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	batch.mesh = stone
	var rng := RandomNumberGenerator.new()
	rng.seed = 524
	var transforms: Array[Transform3D] = []
	for row in range(-13, 13):
		for column in range(-14, 15):
			var x := (column + (row & 1) * 0.5) * 0.73
			var z := row * 0.49
			if pow(x / 10.2, 2) + pow((z + 0.55) / 6.15, 2) > rng.randf_range(0.90, 1.09):
				continue
			var basis := Basis(Vector3.UP, rng.randf_range(-0.075, 0.075))
			basis = basis.scaled(Vector3(rng.randf_range(0.92, 1.0), 1.0, rng.randf_range(0.92, 1.0)))
			transforms.append(Transform3D(basis, Vector3(x, -0.058, z)))
	batch.instance_count = transforms.size()
	for index in range(transforms.size()):
		batch.set_instance_transform(index, transforms[index])
		batch.set_instance_color(index, Color("#c7a690").lerp(Color("#9a8274"), rng.randf()))
	var pavement := MultiMeshInstance3D.new()
	pavement.multimesh = batch
	pavement.material_override = material
	pavement.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pavement)


func _building(id: String, height: float, rise: float, roof_color: Color, title := "") -> void:
	var width: float = buildings[id][0]
	var depth: float = buildings[id][1]
	var anchor := _prop(points[id], buildings[id][2])
	var building := Node3D.new()
	anchor.add_child(building)
	var front := -0.63
	var middle := front - depth * 0.5
	_box(building, Vector3(0, height * 0.5, middle), Vector3(width, height, depth),
		STONE if id in ["temple", "smithy"] else CREAM)
	_box(building, Vector3(0, 0.18, middle), Vector3(width + 0.12, 0.36, depth + 0.12), STONE)
	_box(building, Vector3(0, 0.09, front + 0.22), Vector3(1.55, 0.18, 0.50), STONE)
	_box(building, Vector3(0, 1.04, front + 0.055), Vector3(1.14, 2.08, 0.16), DARK_WOOD)
	_box(building, Vector3(0, 1.00, front + 0.15), Vector3(0.92, 1.92, 0.10), WOOD)
	for side in [-1.0, 1.0]:
		_box(building, Vector3(side * (width * 0.5 - 0.08), height * 0.5, front),
			Vector3(0.24, height, 0.24), WOOD)
		_box(building, Vector3(side * width * 0.33, 1.7, front + 0.1),
			Vector3(0.60, 0.74, 0.16), DARK_WOOD)
		_box(building, Vector3(side * width * 0.33, 1.7, front + 0.19),
			Vector3(0.43, 0.55, 0.05), Color("#efac52"))
		_box(building, Vector3(side * width * 0.33, 1.7, front + 0.23),
			Vector3(0.065, 0.55, 0.08), WOOD)
	if id == "tavern":
		_box(building, Vector3(0, TAVERN_UPPER, front + 0.1), Vector3(width, 0.21, 0.28), WOOD)
		for side in [-1, 1]:
			var window := Vector3(side * 1.37, 3.67, front + 0.13)
			_box(building, window, Vector3(0.78, 0.94, 0.17), DARK_WOOD)
			_box(building, window + Vector3.FORWARD * -0.09, Vector3(0.59, 0.74, 0.08), Color("#efac52"))
			_box(building, window + Vector3.FORWARD * -0.16, Vector3(0.077, 0.75, 0.06), WOOD)
	_box(building, Vector3(0, height - 0.15, front), Vector3(width, 0.22, 0.22), WOOD)
	_roof(building, Vector3(0, height, middle), width + 0.55, depth + 0.65, rise, roof_color)
	_box(building, Vector3(width * 0.30, height + rise * 0.7, middle - depth * 0.20),
		Vector3(0.57, rise + 0.56, 0.61), STONE)

	if not title.is_empty():
		var board_width := minf(width - 0.55, 3.65)
		var sign_y := TAVERN_UPPER + 0.45 if id == "tavern" else height - 0.38
		var color := Color("#244e4b") if roof_color == TEAL else Color("#55352c")
		_shop_sign(building, title, Vector3(0, sign_y, front + 0.26), board_width, color)
	if id == "town_hall":
		_box(building, Vector3(1.34, 1.20, front + 0.36), Vector3(0.86, 0.99, 0.14), WOOD)
		for offset in [Vector2(-0.20, 0.21), Vector2(0.17, 0.17), Vector2(-0.03, -0.19)]:
			_box(building, Vector3(1.34 + offset.x, 1.20 + offset.y, front + 0.45),
				Vector3(0.22, 0.30, 0.02), CREAM)

	var interior := _build_interior(anchor, id, width, depth, middle, front)
	rooms[id] = {"anchor": anchor, "outside": building, "inside": interior}


func _shop_sign(parent: Node3D, title: String, at: Vector3, width: float, color: Color) -> void:
	var sign := Node3D.new()
	parent.add_child(sign)
	sign.position = at
	var heading := ""
	var name := title
	var quote := title.find("«")
	if quote > 0:
		heading = title.left(quote).strip_edges()
		name = title.substr(quote + 1).trim_suffix("»")
	elif title.length() > 19:
		var split := title.find(" ")
		if split > 0:
			heading = title.left(split)
			name = title.substr(split + 1)
	var height := 0.46 if heading.is_empty() else 0.67
	_box(sign, Vector3.ZERO, Vector3(width, height, 0.15), DARK_WOOD)
	_box(sign, Vector3(0, 0, 0.077), Vector3(width - 0.10, height - 0.08, 0.035), SIGN_BRASS)
	_box(sign, Vector3(0, 0, 0.099), Vector3(width - 0.155, height - 0.133, 0.034), color)
	for side in [-1.0, 1.0]:
		var rivet := _box(sign, Vector3(side * (width * 0.5 - 0.115), 0, 0.125),
			Vector3(0.055, 0.055, 0.025), SIGN_BRASS.lightened(0.22))
		rivet.rotation.z = PI / 4.0
	if not heading.is_empty():
		_sign_line(sign, heading, 0.135, width - 0.48, 0.175, SIGN_INK.darkened(0.12))
	_sign_line(sign, name, 0.0 if heading.is_empty() else -0.098, width - 0.48, 0.32, SIGN_INK)


func _sign_line(parent: Node3D, text: String, y: float, width: float, size: float, color: Color) -> void:
	var label := Label3D.new()
	label.font = SIGN_FONT
	label.font_size = 64
	var measured := SIGN_FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.font_size)
	label.pixel_size = minf(size / label.font_size, width / measured.x)
	label.text = text
	label.modulate = color
	label.outline_size = 0
	parent.add_child(label)
	label.position = Vector3(0, y, 0.122)


func _build_interior(anchor: Node3D, id: String, width: float, depth: float, middle: float,
		front: float) -> Node3D:
	var inside := Node3D.new()
	anchor.add_child(inside)
	for row in range(12):
		var length := depth / 12.0
		var z := front - (row + 0.5) * length
		var color := STONE if id in ["temple", "smithy"] else Color("#ad8055")
		_box(inside, Vector3(0, -0.041, z), Vector3(width, 0.08, length - 0.009),
			color.darkened(0.048 * (row % 4)))
	var back := front - depth + 0.095
	var wall_height := 1.05 if NPC_INTERIOR_POSTS.has(id) else 0.64
	_box(inside, Vector3(0, wall_height * 0.5, back), Vector3(width, wall_height, 0.19), CREAM)
	_box(inside, Vector3(0, wall_height + 0.025, back), Vector3(width, 0.05, 0.20), WOOD)
	for side in [-1.0, 1.0]:
		var edge: float = side * (width * 0.5 - 0.095)
		_box(inside, Vector3(edge, 0.19, middle), Vector3(0.19, 0.38, depth), STONE)
		_box(inside, Vector3(edge, 0.40, middle), Vector3(0.19, 0.065, depth), WOOD)
		var short := width * 0.5 - 0.62
		_box(inside, Vector3(side * (0.62 + short * 0.5), 0.19, front),
			Vector3(short, 0.38, 0.19), STONE)
	if id == "smithy":
		_build_forge(inside)
	elif id == "tavern":
		_build_tavern(inside)
	elif id == "hospital":
		_box(inside, Vector3(-1.28, 0.34, -2.67), Vector3(0.91, 0.34, 2.0), DARK_WOOD)
		_box(inside, Vector3(-1.28, 0.55, -2.67), Vector3(0.91, 0.20, 1.91), Color("#e5ded0"))
		_box(inside, Vector3(-1.28, 0.68, -3.36), Vector3(0.67, 0.16, 0.42), CREAM)
		_box(inside, Vector3(-1.28, 0.68, -2.28), Vector3(0.93, 0.10, 1.08), TEAL)
		_table(inside, Vector3(1.12, 0, -3.57), Vector2(1.19, 0.55))
		for x in [0.82, 1.02, 1.25]:
			_pole(inside, Vector3(x, 0.92, -3.53), 0.08, 0.17, CREAM if x == 0.82 else TEAL)
	elif id in ["ferry", "quarry_office"]:
		_table(inside, Vector3(-0.94, 0, -2.76), Vector2(1.04, 0.55))
		_box(inside, Vector3(-0.98, 0.86, -2.71), Vector3(0.32, 0.06, 0.25), CREAM)
		_bench(inside, Vector3(0.85, 0, -3.18), 0.92)
	else:
		var detail: Node3D = INTERIORS[id].instantiate()
		inside.add_child(detail)
		if id.begins_with("house_"):
			detail.position = Vector3(-0.27, 0, -0.89)
			_furnish_home(inside, id)
		elif id == "town_hall":
			_table(inside, Vector3(-1.27, 0, -3.71), Vector2(1.28, 0.59))
			_bench(inside, Vector3(1.49, 0, -3.87), 1.18)
			_box(inside, Vector3(-1.34, 0.86, -3.69), Vector3(0.33, 0.055, 0.26), TEAL)
		elif id == "temple":
			for side in [-1.0, 1.0]:
				_bench(inside, Vector3(side * 1.46, 0, -2.62), 0.92)
				_sideboard(inside, Vector3(side * 1.38, 0, -3.83), 0.80)
	if id == "tavern":
		var fire := OmniLight3D.new()
		fire.light_color = Color("#ffad58")
		fire.light_energy = 1.26
		fire.omni_range = 3.2
		inside.add_child(fire)
		fire.position = Vector3(-1.66, 0.63, -3.30)
	inside.hide()
	return inside


func _build_tavern(parent: Node3D) -> void:
	_box(parent, Vector3(1.29, 0.51, -3.21), Vector3(2.02, 1.02, 0.47), DARK_WOOD)
	_box(parent, Vector3(1.29, 1.04, -3.21), Vector3(2.13, 0.14, 0.60), WOOD)
	for x in [0.58, 1.32, 2.05]:
		_pole(parent, Vector3(x, 1.15, -3.19), 0.11, 0.20, CREAM)
	_ale_table(parent, Vector3(1.71, 0, -1.77),
		[[1.71, -1.07], [1.71, -2.47], HERO_TAVERN_SEAT])
	_ale_table(parent, Vector3(2.78, 0, -3.98), PARTY_TAVERN_SEATS)
	_table(parent, Vector3(-2.83, 0, -4.62), Vector2(1.18, 0.67))
	_bench(parent, Vector3(-2.83, 0, -5.26), 1.16)
	_pole(parent, Vector3(-3.05, 0.88, -4.62), 0.14, 0.16, CREAM)
	_pole(parent, Vector3(-2.60, 0.84, -4.55), 0.16, 0.04, STONE)
	_box(parent, Vector3(-0.65, 0.43, -3.90), Vector3(0.92, 0.85, 0.32), STONE)
	var steps := 11
	for index in range(steps):
		var height := TAVERN_UPPER * (index + 1) / steps
		_box(parent, Vector3(-1.88, height * 0.5, -1.15 - (index + 0.5) * 2.51 / steps),
			Vector3(1.03, height, 2.51 / steps + 0.018), WOOD if index % 2 == 0 else DARK_WOOD)
	for index in range(4):
		var progress := index / 3.0
		_box(parent, Vector3(-2.42, TAVERN_UPPER * progress + 0.39, -1.20 - 2.4 * progress),
			Vector3(0.08, 0.78, 0.08), DARK_WOOD)
	var rail := _box(parent, Vector3(-2.42, TAVERN_UPPER * 0.5 + 0.77, -2.40),
		Vector3(0.11, 0.11, 3.36), WOOD)
	rail.rotation.x = 0.75

	tavern_upstairs = Node3D.new()
	parent.add_child(tavern_upstairs)
	tavern_upstairs.position.y = TAVERN_UPPER
	_box(tavern_upstairs, Vector3(1.14, -0.055, -3.18), Vector3(4.89, 0.11, 5.10), Color("#a1785a"))
	_box(tavern_upstairs, Vector3(-1.82, -0.055, -4.64), Vector3(1.11, 0.11, 2.10), WOOD)
	_box(tavern_upstairs, Vector3(1.14, 0.52, -5.69), Vector3(4.89, 1.05, 0.16), CREAM)
	_box(tavern_upstairs, Vector3(3.56, 0.25, -3.18), Vector3(0.14, 0.50, 5.04), CREAM)
	_box(tavern_upstairs, Vector3(-1.30, 0.26, -2.03), Vector3(0.12, 0.52, 1.75), DARK_WOOD)
	var bed := Vector3(1.52, 0, -2.91)
	_box(tavern_upstairs, bed + Vector3.UP * 0.24, Vector3(1.18, 0.48, 1.89), DARK_WOOD)
	_box(tavern_upstairs, bed + Vector3.UP * 0.52, Vector3(1.10, 0.20, 1.74), CREAM)
	_box(tavern_upstairs, bed + Vector3(0, 0.65, 0.26), Vector3(1.12, 0.10, 1.19), TEAL)
	_box(tavern_upstairs, bed + Vector3(0, 0.66, -0.60), Vector3(0.78, 0.16, 0.40), Color("#f0dbc0"))
	_box(tavern_upstairs, bed + Vector3(0, 0.44, -0.94), Vector3(1.22, 0.88, 0.16), WOOD)
	var bucket := Vector3(2.83, 0, -1.45)
	_pole(tavern_upstairs, bucket + Vector3.UP * 0.15, 0.39, 0.30, WOOD)
	_pole(tavern_upstairs, bucket + Vector3.UP * 0.29, 0.33, 0.04, Color("#519897"))
	_pole(tavern_upstairs, bucket + Vector3.UP * 0.16, 0.40, 0.04, STONE)
	_sideboard(tavern_upstairs, Vector3(2.58, 0, -5.29), 1.30)
	_table(tavern_upstairs, Vector3(2.90, 0, -3.05), Vector2(0.64, 0.69))
	_bench(tavern_upstairs, Vector3(2.93, 0, -3.83), 0.70)
	tavern_upstairs.hide()


func _ale_table(parent: Node3D, center: Vector3, seats: Array) -> void:
	_pole(parent, center + Vector3.UP * 0.36, 0.19, 0.72, DARK_WOOD)
	_pole(parent, center + Vector3.UP * 0.76, 0.51, 0.12, WOOD)
	for seat in seats:
		_pole(parent, Vector3(seat[0], 0.21, seat[1]), 0.23, 0.42, DARK_WOOD)
	_pole(parent, center + Vector3(0.06, 0.90, -0.10), 0.08, 0.16, CREAM)


func _furnish_home(parent: Node3D, id: String) -> void:
	var runner: Color = {
		"house_1": Color("#665779"), "house_2": Color("#9c5f45"),
		"house_3": Color("#6b7850"), "house_4": Color("#486d70"),
	}[id]
	_box(parent, Vector3(0.07, 0.006, -1.95), Vector3(0.71, 0.012, 1.78), runner)
	_table(parent, Vector3(1.08, 0, -1.88), Vector2(0.87, 0.67))
	_bench(parent, Vector3(1.08, 0, -1.07), 0.78)
	_sideboard(parent, Vector3(-1.11, 0, -1.13), 0.88)
	_box(parent, Vector3(1.19, 0.843, -1.91), Vector3(0.29, 0.062, 0.23), runner)
	_pole(parent, Vector3(0.84, 0.88, -1.88), 0.081, 0.14, CREAM)


func _table(parent: Node3D, center: Vector3, surface: Vector2) -> void:
	_box(parent, center + Vector3.UP * 0.76, Vector3(surface.x, 0.12, surface.y), WOOD)
	for side in [-1.0, 1.0]:
		for depth in [-1.0, 1.0]:
			var leg := Vector3(side * (surface.x * 0.5 - 0.09), 0.35, depth * (surface.y * 0.5 - 0.09))
			_box(parent, center + leg, Vector3(0.10, 0.70, 0.10), DARK_WOOD)


func _bench(parent: Node3D, center: Vector3, length: float) -> void:
	_box(parent, center + Vector3.UP * 0.41, Vector3(length, 0.11, 0.35), WOOD)
	for side in [-1.0, 1.0]:
		_box(parent, center + Vector3(side * (length * 0.5 - 0.12), 0.18, 0), Vector3(0.12, 0.36, 0.26), DARK_WOOD)


func _sideboard(parent: Node3D, center: Vector3, width: float) -> void:
	_box(parent, center + Vector3.UP * 0.35, Vector3(width, 0.70, 0.33), DARK_WOOD)
	_box(parent, center + Vector3.UP * 0.71, Vector3(width + 0.05, 0.10, 0.38), WOOD)
	for side in [-1.0, 1.0]:
		_box(parent, center + Vector3(side * width / 4.0, 0.37, 0.18), Vector3(width / 2.2, 0.45, 0.04), WOOD)
		_pole(parent, center + Vector3(side * width * 0.24, 0.84, 0), 0.072, 0.16, CREAM)


func _build_forge(room: Node3D) -> void:
	var coal := Color("#3c2929")
	var brick := Color("#80554a")
	_box(room, Vector3(-1.10, 0.46, -2.76), Vector3(0.92, 0.92, 0.83), brick)
	_box(room, Vector3(-1.10, 0.65, -2.298), Vector3(0.64, 0.39, 0.09), coal)
	_box(room, Vector3(-1.10, 0.46, -2.237), Vector3(0.37, 0.15, 0.15), Color("#ee6a33"))
	_box(room, Vector3(-1.10, 1.05, -2.83), Vector3(0.58, 0.46, 0.56), STONE)
	var fire := OmniLight3D.new()
	fire.light_color = Color("#ff9946")
	fire.light_energy = 1.15
	fire.omni_range = 2.35
	room.add_child(fire)
	fire.position = Vector3(-1.10, 0.75, -2.09)
	var anvil := Vector3(0.36, 0, -2.70)
	_pole(room, anvil + Vector3.UP * 0.23, 0.31, 0.46, WOOD)
	_box(room, anvil + Vector3.UP * 0.50, Vector3(0.43, 0.15, 0.31), coal)
	var iron := Color("#505864")
	_box(room, anvil + Vector3.UP * 0.65, Vector3(0.79, 0.14, 0.29), iron)
	var horn := _box(room, anvil + Vector3(-0.40, 0.61, 0), Vector3(0.25, 0.11, 0.17), iron)
	horn.rotation.z = 0.29
	_box(room, Vector3(1.21, 0.79, -2.96), Vector3(0.56, 0.12, 0.40), DARK_WOOD)
	for x in [1.05, 1.26, 1.43]:
		_box(room, Vector3(x, 0.88, -2.94), Vector3(0.13, 0.075, 0.28), iron)


func interior_at(position: Vector3) -> String:
	for id: String in rooms:
		var local: Vector3 = rooms[id].anchor.to_local(position)
		var half_width: float = float(buildings[id][0]) * 0.5
		var depth: float = buildings[id][1]
		if absf(local.x) < half_width and local.z < -0.40 and local.z > -0.63 - depth:
			return id
	return ""


func show_room_at(hero: Vector3) -> String:
	var entered := interior_at(hero)
	if entered != active_room:
		if rooms.has(active_room):
			rooms[active_room].inside.hide()
			rooms[active_room].outside.show()
		if rooms.has(entered):
			rooms[entered].outside.hide()
			rooms[entered].inside.show()
		active_room = entered
	tavern_ground_visible = active_room == "tavern" and hero.y < TAVERN_UPPER - 0.38
	if tavern_upstairs != null:
		tavern_upstairs.visible = active_room == "tavern" and not tavern_ground_visible
	return active_room


func tavern_seat(seat: Array) -> Vector3:
	return rooms.tavern.anchor.to_global(Vector3(seat[0], 0, seat[1]))


func room_focus(id: String) -> Vector3:
	return rooms[id].anchor.to_global(Vector3(0, 0.38, -0.63 - float(buildings[id][1]) * 0.5))


func npc_position(room: String, actor: String) -> Vector3:
	var station: Vector3 = NPC_INTERIOR_POSTS.get(room, Vector3(0, 0, -2.39))
	if room == "tavern" and actor == "guard":
		station = Vector3(0.20, 0, -3.59)
	if room == "town_hall" and actor == "guard":
		station = Vector3(0.99, 0, -1.16)
	return rooms[room].anchor.to_global(station)


func room_is_open(room: String) -> bool:
	return tavern_ground_visible if room == "tavern" else active_room == room


func _roof(parent: Node3D, center: Vector3, width: float, depth: float, rise: float, color: Color) -> void:
	var pitch := atan2(rise, width * 0.5)
	var length := Vector2(width * 0.5, rise).length()
	var gable := PrismMesh.new()
	gable.size = Vector3(width - 0.16, rise, depth - 0.13)
	_mesh(parent, gable, center + Vector3.UP * rise * 0.5, color.darkened(0.24))
	for side in [-1.0, 1.0]:
		for row in range(5):
			var section := (row + 0.5) / 5.0
			var roof_row := _box(parent, center + Vector3(side * width * 0.5 * section,
				rise * (1.0 - section), 0), Vector3(length / 5.0 + 0.04, 0.19, depth + (row % 2) * 0.05),
				color.lightened(row * 0.023))
			roof_row.rotation.z = -side * pitch
	_box(parent, center + Vector3.UP * (rise + 0.06), Vector3(0.18, 0.19, depth + 0.10), color.darkened(0.16))


func _tree(spot: Vector3) -> void:
	var tree := _prop(spot)
	_pole(tree, Vector3(0, 1.05, 0), 0.23, 2.1, DARK_WOOD)
	for offset in [Vector3(-0.55, 2.15, 0), Vector3(0.57, 2.26, 0.18),
			Vector3(0, 2.70, -0.22), Vector3(-0.08, 2.2, 0.57)]:
		var crown := SphereMesh.new()
		crown.radius = 0.90
		crown.height = 1.68
		crown.radial_segments = 10
		crown.rings = 5
		_mesh(tree, crown, offset, Color("#788b43").lightened((offset.y - 2.15) * 0.24))


func _barrel(spot: Vector3) -> void:
	var barrel := _prop(spot)
	_pole(barrel, Vector3.UP * 0.38, 0.32, 0.76, WOOD)
	for height in [0.15, 0.64]:
		_pole(barrel, Vector3.UP * height, 0.33, 0.065, Color("#65615c"))
	_pole(barrel, Vector3.UP * 0.77, 0.26, 0.027, DARK_WOOD)


func _prop(spot: Vector3, yaw := 0.0) -> Node3D:
	var prop := Node3D.new()
	add_child(prop)
	prop.position = spot
	prop.rotation.y = yaw
	return prop


func _box(parent: Node3D, center: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	return _mesh(parent, box, center, color)


func _pole(parent: Node3D, center: Vector3, radius: float, height: float, color: Color) -> void:
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = radius
	cylinder.bottom_radius = radius
	cylinder.height = height
	cylinder.radial_segments = 12
	_mesh(parent, cylinder, center, color)


func _mesh(parent: Node3D, shape: Mesh, center: Vector3, color: Color) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	instance.mesh = shape
	instance.material_override = material
	parent.add_child(instance)
	instance.position = center
	return instance
