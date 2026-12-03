extends Node3D

const ClothWind := preload("res://cloth_wind.gd")

const MOUNTAIN := preload("res://assets/environment/cliff.glb")
const GROUND := preload("res://assets/environment/ground.gdshader")
const WIND := preload("res://assets/environment/vegetation_wind.gdshader")
const LAND_SURFACES := preload("res://assets/environment/surfaces-land.png")
const PACKED_EARTH := preload("res://assets/environment/packed-earth.webp")
const SAND_GRAIN := preload("res://assets/environment/sand-grain.webp")
const BRIDGE := preload("res://assets/environment/bridge.glb")
const MEADOW := preload("res://assets/environment/painted-meadow.webp")
const FOREST_FLOOR := preload("res://assets/environment/painted-forest.webp")
const QUARRY_STONE := preload("res://assets/environment/painted-quarry.webp")
const SHORE_SAND := preload("res://assets/environment/painted-shore.webp")
const WATER := preload("res://assets/environment/water.gdshader")
const WATER_GRAIN := preload("res://assets/environment/water-grain.png")
const COAST_MODELS := {
	"salt-pier": preload("res://assets/environment/salt-pier.glb"),
	"salt-harbor-office": preload("res://assets/environment/salt-harbor-office.glb"),
	"salt-warehouse": preload("res://assets/environment/salt-warehouse.glb"),
	"salt-beacon": preload("res://assets/environment/salt-beacon.glb"),
	"salt-cog": preload("res://assets/environment/salt-cog.glb"),
	"salt-skiff": preload("res://assets/environment/salt-skiff.glb"),
}
const LANDMARKS := {
	"watch-post": preload("res://assets/environment/watch-post.glb"),
	"watch-oak": preload("res://assets/village/tree.glb"),
	"orchard-tree": preload("res://assets/environment/oak.glb"),
	"birch": preload("res://assets/environment/birch.glb"),
	"charcoal-kiln": preload("res://assets/environment/charcoal-kiln.glb"),
	"cold-kiln": preload("res://assets/environment/cold-kiln.glb"),
	"camp-tent": preload("res://assets/environment/camp-tent.glb"),
	"cairn": preload("res://assets/environment/cairn.glb"),
	"signal-tower": preload("res://assets/environment/signal-tower.glb"),
	"quarry-cart": preload("res://assets/village/quarry-cart.glb"),
	"trail-sign": preload("res://assets/environment/trail-sign.glb"),
	"burrow": preload("res://assets/environment/burrow.glb"),
	"rock": preload("res://assets/environment/rock.glb"),
}
const TUFTS := [
	preload("res://assets/environment/grass.glb"),
	preload("res://assets/environment/wildflowers.glb"),
]
const PROPS := {
	"idol": preload("res://assets/environment/idol.glb"),
	"bush": preload("res://assets/environment/hawthorn.glb"),
	"twig": preload("res://assets/environment/branch.glb"),
	"rock": preload("res://assets/environment/rock.glb"),
	"tree": preload("res://assets/environment/oak.glb"),
	"pine": preload("res://assets/environment/pine.glb"),
}


static var vessel_material: ShaderMaterial
var ground_material: ShaderMaterial

func build(layout: Dictionary) -> void:
	_ground(layout)
	if layout.has("coast"):
		_sea(layout.coast.line)
		_coast_models(layout.coast.models)
	if layout.has("lake"):
		_lake(layout.lake)
	for peak in layout.get("mountains", []):
		var model: Node3D = MOUNTAIN.instantiate()
		add_child(model)
		model.position = Vector3(peak[0], -0.048, peak[1])
		model.scale = Vector3(peak[2], peak[3], peak[2])
		model.rotation.y = float(peak[0]) * 0.42
	_river(layout.river, layout.river_radius)
	for spot in layout.bridges:
		_bridge(spot, layout.river_radius * 2.0 + 1.20, layout.bridge_width)
	_scenery(layout.scenery)
	_landmarks(layout.get("landmarks", []))
	_ground_cover(layout)


