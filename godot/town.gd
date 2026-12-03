extends Node3D

const Terrain := preload("res://terrain_view.gd")
const SurfaceMaterials := preload("res://surface_materials.gd")
const SurfaceProps := preload("res://surface_props.gd")
const InteriorLighting := preload("res://interior_lighting.gd")
const PAVING_GRAIN := preload("res://assets/environment/paving-grain.png")
const CREAM := Color("#e8c696")
const WOOD := Color("#805134")
const DARK_WOOD := Color("#563724")
const STONE := Color("#b8aaa0")
const TEAL := Color("#376e74")
const SIGN_FONT := preload("res://assets/sign-serif-bold.ttf")
const SIGN_INK := Color("#ffdb98")
const TAVERN_UPPER := 2.35
const TAVERN_TABLES := [[1.71, -1.77], [2.92, -4.42], [-2.58, -2.35],
	[0.77, -4.87], [2.96, -6.57], [-1.86, -6.33]]
const STOOLS_PER_TABLE := 4
const BAR_STOOLS := [[4.94, -1.55], [4.94, -2.42], [4.94, -3.29], [4.94, -4.16], [4.94, -5.03], [4.94, -5.90]]
const ROOM_WALL_LAYER := 1 << 15
const TAVERN_WALL := "res://assets/tavern/taproom-module.glb"
const TAVERN_EXTERIOR := preload("res://assets/tavern/tavern-exterior.glb")
const TAVERN_COUNTER := "res://assets/tavern/bar-counter.glb"
const TAVERN_LONG_BAR := "res://assets/tavern/long-bar.glb"
const TAVERN_TABLE := "res://assets/tavern/round-table.glb"
const TAVERN_STOOL := "res://assets/tavern/stool.glb"
const TAVERN_TANKARD := "res://assets/tavern/tankard.glb"
const TAVERN_HEARTH := "res://assets/tavern/hearth.glb"

