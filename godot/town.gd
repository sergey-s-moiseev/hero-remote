extends Node3D

const Terrain := preload("res://terrain_view.gd")
const InteriorLighting := preload("res://interior_lighting.gd")
const PAVING_GRAIN := preload("res://assets/environment/paving-grain.png")
const CREAM := Color("#e8c696")
const WOOD := Color("#805134")
const DARK_WOOD := Color("#563724")
const STONE := Color("#b8aaa0")
const TEAL := Color("#376e74")
const SIGN_FONT := preload("res://assets/sign-serif-bold.ttf")
const SIGN_BRASS := Color("#a77d43")
const SIGN_INK := Color("#ffdb98")
const TAVERN_UPPER := 2.35
const HERO_TAVERN_SEAT := [0.95, -1.82]
const PARTY_TAVERN_SEATS := [[2.78, -3.26], [2.78, -4.70]]
const TAVERN_WALL := preload("res://assets/tavern/taproom-module.glb")
const TAVERN_EXTERIOR := preload("res://assets/tavern/tavern-exterior.glb")
const TAVERN_COUNTER := preload("res://assets/tavern/bar-counter.glb")
const TAVERN_TABLE := preload("res://assets/tavern/round-table.glb")
const TAVERN_STOOL := preload("res://assets/tavern/stool.glb")
const TAVERN_TANKARD := preload("res://assets/tavern/tankard.glb")
const TAVERN_HEARTH := preload("res://assets/tavern/hearth.glb")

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
const WELL := preload("res://assets/village/well.glb")
const STALL := preload("res://assets/village/stall.glb")
const BENCH := preload("res://assets/village/bench.glb")
const TREE := preload("res://assets/village/tree.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const FERRY_SHELTER := preload("res://assets/village/ferry-shelter.glb")
const QUARRY_CART := preload("res://assets/village/quarry-cart.glb")

const INTERIOR_LANTERN := preload("res://assets/interiors/lantern.glb")
const TAVERN_BEDROOM := preload("res://assets/interiors/tavern_upper.glb")
const INTERIORS := {
	"tavern": preload("res://assets/interiors/tavern.glb"),
	"town_hall": preload("res://assets/interiors/town_hall.glb"),
	"temple": preload("res://assets/interiors/temple.glb"),
	"house_1": preload("res://assets/interiors/house_1.glb"),
	"house_2": preload("res://assets/interiors/house_2.glb"),
	"house_3": preload("res://assets/interiors/house_3.glb"),
	"house_4": preload("res://assets/interiors/house_4.glb"),
	"smithy": preload("res://assets/interiors/smithy.glb"),
	"hospital": preload("res://assets/interiors/hospital.glb"),
	"ferry": preload("res://assets/interiors/ferry.glb"),
	"quarry_office": preload("res://assets/interiors/quarry_office.glb"),
}
const NPC_INTERIOR_POSTS := {
	"tavern": Vector3(1.31, 0, -3.73),
	"town_hall": Vector3(1.55, 0, -3.17),
	"temple": Vector3(0.9, 0, -2.86),
	"smithy": Vector3(1.26, 0, -2.78),
	"ferry": Vector3(0.76, 0, -2.67),
	"quarry_office": Vector3(0.80, 0, -2.70),
	"hospital": Vector3(1.09, 0, -2.55),
}

var rooms := {}
var active_room := ""
var tavern_upstairs: Node3D
var tavern_ground_lights: Node3D
var tavern_ground_visible := false
var points: Dictionary
var buildings: Dictionary
var lantern_glass := StandardMaterial3D.new()
var lantern_lights: Array[OmniLight3D] = []
var night_glow := 0.0


func build(places: Dictionary, layout: Dictionary, labels: Dictionary) -> void:
	points = places
	buildings = layout.town_buildings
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
	_place_model(well, WELL, Vector3.ZERO, Vector3(1.94, 2.53, 1.65))
	Terrain.add_well_water(well, Vector3(-0.055, 0.55, -0.015), Vector2(0.445, 0.383))
	_lantern(well, Vector3(-0.56, 1.44, 0.12), 3.6)

	var stall := _prop(_ground(layout.town_props.stall))
	_place_model(stall, STALL, Vector3.ZERO, Vector3(2.65, 2.20, 1.55))
	_shop_sign(stall, "Аукцион", Vector3(0, 1.48, 0.77), 1.75, Color("#533739"))

	_place_model(self, BENCH, _ground(layout.town_props.bench), Vector3(1.60, 0.92, 0.62),
		layout.town_props.bench[2])
	for spot in layout.town_trees:
		var at := _ground(spot)
		var variation := 0.89 + 0.23 * fposmod(at.x * 0.395 + at.z * 0.317, 1.0)
		_place_model(self, TREE, at, Vector3(2.85, 3.75, 2.70) * variation, at.x * 0.48)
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
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.roughness = 0.92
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
	_place_model(outside, TAVERN_EXTERIOR, Vector3(-0.58, -0.025, middle + 0.39),
		Vector3(width, 6.85, depth + 0.30))
	_lantern(outside, Vector3(0.75, 1.65, front), 3.7)
	if not title.is_empty():
		_shop_sign(outside, title, Vector3(0, 2.22, front + 0.11), 2.65, Color("#55352c"))
	var inside := _build_interior(anchor, "tavern", width, depth, front)
	rooms.tavern = {"anchor": anchor, "outside": outside, "inside": inside,
		"enclosure": _interior_enclosure(inside, "tavern", width, depth, front)}


func _building(id: String, title: String) -> void:
	var width: float = buildings[id][0]
	var depth: float = buildings[id][1]
	var anchor := _prop(points[id], buildings[id][2])
	var outside := Node3D.new()
	anchor.add_child(outside)
	var front := -0.63
	var spec: Array = EXTERIORS[id]
	_place_model(outside, spec[0], Vector3(0, -0.055, front), Vector3(width * spec[1], spec[2], depth))
	var sign: Vector2 = spec[3]
	_lantern(outside, Vector3(0.78, 1.68, front - 0.08), 3.7 if sign.x > 0 else 2.8)
	if sign.x > 0 and not title.is_empty():
		var board_width := minf(width * 0.66, 2.75)
		_shop_sign(outside, title, Vector3(0, sign.x, front + sign.y), board_width, TEAL.darkened(0.37))
	if id == "town_hall":
		_box(outside, Vector3(1.34, 1.20, front - 0.30), Vector3(0.66, 0.76, 0.11), WOOD)
		for offset in [Vector2(-0.13, 0.18), Vector2(0.12, 0.14), Vector2(-0.02, -0.13)]:
			_box(outside, Vector3(1.34 + offset.x, 1.20 + offset.y, front - 0.23),
				Vector3(0.18, 0.22, 0.02), CREAM)
	var inside := _build_interior(anchor, id, width, depth, front)
	rooms[id] = {"anchor": anchor, "outside": outside, "inside": inside,
		"enclosure": _interior_enclosure(inside, id, width, depth, front)}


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
	var glass := _box(parent, at, Vector3(0.17, 0.23, 0.17), Color.WHITE)
	glass.material_override = lantern_glass
	glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for height in [-0.13, 0.13]:
		_box(parent, at + Vector3.UP * height, Vector3(0.23, 0.045, 0.23), DARK_WOOD)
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



func _interior_enclosure(inside: Node3D, id: String, width: float, depth: float, front: float) -> Node3D:
	var enclosure := Node3D.new()
	inside.add_child(enclosure)
	var is_tavern := id == "tavern"
	var height := TAVERN_UPPER + 2.45 if is_tavern else 2.85
	var middle := front - depth * 0.5
	var plaster := Color("#b19b7f")
	var ceiling := DARK_WOOD if is_tavern else WOOD
	for side in [-1.0, 1.0]:
		var x: float = side * (width * 0.5 - 0.10)
		_box(enclosure, Vector3(x, height * 0.5, middle), Vector3(0.18, height, depth), plaster)
		var bay := width * 0.5 - 0.64
		_box(enclosure, Vector3(side * (0.64 + bay * 0.5), height * 0.5, front),
			Vector3(bay, height, 0.19), plaster)
		var jamb: float = side * 0.70
		_box(enclosure, Vector3(jamb, 1.14, front), Vector3(0.14, 2.28, 0.24), DARK_WOOD)
		for z in [middle, front - depth + 0.20]:
			_box(enclosure, Vector3(x - side * 0.12, height * 0.5, z),
				Vector3(0.13, height, 0.17), WOOD)
	var lintel := 2.28
	_box(enclosure, Vector3(0, (height + lintel) * 0.5, front), Vector3(1.28, height - lintel, 0.19), plaster)
	_box(enclosure, Vector3(0, lintel, front), Vector3(1.54, 0.14, 0.24), DARK_WOOD)
	# Place the enclosure behind the existing low wall and its timber rail.
	_box(enclosure, Vector3(0, height * 0.5, front - depth + 0.02), Vector3(width, height, 0.14), plaster)
	_box(enclosure, Vector3(0, height, middle), Vector3(width, 0.18, depth + 0.16), ceiling)
	for fraction in [0.2, 0.5, 0.8]:
		_box(enclosure, Vector3(0, height - 0.14, front - depth * fraction),
			Vector3(width, 0.15, 0.20), DARK_WOOD)
	InteriorLighting.include(enclosure)
	enclosure.hide()
	return enclosure


func _build_interior(anchor: Node3D, id: String, width: float, depth: float, front: float) -> Node3D:
	var inside: Node3D = INTERIORS[id].instantiate()
	anchor.add_child(inside)
	var back := front - depth + 0.095
	if id == "tavern":
		for side in [-1.0, 1.0]:
			_place_model(inside, TAVERN_WALL, Vector3(side * width * 0.25, 0, back),
				Vector3(width * 0.5, 1.62, 0.20))
		_build_tavern(inside)
		tavern_ground_lights = Node3D.new()
		inside.add_child(tavern_ground_lights)
		_room_light(tavern_ground_lights, Vector3(-0.65, 0.66, -4.10), 4.4, 1.75)
		_interior_lamp(tavern_ground_lights, Vector3(-2.99, 1.38, back + 0.30))
		_interior_lamp(tavern_ground_lights, Vector3(2.88, 1.52, -2.74))
	elif id == "smithy":
		_room_light(inside, Vector3(-1.42, 0.87, -2.75), 3.5, 1.80)
		_interior_lamp(inside, Vector3(-2.07, 1.19, back + 0.24))
	elif id.begins_with("house_"):
		_interior_lamp(inside, Vector3(-width * 0.30, 0.61, back + 0.17))
	elif NPC_INTERIOR_POSTS.has(id):
		_interior_lamp(inside, Vector3(-width * 0.39, 1.17, back + 0.20))
	if id in ["tavern", "quarry_office"]:
		Terrain.animate_bucket_water(inside)
	InteriorLighting.include(inside)
	inside.hide()
	return inside


func _interior_lamp(room: Node3D, at: Vector3) -> void:
	_place_model(room, INTERIOR_LANTERN, at, Vector3.ONE)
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
	_place_model(parent, TAVERN_COUNTER, Vector3(1.29, 0, -3.21), Vector3(2.13, 1.11, 0.60))
	for x in [0.58, 2.05]:
		_place_model(parent, TAVERN_TANKARD, Vector3(x, 1.09, -3.19), Vector3(0.15, 0.18, 0.13))
	_ale_table(parent, Vector3(1.71, 0, -1.77),
		[[1.71, -1.07], [1.71, -2.47], HERO_TAVERN_SEAT])
	_ale_table(parent, Vector3(2.78, 0, -3.98), PARTY_TAVERN_SEATS)
	_place_model(parent, TAVERN_TANKARD, Vector3(-3.05, 0.82, -4.62), Vector3(0.15, 0.18, 0.13))
	_place_model(parent, TAVERN_HEARTH, Vector3(-0.65, 0, -4.48), Vector3(1.32, 1.47, 0.74))

	tavern_upstairs = TAVERN_BEDROOM.instantiate()
	parent.add_child(tavern_upstairs)
	tavern_upstairs.position.y = TAVERN_UPPER
	_interior_lamp(tavern_upstairs, Vector3(3.02, 1.25, -5.35))
	tavern_upstairs.hide()


func _ale_table(parent: Node3D, center: Vector3, seats: Array) -> void:
	_place_model(parent, TAVERN_TABLE, center, Vector3(1.02, 0.82, 1.02))
	for seat in seats:
		_place_model(parent, TAVERN_STOOL, Vector3(seat[0], 0, seat[1]), Vector3(0.46, 0.42, 0.46))
	_place_model(parent, TAVERN_TANKARD, center + Vector3(0.06, 0.81, -0.10),
		Vector3(0.15, 0.18, 0.13))


func _place_model(parent: Node3D, asset: PackedScene, at: Vector3, size: Vector3, yaw := 0.0) -> void:
	var model: Node3D = asset.instantiate()
	model.position = at
	model.scale = size
	model.rotation.y = yaw
	parent.add_child(model)


func interior_at(position: Vector3) -> String:
	for id: String in rooms:
		var local: Vector3 = rooms[id].anchor.to_local(position)
		var half_width: float = float(buildings[id][0]) * 0.5
		var depth: float = buildings[id][1]
		if absf(local.x) < half_width and local.z < -0.40 and local.z > -0.63 - depth:
			return id
	return ""


func show_room_at(hero: Vector3, first_person := false) -> String:
	var entered := interior_at(hero)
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
	tavern_ground_visible = active_room == "tavern" and hero.y < TAVERN_UPPER - 0.38
	if tavern_ground_lights != null:
		tavern_ground_lights.visible = tavern_ground_visible
	if tavern_upstairs != null:
		tavern_upstairs.visible = active_room == "tavern" and (first_person or not tavern_ground_visible)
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


func _mesh(parent: Node3D, shape: Mesh, center: Vector3, color: Color) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	instance.mesh = shape
	instance.material_override = material
	parent.add_child(instance)
	instance.position = center
	return instance