func set_wetness(value: float) -> void:
	if ground_material != null:
		ground_material.set_shader_parameter("wetness", value)


func set_wind(value: float, motion := 1.0) -> void:
	RenderingServer.global_shader_parameter_set("weather_wind", value)
	RenderingServer.global_shader_parameter_set("cloth_motion", motion)


static func _coast_x(z: float, shore: Array) -> float:
	if shore.is_empty():
		return -1000.0
	for index in range(shore.size() - 1):
		var a: Array = shore[index]
		var b: Array = shore[index + 1]
		if z <= float(b[1]):
			return lerpf(a[0], b[0], maxf(0.0, z - float(a[1])) / (float(b[1]) - float(a[1])))
	return shore[-1][0]


func _sea(shore: Array) -> void:
	var coastline := [[shore[0][0], -205.0]] + shore + [[shore[-1][0], 205.0]]
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var depths := [0.0, 0.55, 2.25, 6.0, 16.0, 45.0, 220.0]
	for row in range(coastline.size() - 1):
		for band in range(depths.size() - 1):
			var start := Vector2i(row, band)
			for offset: Vector2i in [Vector2i.ZERO, Vector2i.DOWN, Vector2i.RIGHT,
					Vector2i.DOWN, Vector2i.ONE, Vector2i.RIGHT]:
				var cell := start + offset
				var edge: Array = coastline[cell.x]
				var depth: float = depths[cell.y]
				surface.set_normal(Vector3.UP)
				surface.set_uv(Vector2(edge[1], depth))
				surface.add_vertex(Vector3(float(edge[0]) - depth, -0.046, edge[1]))
	var material := ShaderMaterial.new()
	material.shader = WATER
	material.set_shader_parameter("grain", WATER_GRAIN)
	material.set_shader_parameter("sea", true)
	material.set_shader_parameter("river", false)
	material.set_shader_parameter("flow_velocity", 0.18)
	material.set_shader_parameter("deep_water", Color("#245267"))
	material.set_shader_parameter("shallow_water", Color("#559891"))
	material.set_shader_parameter("shore_foam", Color("#bfd8c7"))
	var instance := _add_mesh(surface.commit(), Color.WHITE)
	instance.name = "GreatSea"
	instance.material_override = material


func _coast_models(models: Array) -> void:
	for item: Array in models:
		var model: Node3D = COAST_MODELS[item[0]].instantiate()
		add_child(model)
		model.position = Vector3(item[1], 0.0, item[2])
		model.rotation.y = item[3]
		if item[0] == "salt-beacon":
			var beacon := OmniLight3D.new()
			model.add_child(beacon)
			beacon.position.y = 3.70
			beacon.light_color = Color("#ffd28e")
			beacon.light_energy = 1.35
			beacon.omni_range = 8.0


static func _lake_radius(radius: float, angle: float) -> float:
	return radius * (0.95 + 0.047 * cos(3.0 * angle) + 0.029 * sin(5.0 * angle))


func _lake(spec: Array) -> void:
	var center := Vector3(spec[0], 0.008, spec[1])
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var radii := [0.0, 0.55, 0.84, 0.94, 1.0]
	for index in range(56):
		var a := TAU * index / 56.0
		var b := TAU * (index + 1) / 56.0
		for lane in range(radii.size() - 1):
			var outer := lane + 1
			for corner: Vector2 in [Vector2(a, lane), Vector2(a, outer), Vector2(b, outer),
					Vector2(a, lane), Vector2(b, outer), Vector2(b, lane)]:
				var angle := corner.x
				var edge: float = radii[int(corner.y)]
				var radius: float = _lake_radius(spec[2], angle) * edge
				surface.set_normal(Vector3.UP)
				surface.set_uv(Vector2(angle / TAU, edge))
				surface.add_vertex(center + Vector3(cos(angle) * radius, -0.012 * pow(edge, 6), sin(angle) * radius * 0.88))
	_add_water(surface.commit(), false)