const COTTAGE_RED := preload("res://assets/village/cottage-red.glb")
const COTTAGE_TEAL := preload("res://assets/village/cottage-teal.glb")
# Each entry has the model, fitted width multiplier, height, and sign (Y, offset from facade).
const EXTERIORS := {
	"town_hall": [preload("res://assets/village/town-hall.glb"), 1.0, 5.65, Vector2(2.15, 0.36)],
	"temple": [preload("res://assets/village/temple.glb"), 0.86, 5.20, Vector2(2.55, -0.10)],
	"hospital": [preload("res://assets/village/hospital.glb"), 1.0, 4.55, Vector2(2.35, 0.14)],
	"house_1": [COTTAGE_RED, 0.91, 4.17, Vector2.ZERO],
	"house_2": [COTTAGE_TEAL, 0.88, 4.25, Vector2.ZERO],
	"house_3": [COTTAGE_RED, 0.93, 3.93, Vector2.ZERO],
	"house_4": [COTTAGE_TEAL, 0.88, 3.88, Vector2.ZERO],
	"smithy": [preload("res://assets/village/smithy.glb"), 1.0, 4.73, Vector2(2.25, 0.36)],
	"ferry": [COTTAGE_TEAL, 0.88, 3.66, Vector2(1.91, 0.02)],
	"quarry_office": [preload("res://assets/village/quarry-office.glb"), 0.90, 3.65, Vector2(2.21, 0.14)],
}
const WELL := preload("res://assets/village/square-well.glb")
const BENCH := preload("res://assets/village/bench.glb")
const TREE := preload("res://assets/village/tree.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const SHOP_PLAQUE := preload("res://assets/surface_props/shop-plaque.glb")
const NOTICE_BOARD := preload("res://assets/surface_props/notice-board.glb")
const WALL_LAMP := preload("res://assets/surface_props/wall-lamp.glb")
const FERRY_SHELTER := preload("res://assets/village/ferry-shelter.glb")
const QUARRY_CART := preload("res://assets/village/quarry-cart.glb")

const INTERIOR_LANTERN := preload("res://assets/interiors/lantern.glb")
const ROOM_PLASTER := preload("res://assets/interiors/room_plaster_panel.glb")
const ROOM_TIMBER := preload("res://assets/interiors/room_timber_beam.glb")
const ROOM_COPING := preload("res://assets/interiors/room_coping.glb")
const ROOM_CEILING := preload("res://assets/interiors/room_ceiling_boards.glb")
const TAVERN_PANTRY := "res://assets/interiors/tavern_pantry.glb"
const TAVERN_BEDROOM := "res://assets/interiors/tavern_upper.glb"
const TAVERN_STAIRS := "res://assets/interiors/tavern_stairs.glb"
const INTERIORS := {
	"tavern": "res://assets/interiors/tavern.glb",
	"town_hall": "res://assets/interiors/town_hall.glb",
	"temple": "res://assets/interiors/temple.glb",
	"house_1": "res://assets/interiors/house_1.glb",
	"house_2": "res://assets/interiors/house_2.glb",
	"house_3": "res://assets/interiors/house_3.glb",
	"house_4": "res://assets/interiors/house_4.glb",
	"smithy": "res://assets/interiors/smithy.glb",
	"hospital": "res://assets/interiors/hospital.glb",
	"ferry": "res://assets/interiors/ferry.glb",
	"quarry_office": "res://assets/interiors/quarry_office.glb",
}
const NPC_INTERIOR_POSTS := {
	"tavern": Vector3(1.31, 0, -3.73),
	"town_hall": Vector3(1.55, 0, -3.17),
	"temple": Vector3(0.9, 0, -2.86),
	"smithy": Vector3(1.26, 0, -2.78),
	"ferry": Vector3(0.76, 0, -2.67),
	"quarry_office": Vector3(0.80, 0, -2.70),
	"hospital": Vector3(1.72, 0, -3.03),
}

var rooms := {}
var surface_seed := 0
var active_room := ""
var tavern_upstairs: Node3D
var tavern_upper_walls: Node3D
var tavern_ground_lights: Node3D
var tavern_ground_visible := false
var points: Dictionary
var buildings: Dictionary
var capacities: Dictionary
var web_assets: Node
var _pending_interiors := {}
var lantern_glass := StandardMaterial3D.new()
var lantern_lights: Array[OmniLight3D] = []
var night_glow := 0.0
var paving_materials: Array[StandardMaterial3D] = []
var wind_trees: Array[Node3D] = []
var wind_signs: Array[Node3D] = []


func build(places: Dictionary, layout: Dictionary, labels: Dictionary) -> void:
	points = places
	buildings = layout.town_buildings
	capacities = layout.get("room_capacity", {})
	lantern_glass.albedo_color = Color("#d2a777")
	lantern_glass.emission = Color("#ffc06e")
	_pave_square()
	_build_tavern_room(labels.get("tavern", ""))
	for id: String in EXTERIORS:
		if points.has(id):
			_building(id, labels.get(id, ""))
	if points.has("ferry"):
		_place_model(self, FERRY_SHELTER, _ground(layout.outpost_props.ferry_shelter), Vector3(2.15, 1.91, 1.22))
	if points.has("quarry_office"):
		_place_model(self, QUARRY_CART, _ground(layout.outpost_props.quarry_cart),
			Vector3(1.13, 0.82, 1.33), -0.31)

	var well := _prop(_ground(layout.town_props.well))
	_place_model(well, WELL, Vector3.ZERO, Vector3.ONE)
	Terrain.add_well_water(well, Vector3(0, 0.55, 0), Vector2(0.53, 0.53))
	_lantern(well, Vector3(-0.56, 1.44, 0.12), 3.6)

	_place_model(self, BENCH, _ground(layout.town_props.bench), Vector3(1.60, 0.92, 0.62),
		layout.town_props.bench[2])
	for spot in layout.town_trees:
		var at := _ground(spot)
		var variation := 0.89 + 0.23 * fposmod(at.x * 0.395 + at.z * 0.317, 1.0)
		wind_trees.append(_place_model(self, TREE, at, Vector3(2.85, 3.75, 2.70) * variation, at.x * 0.48))
	for spot in layout.town_barrels:
		var at := _ground(spot)
		_place_model(self, BARREL, at, Vector3(0.70, 0.83, 0.70), at.z * 0.83)


func _ground(pair: Array) -> Vector3:
	return Vector3(pair[0], 0.0, pair[1])


func _pave_square() -> void:
	_paving_verge()
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 524
	var z := -6.8
	while z < 5.5:
		var depth := rng.randf_range(0.40, 0.56)
		var x := -10.4 + rng.randf_range(-0.32, 0.32)
		while x < 10.4:
			var width := rng.randf_range(0.43, 0.93)
			var center := Vector2(x + width * 0.5, z + depth * 0.5)
			var edge := Vector2(center.x / 10.2, (center.y + 0.55) / 6.05).length()
			var size := Vector2(width, depth)
			if edge < rng.randf_range(0.92, 1.07) and _paving_clear(center, size):
				var taper := 1.0 - 0.56 * smoothstep(0.88, 1.06, edge)
				_paving_cell(surface, center, size * taper, rng)
			x += width
		z += depth
	# Smaller stones break up the last rows where people step off the square.
	for index in range(128):
		var angle := TAU * index / 128.0 + rng.randf_range(-0.018, 0.018)
		var spread := rng.randf_range(1.025, 1.116)
		var spot := Vector2(10.2 * cos(angle), 6.05 * sin(angle)) * spread + Vector2(0, -0.55)
		var size := Vector2(rng.randf_range(0.13, 0.29), rng.randf_range(0.12, 0.23))
		if _paving_clear(spot, size):
			_paving_cell(surface, spot, size, rng)
	_show_paving("VillagePaving", surface.commit(), false)


func _paving_verge() -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := [0.0, 0.91, 1.03, 1.16]
	var colors := [Color("#8c7f68"), Color("#85765e"), Color("#887957"), Color("#8b7a50")]
	var opacity := [1.0, 0.98, 0.74, 0.0]
	for index in range(64):
		var a := TAU * index / 64.0
		var b := TAU * (index + 1) / 64.0
		for band in range(rings.size() - 1):
			for corner: Vector2 in [Vector2(a, band), Vector2(a, band + 1), Vector2(b, band + 1),
					Vector2(a, band), Vector2(b, band + 1), Vector2(b, band)]:
				var theta := corner.x
				var level := int(corner.y)
				var radius: float = rings[level] * (1.0 + 0.025 * cos(7.0 * theta) + 0.022 * sin(13.0 * theta))
				var at := Vector2(10.2 * cos(theta), 6.05 * sin(theta)) * radius + Vector2(0, -0.55)
				var shade: Color = colors[level].srgb_to_linear()
				shade.a = opacity[level]
				surface.set_normal(Vector3.UP)
				surface.set_color(shade)
				surface.set_uv(at * 0.59)
				surface.add_vertex(Vector3(at.x, -0.017, at.y))
	_show_paving("PackedEarthVerge", surface.commit(), true)


func _show_paving(label: String, mesh: Mesh, blended: bool) -> void:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = PAVING_GRAIN
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.roughness = 0.92
	paving_materials.append(material)
	if blended:
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var pavement := MeshInstance3D.new()
	pavement.mesh = mesh
	pavement.material_override = material
	pavement.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pavement.name = label
	add_child(pavement)


func _paving_clear(center: Vector2, size: Vector2) -> bool:
	var half := size * 0.5
	for id: String in buildings:
		if not points.has(id):
			continue
		var bounds: Array = buildings[id]
		var relative := Vector3(center.x, 0, center.y) - Vector3(points[id])
		var yaw := float(bounds[2])
		var local := relative.rotated(Vector3.UP, -yaw)
		var margin_x := absf(cos(yaw)) * half.x + absf(sin(yaw)) * half.y
		var margin_z := absf(sin(yaw)) * half.x + absf(cos(yaw)) * half.y
		if absf(local.x) < float(bounds[0]) * 0.5 + margin_x 				and local.z < -0.69 + margin_z and local.z > -0.63 - float(bounds[1]) - margin_z:
			return false
	return true


func _paving_cell(surface: SurfaceTool, center: Vector2, size: Vector2, rng: RandomNumberGenerator) -> void:
	var half := size * 0.5 - Vector2.ONE * 0.014
	var corners: Array[Vector2] = []
	for sign_vector: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var point := sign_vector * half
		var trim := half * Vector2(rng.randf_range(0.16, 0.34), rng.randf_range(0.16, 0.38))
		var along := Vector2(sign_vector.x * trim.x, 0)
		var across := Vector2(0, sign_vector.y * trim.y)
		if sign_vector.x == sign_vector.y:
			corners.append(point - across)
			corners.append(point - along)
		else:
			corners.append(point - along)
			corners.append(point - across)
	var shade := Color("#968a77").lerp(Color("#baad94"), rng.randf()).srgb_to_linear()
	for index in range(corners.size()):
		var a := corners[index]
		var b := corners[(index + 1) % corners.size()]
		var lip := 0.86
		_paving_face(surface, center, [Vector2.ZERO, a * lip, b * lip], shade, -0.004)
		_paving_face(surface, center, [a * lip, a, b, a * lip, b, b * lip], shade.darkened(0.16), -0.009)


func _paving_face(surface: SurfaceTool, center: Vector2, points_on_face: Array, shade: Color, y: float) -> void:
	for point: Vector2 in points_on_face:
		surface.set_normal(Vector3.UP)
		surface.set_color(shade)
		surface.set_uv((center + point) * 1.26)
		surface.add_vertex(Vector3(center.x + point.x, y, center.y + point.y))


func _build_tavern_room(title: String) -> void:
	var width: float = buildings.tavern[0]
	var depth: float = buildings.tavern[1]
	var anchor := _prop(points.tavern, buildings.tavern[2])
	var outside := Node3D.new()
	anchor.add_child(outside)
	var front := -0.63
	var middle := front - depth * 0.5
	# The Meshy model's main door sits right of its centre and behind the roof overhang.
	var facade := _place_model(outside, TAVERN_EXTERIOR, Vector3(-0.58, -0.025, middle + 0.39),
		Vector3(width, 6.85, depth + 0.30))
	SurfaceMaterials.apply(facade, "terracotta_facade", surface_seed + hash("tavern"))
	_lantern(outside, Vector3(0.75, 1.65, front), 3.7)
	if not title.is_empty():
		_shop_sign(outside, title, Vector3(0, 2.22, front + 0.11), 2.65, Color("#55352c"))
	_register_room("tavern", anchor, outside, width, depth, front)

func _building(id: String, title: String) -> void:
	var width: float = buildings[id][0]
	var depth: float = buildings[id][1]
	var anchor := _prop(points[id], buildings[id][2])
	var outside := Node3D.new()
	anchor.add_child(outside)
	var front := -0.63
	var spec: Array = EXTERIORS[id]
	var facade := _place_model(outside, spec[0], Vector3(0, -0.055, front), Vector3(width * spec[1], spec[2], depth))
	var roofing := "slate_facade" if id in ["town_hall", "hospital", "house_2", "house_4"] else "terracotta_facade"
	SurfaceMaterials.apply(facade, roofing, surface_seed + hash(id))
	var sign: Vector2 = spec[3]
	_lantern(outside, Vector3(0.78, 1.68, front - 0.08), 3.7 if sign.x > 0 else 2.8)
	if sign.x > 0 and not title.is_empty():
		var board_width := minf(width * 0.66, 2.75)
		_shop_sign(outside, title, Vector3(0, sign.x, front + sign.y), board_width, TEAL.darkened(0.37))
	if id == "town_hall":
		_place_model(outside, NOTICE_BOARD, Vector3(1.34, 1.20, front - 0.30), Vector3.ONE)
	_register_room(id, anchor, outside, width, depth, front)


func _register_room(id: String, anchor: Node3D, outside: Node3D, width: float, depth: float, front: float) -> void:
	rooms[id] = {"anchor": anchor, "outside": outside, "inside": null, "enclosure": null,
		"capacity": capacities.get(id, [30, 10] if id == "tavern" else [2, 4])}
	_pending_interiors[id] = Vector3(width, depth, front)
	if web_assets == null:
		_prepare_room(id)


func prefetch_room(id: String, priority := false) -> void:
	if id == "tavern_upper":
		id = "tavern"
	if web_assets != null and _pending_interiors.has(id):
		web_assets.request_asset(INTERIORS[id], priority)


func _prepare_room(id: String) -> bool:
	if not _pending_interiors.has(id):
		return true
	if not ResourceLoader.exists(INTERIORS[id]):
		prefetch_room(id, true)
		return false
	var room: Dictionary = rooms[id]
	var dimensions: Vector3 = _pending_interiors[id]
	var inside := _build_interior(room.anchor, id, dimensions.x, dimensions.y, dimensions.z)
	room.inside = inside
	room.enclosure = _interior_enclosure(inside, id, dimensions.x, dimensions.y, dimensions.z)
	_pending_interiors.erase(id)
	return true


func set_night_lighting(strength: float) -> void:
	if is_equal_approx(strength, night_glow):
		return
	night_glow = strength
	lantern_glass.emission_enabled = strength > 0.0
	lantern_glass.emission_energy_multiplier = strength
	for light in lantern_lights:
		light.visible = strength > 0.0
		light.light_energy = 1.15 * strength


func _lantern(parent: Node3D, at: Vector3, radius: float) -> void:
	var lamp := _place_model(parent, WALL_LAMP, at, Vector3.ONE)
	var glass := lamp.find_child("Glass", true, false) as MeshInstance3D
	if lantern_glass.albedo_texture == null:
		var source := glass.get_active_material(0) as StandardMaterial3D
		lantern_glass.albedo_texture = source.albedo_texture
	glass.material_override = lantern_glass
	glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var light := OmniLight3D.new()
	light.light_color = Color("#ffac5d")
	light.light_energy = 1.15
	light.omni_range = radius
	light.omni_attenuation = 1.3
	parent.add_child(light)
	light.position = at + Vector3.BACK * 0.14
	light.hide()
	lantern_lights.append(light)


func _shop_sign(parent: Node3D, title: String, at: Vector3, width: float, color: Color) -> void:
	var sign := Node3D.new()
	parent.add_child(sign)
	sign.position = at
	wind_signs.append(sign)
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
	var plaque := _place_model(sign, SHOP_PLAQUE, Vector3.ZERO, Vector3(width, height, 1))
	SurfaceProps.tint(plaque.find_child("SignFace", true, false) as MeshInstance3D, color.lightened(.35))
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



func _interior_enclosure(inside: Node3D, id: String, width: float, depth: float, front: float) -> Node3D:
	var enclosure := Node3D.new()
	inside.add_child(enclosure)
	var height := TAVERN_UPPER + 2.45 if id == "tavern" else 2.85
	var middle := front - depth * 0.5
	for side in [-1.0, 1.0]:
		var x: float = side * (width * 0.5 - 0.10)
		_architecture(enclosure, ROOM_PLASTER, Vector3(x, height * 0.5, middle),
			Vector3(0.18, height, depth))
		var bay := width * 0.5 - 0.64
		_architecture(enclosure, ROOM_PLASTER, Vector3(side * (0.64 + bay * 0.5), height * 0.5, front),
			Vector3(bay, height, 0.19))
		var jamb: float = side * 0.70
		_architecture(enclosure, ROOM_TIMBER, Vector3(jamb, 1.14, front), Vector3(0.14, 2.28, 0.24))
		for z in [middle, front - depth + 0.20]:
			_architecture(enclosure, ROOM_TIMBER, Vector3(x - side * 0.12, height * 0.5, z),
				Vector3(0.13, height, 0.17))
	var lintel := 2.28
	_architecture(enclosure, ROOM_PLASTER, Vector3(0, (height + lintel) * 0.5, front),
		Vector3(1.28, height - lintel, 0.19))
	_architecture(enclosure, ROOM_TIMBER, Vector3(0, lintel, front), Vector3(1.54, 0.14, 0.24))
	# Place the enclosure behind the existing low wall and its timber rail.
	_architecture(enclosure, ROOM_PLASTER, Vector3(0, height * 0.5, front - depth + 0.02),
		Vector3(width, height, 0.14))
	_architecture(enclosure, ROOM_CEILING, Vector3(0, height, middle), Vector3(width, 0.18, depth + 0.16))
	for fraction in [0.2, 0.5, 0.8]:
		_architecture(enclosure, ROOM_TIMBER, Vector3(0, height - 0.14, front - depth * fraction),
			Vector3(width, 0.15, 0.20))
	SurfaceMaterials.apply(enclosure, "interior")
	InteriorLighting.include(enclosure)
	enclosure.hide()
	return enclosure


func _build_interior(anchor: Node3D, id: String, width: float, depth: float, front: float) -> Node3D:
	var interior := load(INTERIORS[id]) as PackedScene
	var inside: Node3D = interior.instantiate()
	anchor.add_child(inside)
	var back := front - depth + 0.095
	if id == "tavern":
		for side in [-1.0, 1.0]:
			_place_model(inside, load(TAVERN_WALL) as PackedScene, Vector3(side * width * 0.25, 0, back),
				Vector3(width * 0.5, 1.62, 0.20))
		_build_tavern(inside)
		tavern_ground_lights = Node3D.new()
		inside.add_child(tavern_ground_lights)
		_room_light(tavern_ground_lights, Vector3(-0.65, 0.66, -4.10), 4.4, 1.75)
		_interior_lamp(tavern_ground_lights, Vector3(-2.99, 1.38, back + 0.30))
		_interior_lamp(tavern_ground_lights, Vector3(2.88, 1.52, -2.74))
	elif id == "smithy":
		_room_light(inside, Vector3(-2.28, 0.87, -2.75), 3.5, 1.80)
		_interior_lamp(inside, Vector3(-2.62, 1.19, back + 0.24))
	elif id == "hospital":
		_interior_lamp(inside, Vector3(-3.64, 1.39, -4.43))
		_interior_lamp(inside, Vector3(3.55, 1.33, -4.41))
		_room_light(inside, Vector3(0, 1.50, back + 1.37), 4.4, .72)
	elif id.begins_with("house_"):
		_interior_lamp(inside, Vector3(-width * 0.30, 0.61, back + 0.17))
	elif NPC_INTERIOR_POSTS.has(id):
		_interior_lamp(inside, Vector3(-width * 0.39, 1.17, back + 0.20))
	_partition_rooms(inside, id, width, depth)
	if id in ["tavern", "quarry_office"]:
		Terrain.animate_bucket_water(inside)
	SurfaceMaterials.apply(inside, "interior")
	InteriorLighting.include(inside)
	inside.hide()
	return inside


func _interior_lamp(room: Node3D, at: Vector3) -> void:
	InteriorLighting.hide_fixture_shadow(_place_model(room, INTERIOR_LANTERN, at, Vector3.ONE))
	_room_light(room, at + Vector3(0, 0.11, 0.22), 4.7, 1.05)


func _room_light(room: Node3D, at: Vector3, radius: float, energy: float) -> void:
	var light := OmniLight3D.new()
	light.light_color = Color("#ffad58")
	light.light_energy = energy
	light.omni_range = radius
	InteriorLighting.restrict(light)
	room.add_child(light)
	light.position = at


func _build_tavern(parent: Node3D) -> void:
	_place_model(parent, load(TAVERN_COUNTER) as PackedScene, Vector3(1.29, 0, -3.21), Vector3(2.13, 1.11, 0.60))
	for x in [0.58, 2.05]:
		_place_model(parent, load(TAVERN_TANKARD) as PackedScene, Vector3(x, 1.09, -3.19), Vector3(0.15, 0.18, 0.13))
	for table: Array in TAVERN_TABLES:
		_ale_table(parent, Vector3(table[0], 0, table[1]), _guest_stools(table))
	for seat: Array in BAR_STOOLS:
		_place_model(parent, load(TAVERN_STOOL) as PackedScene, Vector3(seat[0], 0, seat[1]), Vector3(0.46, 0.42, 0.46))
	_place_model(parent, load(TAVERN_LONG_BAR) as PackedScene, Vector3(5.47, 0, -3.70), Vector3.ONE)
	_place_model(parent, load(TAVERN_TANKARD) as PackedScene, Vector3(-3.05, 0.82, -4.62), Vector3(0.15, 0.18, 0.13))
	_place_model(parent, load(TAVERN_HEARTH) as PackedScene, Vector3(-0.65, 0, -4.48), Vector3(1.32, 1.47, 0.74))

	_place_model(parent, load(TAVERN_STAIRS) as PackedScene, Vector3.ZERO, Vector3.ONE)
	tavern_upstairs = _place_model(parent, load(TAVERN_BEDROOM) as PackedScene, Vector3.UP * TAVERN_UPPER, Vector3.ONE)
	_tavern_rooms(tavern_upstairs)
	tavern_upstairs.hide()


func _tavern_rooms(upper: Node3D) -> void:
	tavern_upper_walls = Node3D.new()
	upper.add_child(tavern_upper_walls)
	# Open doorways connect the landing to the north row of bedrooms.
	for segment: Vector2 in [Vector2(-5.79, -4.44), Vector2(-3.34, 1.57), Vector2(2.67, 5.79)]:
		_tavern_partition(upper, Vector2(segment.x, -6.10), Vector2(segment.y, -6.10))
	_tavern_partition(upper, Vector2(.42, -8.49), Vector2(.42, -6.10))
	_tavern_partition(upper, Vector2(-5.79, -8.49), Vector2(5.79, -8.49), false)
	for x in [-5.79, 5.79]:
		_tavern_partition(upper, Vector2(x, -8.49), Vector2(x, -.77), false)
	_tavern_partition(upper, Vector2(3.42, -3.52), Vector2(5.79, -3.52))
	for segment: Vector2 in [Vector2(-3.52, -2.6), Vector2(-1.50, -.77)]:
		_tavern_partition(upper, Vector2(3.42, segment.x), Vector2(3.42, segment.y))
	for x in [-3.89, 2.12]:
		_tavern_door_frame(upper, Vector2(x, -6.10), 0.0)
	_tavern_door_frame(upper, Vector2(3.42, -2.05), PI * .5)
	_interior_lamp(upper, Vector3(-4.17, 1.29, -8.37))
	_interior_lamp(upper, Vector3(3.85, 1.29, -8.37))
	_interior_lamp(upper, Vector3(-3.24, 1.32, -5.97))
	_room_light(upper, Vector3(1.55, 1.60, -3.22), 5.0, .75)


func _tavern_door_frame(upper: Node3D, at: Vector2, yaw: float) -> void:
	for side: float in [-1.0, 1.0]:
		var point := at + Vector2.RIGHT.rotated(-yaw) * side * .58
		_architecture(upper, ROOM_TIMBER, Vector3(point.x, .49, point.y),
			Vector3(.082, .98, .235), yaw, false)
		_architecture(tavern_upper_walls, ROOM_TIMBER, Vector3(point.x, 1.51, point.y),
			Vector3(.082, 1.06, .235), yaw, false)
	_architecture(tavern_upper_walls, ROOM_TIMBER, Vector3(at.x, 2.07, at.y),
		Vector3(1.32, .14, .235), yaw)


func _tavern_partition(upper: Node3D, start: Vector2, finish: Vector2, full_height := true) -> void:
	var center := (start + finish) * .5
	var direction := finish - start
	var span := direction.length()
	var yaw := -atan2(direction.y, direction.x)
	_architecture(upper, ROOM_PLASTER, Vector3(center.x, .47, center.y),
		Vector3(span, .94, .14), yaw)
	for height in [.088, .94]:
		_architecture(upper, ROOM_COPING, Vector3(center.x, height, center.y),
			Vector3(span, .102, .19), yaw, false)
	if full_height:
		_architecture(tavern_upper_walls, ROOM_PLASTER, Vector3(center.x, 1.62, center.y),
			Vector3(span, 1.36, .14), yaw)


func _partition_rooms(parent: Node3D, id: String, width: float, depth: float) -> void:
	if id in ["ferry", "quarry_office"]:
		return
	if id == "tavern":
		_partition(parent, Vector2(-5.88, -7.23), Vector2(-2.40, -7.23), 2.35, .62)
		_partition(parent, Vector2(-2.40, -8.46), Vector2(-2.40, -7.23), 2.35, -.5)
		_place_model(parent, load(TAVERN_PANTRY) as PackedScene, Vector3(-4.21, 0, -7.95), Vector3.ONE)
		return
	var back := -0.63 - depth
	var division := back + 2.98
	var door_width := 1.70 if id == "hospital" else 1.34
	_partition(parent, Vector2(-width * .5 + .10, division), Vector2(width * .5 - .10, division), 2.8, .5, door_width)


func _partition(parent: Node3D, start: Vector2, finish: Vector2, height: float, doorway: float,
		door_width := 1.10) -> void:
	if not parent.has_meta("partition_upper"):
		var high := Node3D.new()
		parent.add_child(high)
		parent.set_meta("partition_upper", high)
		high.hide()
	var high: Node3D = parent.get_meta("partition_upper")
	var vector := finish - start
	var axis := vector.normalized()
	var length := vector.length()
	var yaw := -atan2(axis.y, axis.x)
	var gaps: Array = [[0.0, length]]
	if doorway >= 0.0 and length >= 2.0:
		var margin := door_width * .5 + .06
		var door := clampf(length * doorway, margin, length - margin)
		gaps = [[0.0, door - door_width * .5], [door + door_width * .5, length]]
		var arch := start + axis * door
		_architecture(high, ROOM_TIMBER, Vector3(arch.x, 2.26 + (height - 2.26) * .5, arch.y),
			Vector3(door_width, maxf(.05, height - 2.26), .20), yaw)
	var cut := .54
	for piece: Array in gaps:
		var center := start + axis * (float(piece[0] + piece[1]) * .5)
		var span := float(piece[1] - piece[0])
		_architecture(parent, ROOM_PLASTER, Vector3(center.x, cut * .5, center.y),
			Vector3(span, cut, .16), yaw)
		_architecture(high, ROOM_PLASTER, Vector3(center.x, (height + cut) * .5, center.y),
			Vector3(span, height - cut, .16), yaw)
		for rail_height in [.09, cut]:
			_architecture(parent, ROOM_COPING, Vector3(center.x, rail_height, center.y),
				Vector3(span + .03, .090, .22), yaw, false)


func _architecture(parent: Node3D, asset: PackedScene, center: Vector3, size: Vector3,
		yaw := 0.0, solid := true) -> void:
	if not solid:
		_place_model(parent, asset, center, size, yaw)
		return
	# Preserve collision dimensions around bevelled modules.
	var body := StaticBody3D.new()
	body.collision_layer = ROOM_WALL_LAYER
	body.collision_mask = 0
	parent.add_child(body)
	body.position = center
	body.rotation.y = yaw
	_place_model(body, asset, Vector3.ZERO, size)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)