func _river(line: Array, radius: float) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var nodes: Array[Vector3] = []
	var uvs: Array[Vector2] = []
	var distance := 0.0
	var bands := [-1.0, -0.92, -0.70, 0.0, 0.70, 0.92, 1.0]
	for index in range(line.size()):
		var point := Vector2(line[index][0], line[index][1])
		var prev := Vector2(line[maxi(index - 1, 0)][0], line[maxi(index - 1, 0)][1])
		var next := Vector2(line[mini(index + 1, line.size() - 1)][0], line[mini(index + 1, line.size() - 1)][1])
		distance += point.distance_to(prev)
		var along := (next - point).normalized() + (point - prev).normalized()
		var across := along.normalized().orthogonal()
		for band: float in bands:
			var width := radius + 0.10 + 0.092 * sin(distance * 1.52 + signf(band) * 1.91)
			var at := point + across * width * band
			nodes.append(Vector3(at.x, 0.008 - 0.012 * pow(absf(band), 6), at.y))
			uvs.append(Vector2(distance, absf(band)))
	var stride := bands.size()
	for index in range(line.size() - 1):
		for lane in range(stride - 1):
			var first := index * stride + lane
			for corner: int in [first, first + 1, first + stride, first + 1, first + stride + 1, first + stride]:
				surface.set_normal(Vector3.UP)
				surface.set_uv(uvs[corner])
				surface.add_vertex(nodes[corner])
	_add_water(surface.commit(), true)


func _add_water(mesh: Mesh, river: bool) -> void:
	var material := ShaderMaterial.new()
	material.shader = WATER
	material.set_shader_parameter("grain", WATER_GRAIN)
	material.set_shader_parameter("river", river)
	material.set_shader_parameter("flow_velocity", 0.21 if river else 0.046)
	var instance := _add_mesh(mesh, Color.WHITE)
	instance.material_override = material


static func _still_water() -> ShaderMaterial:
	if vessel_material == null:
		vessel_material = ShaderMaterial.new()
		vessel_material.shader = WATER
		vessel_material.set_shader_parameter("grain", WATER_GRAIN)
		vessel_material.set_shader_parameter("river", false)
		vessel_material.set_shader_parameter("vessel", true)
		vessel_material.set_shader_parameter("flow_velocity", 0.065)
		vessel_material.set_shader_parameter("deep_water", Color("#287586"))
		vessel_material.set_shader_parameter("shallow_water", Color("#599d9d"))
		vessel_material.set_shader_parameter("shore_foam", Color("#a8d3ca"))
	return vessel_material


static func add_well_water(parent: Node3D, at: Vector3, radii: Vector2) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for index in range(40):
		var a := TAU * index / 40.0
		var b := TAU * (index + 1) / 40.0
		for point: Vector2 in [Vector2.ZERO, Vector2(cos(a), sin(a)), Vector2(cos(b), sin(b))]:
			surface.set_normal(Vector3.UP)
			surface.set_uv(point * 0.5 + Vector2(0.5, 0.5))
			surface.add_vertex(Vector3(point.x * radii.x, 0, point.y * radii.y))
	var water := MeshInstance3D.new()
	water.name = "WellWater"
	water.mesh = surface.commit()
	water.material_override = _still_water()
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(water)
	water.position = at


static func animate_bucket_water(room: Node3D) -> void:
	for instance: MeshInstance3D in room.find_children("*", "MeshInstance3D", true, false):
		for index in range(instance.mesh.get_surface_count()):
			var material := instance.mesh.surface_get_material(index)
			if material != null and material.resource_name == "bucket_water":
				instance.set_surface_override_material(index, _still_water())


static func cover_ground(instance: MeshInstance3D) -> void:
	instance.material_override.albedo_texture = MEADOW
	instance.material_override.albedo_color = Color(0.91, 0.91, 0.87)
	instance.material_override.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC


static func ground_base(opening: Array) -> Mesh:
	var outline := Rect2(-200, -200, 400, 400)
	var sections := [outline]
	if opening.size() == 4:
		var x0 := float(opening[0])
		var z0 := float(opening[1])
		var x1 := float(opening[2])
		var z1 := float(opening[3])
		sections = [Rect2(-200, -200, 400, z0 + 200), Rect2(-200, z1, 400, 200 - z1),
			Rect2(-200, z0, x0 + 200, z1 - z0), Rect2(x1, z0, 200 - x1, z1 - z0)]
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for rect: Rect2 in sections:
		for point: Vector2 in [rect.position, Vector2(rect.end.x, rect.position.y), Vector2(rect.position.x, rect.end.y),
				Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]:
			surface.set_normal(Vector3.UP)
			surface.set_uv(point * 0.43)
			surface.add_vertex(Vector3(point.x, -0.060, point.y))
	return surface.commit()


func _ground(layout: Dictionary) -> void:
	var bounds: Array = layout.bounds
	var groves: Array = layout.groves
	var cellar_opening: Array = layout.get("cellar_opening", [])
	var shore: Array = layout.get("coast", {}).get("line", [])
	var noise := FastNoiseLite.new()
	noise.seed = 7219
	noise.frequency = 0.26
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var left: int = int(bounds[0])
	var top: int = int(bounds[1])
	var right: int = int(bounds[2])
	var bottom: int = int(bounds[3])
	var row_width := right - left + 1
	var shores := PackedFloat32Array()
	var biomes := PackedVector2Array()
	for y in range(top, bottom + 1):
		shores.append(_coast_x(y, shore))
		for x in range(left, right + 1):
			var canopy := 0.0
			for grove in groves:
				var distance := Vector2((x - grove[0]) / grove[2], (y - grove[1]) / grove[3]).length()
				canopy += 1.0 - smoothstep(0.33, 1.05, distance)
			var scree := 0.0
			var variation := noise.get_noise_2d(x, y) * 0.14
			for peak in layout.get("mountains", []):
				var distance := Vector2(x - peak[0], y - peak[1]).length() / float(peak[2])
				scree = maxf(scree, 1.0 - smoothstep(0.8, 1.72, distance + variation))
			var quarry := 1.0 - smoothstep(0.75, 1.55, Vector2((x - 27.3) / 6.0, (y - 18.0) / 7.0).length())
			scree = maxf(scree, quarry)
			biomes.append(Vector2(clampf(canopy * 0.72, 0.0, 1.0), clampf(scree, 0.0, 1.0)))
	var offsets := [Vector2i.ZERO, Vector2i.RIGHT, Vector2i.DOWN,
		Vector2i.RIGHT, Vector2i.ONE, Vector2i.DOWN]
	var cut := Rect2i()
	if cellar_opening.size() == 4:
		cut = Rect2i(cellar_opening[0], cellar_opening[1],
			cellar_opening[2] - cellar_opening[0], cellar_opening[3] - cellar_opening[1])
	for y in range(top, bottom):
		for x in range(left, right):
			if cut.has_point(Vector2i(x, y)) or x + 1 <= minf(shores[y - top], shores[y + 1 - top]):
				continue
			for offset: Vector2i in offsets:
				var row := y + offset.y - top
				var column := x + offset.x - left
				surface.set_normal(Vector3.UP)
				surface.set_uv2(biomes[row * row_width + column])
				var world_x := maxf(x + offset.x, shores[row])
				surface.set_uv(Vector2(world_x, y + offset.y) * 0.43)
				surface.add_vertex(Vector3(world_x, -0.025, y + offset.y))
	var mesh := _add_mesh(surface.commit(), Color.WHITE)
	var material := ShaderMaterial.new()
	material.shader = GROUND
	material.set_shader_parameter("meadow", MEADOW)
	material.set_shader_parameter("forest_floor", FOREST_FLOOR)
	material.set_shader_parameter("quarry_stone", QUARRY_STONE)
	material.set_shader_parameter("shore_sand", SHORE_SAND)
	material.set_shader_parameter("land", LAND_SURFACES)
	material.set_shader_parameter("packed_earth", PACKED_EARTH)
	material.set_shader_parameter("sand_grain", SAND_GRAIN)
	material.set_shader_parameter("transitions", _transition_texture(layout, Rect2i(left, top, right - left, bottom - top)))
	material.set_shader_parameter("map_rect", Vector4(left, top, right - left, bottom - top))
	mesh.material_override = material
	ground_material = material