func clip_eye(from: Vector3, target: Vector3) -> Vector3:
	if from.is_equal_approx(target):
		return target
	var ray := PhysicsRayQueryParameters3D.create(from, target, ROOM_WALL_LAYER)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	return target if hit.is_empty() else hit.position + hit.normal * 0.10


func _ale_table(parent: Node3D, center: Vector3, seats: Array) -> void:
	_place_model(parent, load(TAVERN_TABLE) as PackedScene, center, Vector3(1.02, 0.82, 1.02))
	for seat in seats:
		_place_model(parent, load(TAVERN_STOOL) as PackedScene, Vector3(seat[0], 0, seat[1]), Vector3(0.46, 0.42, 0.46))
	_place_model(parent, load(TAVERN_TANKARD) as PackedScene, center + Vector3(0.06, 0.81, -0.10),
		Vector3(0.15, 0.18, 0.13))


func _place_model(parent: Node3D, asset: PackedScene, at: Vector3, size: Vector3, yaw := 0.0) -> Node3D:
	var model: Node3D = asset.instantiate()
	model.position = at
	model.scale = size
	model.rotation.y = yaw
	parent.add_child(model)
	return model


func set_surface_weather(wetness: float, wind: float, time: float) -> void:
	var shade := lerpf(1.0, 0.7, wetness)
	for material in paving_materials:
		material.albedo_color = Color(shade, shade, shade)
		material.roughness = lerpf(0.92, 0.35, wetness)
	for tree in wind_trees:
		tree.rotation.z = sin(time * 1.9 + tree.position.x * 0.43) * wind * 0.04
	for sign in wind_signs:
		sign.rotation.z = sin(time * 2.7 + sign.global_position.x * 0.37) * wind * 0.055