func _transition_texture(layout: Dictionary, area: Rect2i) -> ImageTexture:
	const SAMPLES := 8
	var image := Image.create_empty(area.size.x * SAMPLES, area.size.y * SAMPLES, false, Image.FORMAT_RGB8)
	var noise := FastNoiseLite.new()
	noise.seed = 7321
	noise.frequency = 1.75
	for road: Array in layout.roads:
		_paint_line(image, area, SAMPLES, road, 1.68, true, noise)
	_paint_line(image, area, SAMPLES, layout.river, layout.river_radius + 1.45, false, noise)
	var shore: Array = layout.get("coast", {}).get("line", [])
	if not shore.is_empty():
		_paint_line(image, area, SAMPLES, shore, 2.9, false, noise)
	var lake: Array = layout.get("lake", [])
	if not lake.is_empty():
		var center := Vector2(lake[0], lake[1])
		var reach := float(lake[2]) * 1.04 + 1.65
		var window := Rect2(center - Vector2.ONE * reach, Vector2.ONE * reach * 2.0)
		var region := _texture_region(window, image, area.position, SAMPLES)
		for y in range(region.position.y, region.end.y):
			for x in range(region.position.x, region.end.x):
				var at := Vector2(area.position) + (Vector2(x, y) + Vector2(0.5, 0.5)) / SAMPLES
				var radial := (at - center) / Vector2(1.0, 0.88)
				var distance := radial.length() - _lake_radius(lake[2], radial.angle())
				_paint_bank(image, x, y, distance + noise.get_noise_2d(at.x, at.y) * 0.32)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _paint_line(image: Image, area: Rect2i, samples: int, line: Array, reach: float,
		road: bool, noise: FastNoiseLite) -> void:
	for index in range(line.size() - 1):
		var a := Vector2(line[index][0], line[index][1])
		var b := Vector2(line[index + 1][0], line[index + 1][1])
		var window := Rect2(a, Vector2.ZERO).expand(b).grow(reach)
		var region := _texture_region(window, image, area.position, samples)
		for y in range(region.position.y, region.end.y):
			for x in range(region.position.x, region.end.x):
				var at := Vector2(area.position) + (Vector2(x, y) + Vector2(0.5, 0.5)) / samples
				var distance := at.distance_to(Geometry2D.get_closest_point_to_segment(at, a, b))
				distance += noise.get_noise_2d(at.x, at.y) * 0.32
				if road:
					var color := image.get_pixel(x, y)
					color.r = maxf(color.r, 1.0 - smoothstep(0.75, 1.46, distance))
					image.set_pixel(x, y, color)
				else:
					_paint_bank(image, x, y, distance - reach + 1.35)


static func _texture_region(window: Rect2, image: Image, origin: Vector2i, samples: int) -> Rect2i:
	var start := Vector2i(((window.position - Vector2(origin)) * samples).floor())
	var end := Vector2i(((window.end - Vector2(origin)) * samples).ceil())
	return Rect2i(start, end - start).intersection(Rect2i(Vector2i.ZERO, image.get_size()))