func weather_paving_clear(point: Vector2) -> bool:
	return _paving_clear(point, Vector2(0.85, 0.85))


func weather_eaves() -> Array[Vector3]:
	var eaves: Array[Vector3] = []
	for id: String in rooms:
		var anchor: Node3D = rooms[id].anchor
		var height := 3.55 if id == "tavern" else float(EXTERIORS[id][2]) * 0.58
		var width := float(buildings[id][0])
		for side: float in [-0.42, 0.42]:
			eaves.append(anchor.to_global(Vector3(width * side, height, -0.58)))
		if eaves.size() >= 20:
			break
	return eaves


func interior_at(position: Vector3, front := -0.40) -> String:
	for id: String in rooms:
		var local: Vector3 = rooms[id].anchor.to_local(position)
		var half_width: float = float(buildings[id][0]) * 0.5
		var depth: float = buildings[id][1]
		if absf(local.x) < half_width and local.z < front and local.z > -0.63 - depth:
			return id
	return ""


func show_room_at(hero: Vector3, first_person := false) -> String:
	var entered := interior_at(hero)
	if not entered.is_empty() and not _prepare_room(entered):
		entered = ""
	if entered != active_room:
		if rooms.has(active_room):
			rooms[active_room].inside.hide()
			rooms[active_room].outside.show()
		if rooms.has(entered):
			rooms[entered].outside.hide()
			rooms[entered].inside.show()
		active_room = entered
	if rooms.has(active_room):
		rooms[active_room].enclosure.visible = first_person
		var interior: Node3D = rooms[active_room].inside
		if interior.has_meta("partition_upper"):
			var high: Node3D = interior.get_meta("partition_upper")
			high.visible = first_person
	tavern_ground_visible = active_room == "tavern" and hero.y < TAVERN_UPPER - 0.38
	if tavern_ground_lights != null:
		tavern_ground_lights.visible = tavern_ground_visible
	if tavern_upstairs != null:
		tavern_upstairs.visible = active_room == "tavern" and (first_person or not tavern_ground_visible)
		tavern_upper_walls.visible = active_room == "tavern" and first_person
	return active_room