static func _paint_bank(image: Image, x: int, y: int, distance: float) -> void:
	var color := image.get_pixel(x, y)
	color.g = maxf(color.g, 1.0 - smoothstep(0.06, 1.37, distance))
	color.b = maxf(color.b, 1.0 - smoothstep(-0.22, 0.49, distance))
	image.set_pixel(x, y, color)


func _ground_cover(layout: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1127
	var grass: Array[Transform3D] = []
	var flowers: Array[Transform3D] = []
	var bounds: Array = layout.get("town_clearing", [-14, -14, 15, 11])
	var town := Rect2(bounds[0], bounds[1], bounds[2] - bounds[0], bounds[3] - bounds[1])
	var shore: Array = layout.get("coast", {}).get("line", [])
	var footprints: Array = layout.get("scenery_footprints", layout.get("town_building_footprints", []))
	for sample in range(3200):
		var spot := Vector2(rng.randf_range(layout.bounds[0], layout.bounds[2]),
			rng.randf_range(layout.bounds[1], layout.bounds[3]))
		if (town.has_point(spot) or spot.x < _coast_x(spot.y, shore) + 2.0
				or spot.distance_squared_to(Vector2(66, 0)) < 4.23 * 4.23
				or _on_path(spot, layout)):
			continue
		var basis := Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled_local(Vector3.ONE * rng.randf_range(0.72, 1.39))
		if _overlaps_building(spot, footprints):
			continue
		var at := Transform3D(basis, Vector3(spot.x, -0.024, spot.y))
		if sample % 17 == 0:
			flowers.append(at)
		else:
			grass.append(at)
	batch_scene(self, TUFTS[0], grass, false, 1.6, null, 20.0)
	batch_scene(self, TUFTS[1], flowers, false, 1.6, null, 20.0)


static func _overlaps_building(point: Vector2, footprints: Array) -> bool:
	for box: Array in footprints:
		var local := (point - Vector2(box[0], box[1])).rotated(box[5])
		var clearance := Vector2(maxf(0.0, absf(local.x) - box[2]),
			maxf(0.0, maxf(box[3] - local.y, local.y - box[4])))
		if clearance.length_squared() < 0.45 * 0.45:
			return true
	return false


func _on_path(point: Vector2, layout: Dictionary) -> bool:
	for item: Array in layout.get("coast", {}).get("models", []):
		if point.distance_to(Vector2(item[1], item[2])) < (3.6 if item[0] == "salt-warehouse" else 2.1):
			return true
	for footprint: Array in [layout.get("dungeon_lodge", []), layout.get("cellar_entrance", []),
			layout.get("fortress_walls", [])]:
		if footprint.is_empty() or absf(point.x - float(footprint[0])) > float(footprint[2]):
			continue
		var offset := point.y - float(footprint[1])
		if offset >= float(footprint[3]) and offset <= float(footprint[4]):
			return true
	var lake: Array = layout.get("lake", [])
	if not lake.is_empty():
		var radial := (point - Vector2(lake[0], lake[1])) / Vector2(1.0, 0.88)
		if radial.length() <= _lake_radius(lake[2], radial.angle()) + 0.30:
			return true
	for area in [layout.get("guild", [])] + layout.get("mountains", []):
		if area.size() >= 3 and point.distance_to(Vector2(area[0], area[1])) <= float(area[2]) + 0.16:
			return true
	for landmark: Array in layout.get("landmarks", []):
		if point.distance_to(Vector2(landmark[1], landmark[2])) < float(landmark[4]) + 0.12:
			return true
	for line: Array in [layout.river] + layout.roads:
		var buffer: float = layout.river_radius + 0.30 if line == layout.river else 1.03
		for i in range(line.size() - 1):
			var a := Vector2(line[i][0], line[i][1])
			var b := Vector2(line[i + 1][0], line[i + 1][1])
			if point.distance_to(Geometry2D.get_closest_point_to_segment(point, a, b)) < buffer:
				return true
	return false


func _landmarks(placements: Array) -> void:
	for item: Array in placements:
		var kind: String = item[0]
		var model: Node3D = LANDMARKS[kind].instantiate()
		add_child(model)
		model.position = Vector3(item[1], -0.026, item[2])
		model.rotation.y = item[3]
		if kind in ["camp-tent", "watch-post", "signal-tower"]:
			ClothWind.canopy(model)
		match kind:
			"watch-oak":
				model.scale = Vector3(4.15, 5.30, 3.94)
			"orchard-tree":
				model.scale = Vector3(0.86, 0.75, 0.86)
			"quarry-cart":
				model.scale = Vector3(1.18, 0.86, 1.40)
			"rock":
				model.scale *= 0.63


func _bridge(spot: Array, length: float, width: float) -> void:
	var model: Node3D = BRIDGE.instantiate()
	add_child(model)
	model.position = Vector3(spot[0], 0, spot[1])
	model.scale = Vector3(length / 3.96, 1, width / 3.20)


func _scenery(features: Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 6721
	var placements := {}
	for kind in PROPS:
		var group: Array[Transform3D] = []
		placements[kind] = group
	for feature in features:
		var spot := Vector3(feature[0], -0.025, feature[1])
		var radius: float = feature[2]
		var kind: String = feature[3]
		if kind == "tree" and spot.x > 19 and rng.randf() < 0.48:
			kind = "pine"
		var size := Vector3.ONE
		match kind:
			"tree", "pine":
				var crown := 0.68 + radius
				size = Vector3(crown, crown * rng.randf_range(0.86, 1.18), crown)
			"rock":
				size = Vector3(radius, radius * rng.randf_range(0.80, 1.23), radius)
			"bush":
				size *= radius / 0.66
			"twig":
				size *= rng.randf_range(0.88, 1.26)
		var basis := Basis(Vector3.UP, rng.randf_range(0, TAU)).scaled_local(size)
		placements[kind].append(Transform3D(basis, spot))
	for kind in PROPS:
		batch_scene(self, PROPS[kind], placements[kind], true, 0.6 if kind in ["tree", "pine"] else 0.0, null, 24.0)


static func batch_scene(parent: Node3D, scene: PackedScene, transforms: Array[Transform3D],
		shadows := true, bend := 0.0, finish: Material = null, cell_size := 0.0) -> void:
	if transforms.is_empty():
		return
	var sample := scene.instantiate()
	var model: MeshInstance3D = sample.get_child(0)
	var mesh := _wind_mesh(model.mesh, bend) if bend > 0.0 else model.mesh
	var cells := {}
	for placement in transforms:
		var cell := Vector2i.ZERO
		if cell_size > 0.0:
			cell = Vector2i(floori(placement.origin.x / cell_size), floori(placement.origin.z / cell_size))
		if not cells.has(cell):
			cells[cell] = []
		cells[cell].append(placement * model.transform)
	sample.free()
	for placements: Array in cells.values():
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = mesh
		batch.instance_count = placements.size()
		for index in range(placements.size()):
			batch.set_instance_transform(index, placements[index])
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = batch
		if finish != null:
			instance.material_override = finish
		if not shadows:
			instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(instance)


static func _wind_mesh(source: Mesh, bend: float) -> Mesh:
	var mesh := source.duplicate() as Mesh
	for surface in range(mesh.get_surface_count()):
		var base := source.surface_get_material(surface) as StandardMaterial3D
		if base == null:
			continue
		var sway := ShaderMaterial.new()
		sway.shader = WIND
		sway.set_shader_parameter("painted_texture", base.albedo_texture)
		sway.set_shader_parameter("painted_color", base.albedo_color)
		sway.set_shader_parameter("roughness", base.roughness)
		sway.set_shader_parameter("bend", bend)
		mesh.surface_set_material(surface, sway)
	return mesh


func _add_mesh(mesh: Mesh, color: Color) -> MeshInstance3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
	return instance