func tavern_seat(seat: Array) -> Vector3:
	return rooms.tavern.anchor.to_global(Vector3(seat[0], 0, seat[1]))


func tavern_guest(index: int) -> Dictionary:
	var guest_places := TAVERN_TABLES.size() * STOOLS_PER_TABLE
	if index < guest_places:
		var table: Array = TAVERN_TABLES[index / STOOLS_PER_TABLE]
		return {"position": tavern_seat(_guest_stools(table)[index % STOOLS_PER_TABLE]),
			"facing": tavern_seat(table), "seated": true}
	if index < guest_places + BAR_STOOLS.size():
		var counter: Array = BAR_STOOLS[index - guest_places]
		return {"position": tavern_seat(counter), "facing": tavern_seat([5.47, counter[1]]), "seated": true}
	var standing := index - guest_places - BAR_STOOLS.size()
	var spot := tavern_seat([-4.80 + 1.29 * float(standing % 5), -7.90 + 1.23 * (standing / 5)])
	return {"position": spot, "facing": tavern_seat([1.29, -3.21]), "seated": false}


static func tavern_table_slots(count: int, occupied: Dictionary, first: int, previous: int,
		partner: int) -> Array[int]:
	var best: Array[int] = []
	var best_score := -1
	for offset in TAVERN_TABLES.size():
		var table := posmod(first + offset, TAVERN_TABLES.size())
		var open: Array[int] = []
		for stool in STOOLS_PER_TABLE:
			var slot := table * STOOLS_PER_TABLE + posmod(first + stool, STOOLS_PER_TABLE)
			if not occupied.has(slot):
				open.append(slot)
		if open.size() < count:
			continue
		var score := STOOLS_PER_TABLE - open.size()
		if partner >= 0 and table == partner / STOOLS_PER_TABLE:
			score += STOOLS_PER_TABLE
		if open.has(previous):
			open.erase(previous)
			open.append(previous)
			if open.size() == 1:
				score -= STOOLS_PER_TABLE * 2
		if best.is_empty() or score > best_score:
			best = open.slice(0, count)
			best_score = score
	return best


func _guest_stools(table: Array) -> Array:
	return [[table[0], table[1] + .69], [table[0], table[1] - .69],
		[table[0] - .77, table[1]], [table[0] + .77, table[1]]]


func room_focus(id: String) -> Vector3:
	return rooms[id].anchor.to_global(Vector3(0, 0.38, -0.63 - float(buildings[id][1]) * 0.5))


func room_path(room: String, from: Vector3, to: Vector3) -> PackedVector3Array:
	var route := PackedVector3Array([from])
	if not rooms.has(room):
		route.append(to)
		return route
	var anchor: Node3D = rooms[room].anchor
	var start := anchor.to_local(from)
	var finish := anchor.to_local(to)
	var divider := -0.63 - float(buildings[room][1]) + 2.98
	if start.z > -0.63 and finish.z < -0.63:
		route.append(anchor.to_global(Vector3(0.0, 0.0, -0.88)))
	if room not in ["tavern", "ferry", "quarry_office"] and (start.z > divider) != (finish.z > divider):
		var direction := 1.0 if start.z > divider else -1.0
		route.append(anchor.to_global(Vector3(0.0, 0.0, divider + .40 * direction)))
		route.append(anchor.to_global(Vector3(0.0, 0.0, divider - .40 * direction)))
	route.append(to)
	return route


func npc_position(room: String, actor: String) -> Vector3:
	var station: Vector3 = NPC_INTERIOR_POSTS.get(room, Vector3(0, 0, -2.39))
	if room == "tavern" and actor == "guard":
		station = Vector3(0.20, 0, -3.59)
	if room == "town_hall" and actor == "guard":
		station = Vector3(0.99, 0, -1.16)
	return rooms[room].anchor.to_global(station)


func room_is_open(room: String) -> bool:
	return tavern_ground_visible if room == "tavern" else active_room == room


func _prop(spot: Vector3, yaw := 0.0) -> Node3D:
	var prop := Node3D.new()
	add_child(prop)
	prop.position = spot
	prop.rotation.y = yaw
	return prop
