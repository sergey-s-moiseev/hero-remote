extends Node3D

const GRASS := Color("#68744a")
const MOUNTAIN = preload("res://assets/terrain_mountain.glb")
const PROPS := {
	"idol": preload("res://assets/terrain_idol.glb"),
	"bush": preload("res://assets/terrain_bush.glb"),
	"twig": preload("res://assets/terrain_twig.glb"),
}


func build(layout: Dictionary) -> void:
	_ground(layout.bounds, layout.groves)
	if layout.has("lake"):
		_lake(layout.lake)
	for peak in layout.get("mountains", []):
		var model: Node3D = MOUNTAIN.instantiate()
		add_child(model)
		model.position = Vector3(peak[0], -0.048, peak[1])
		model.scale = Vector3(peak[2], peak[3], peak[2])
		model.rotation.y = float(peak[0]) * 0.42
	for road in layout.roads:
		_ribbon(road, 1.96, -0.007, Color("#9b8a5c"))
		_ribbon(road, 1.50, -0.004, Color("#b1a174"))
	_ribbon(layout.river, layout.river_radius * 2.0 + 0.50, -0.007, Color("#487c71"))
	_ribbon(layout.river, layout.river_radius * 2.0, 0.002, Color("#58978d"))
	_ribbon(layout.river, layout.river_radius * 0.90, 0.004, Color("#61a096"))
	for spot in layout.bridges:
		_bridge(spot, layout.river_radius * 2.0 + 1.20, layout.bridge_width)
	_scenery(layout.scenery)
	_ground_cover(layout)


func _lake(spec: Array) -> void:
	var center := Vector3(spec[0], 0.01, spec[1])
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bands := [0.0, 0.66, 0.89, 1.0]
	var colors := [Color("#548d8e"), Color("#6da7a0"), Color("#86ae98"), Color("#9a9d62")]
	for index in range(36):
		var a := TAU * index / 36.0
		var b := TAU * (index + 1) / 36.0
		for lane in range(bands.size() - 1):
			var outer := lane + 1
			for corner: Vector2 in [Vector2(a, lane), Vector2(a, outer), Vector2(b, outer),
					Vector2(a, lane), Vector2(b, outer), Vector2(b, lane)]:
				var angle := corner.x
				var radius: float = spec[2] * bands[int(corner.y)] * (0.91 + 0.055 * cos(3 * angle) + 0.035 * sin(5 * angle))
				surface.set_normal(Vector3.UP)
				surface.set_color(colors[int(corner.y)])
				surface.add_vertex(center + Vector3(cos(angle) * radius, 0.0, sin(angle) * radius * 0.86))
	var instance := _add_mesh(surface.commit(), Color.WHITE)
	instance.material_override.vertex_color_use_as_albedo = true


func _ribbon(line: Array, width: float, height: float, color: Color) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for index in range(line.size()):
		var point := Vector2(line[index][0], line[index][1])
		var prev := Vector2(line[maxi(index - 1, 0)][0], line[maxi(index - 1, 0)][1])
		var next := Vector2(line[mini(index + 1, line.size() - 1)][0], line[mini(index + 1, line.size() - 1)][1])
		var along := (next - point).normalized() + (point - prev).normalized()
		var across := along.normalized().orthogonal() * width * 0.5
		for side in [-1, 1]:
			var edge: Vector2 = point + across * side
			surface.set_normal(Vector3.UP)
			surface.add_vertex(Vector3(edge.x, height, edge.y))
	_add_mesh(surface.commit(), color)


func _ground(bounds: Array, groves: Array) -> void:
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
	var shades := PackedColorArray()
	for y in range(top, bottom + 1):
		for x in range(left, right + 1):
			var shade := GRASS.lerp(Color("#949457"), (noise.get_noise_2d(x, y) + 1.0) * 0.32)
			var canopy := 0.0
			for grove in groves:
				var distance := Vector2((x - grove[0]) / grove[2], (y - grove[1]) / grove[3]).length()
				canopy += 1.0 - smoothstep(0.33, 1.05, distance)
			shade = shade.lerp(Color("#485e3d"), clampf(canopy * 0.50, 0.0, 0.8))
			var distance_to_edge := mini(mini(x - left, right - x), mini(y - top, bottom - y))
			shades.append(GRASS.lerp(shade, smoothstep(0.0, 3.0, distance_to_edge)))
	var offsets := [Vector2i.ZERO, Vector2i.RIGHT, Vector2i.DOWN,
		Vector2i.RIGHT, Vector2i.ONE, Vector2i.DOWN]
	for y in range(top, bottom):
		for x in range(left, right):
			for offset: Vector2i in offsets:
				var row := y + offset.y - top
				var column := x + offset.x - left
				surface.set_normal(Vector3.UP)
				surface.set_color(shades[row * row_width + column])
				surface.add_vertex(Vector3(x + offset.x, -0.025, y + offset.y))
	var mesh := _add_mesh(surface.commit(), Color.WHITE)
	mesh.material_override.vertex_color_use_as_albedo = true


func _ground_cover(layout: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1127
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bounds: Array = layout.get("town_clearing", [-11.4, -9.8, 11.4, 7.8])
	var town := Rect2(bounds[0], bounds[1], float(bounds[2]) - float(bounds[0]),
		float(bounds[3]) - float(bounds[1]))
	for sample in range(2500):
		var spot := Vector2(rng.randf_range(layout.bounds[0], layout.bounds[2]),
			rng.randf_range(layout.bounds[1], layout.bounds[3]))
		if town.has_point(spot) or _on_path(spot, layout):
			continue
		var shade := Color("#697b45").lerp(Color("#939e54"), rng.randf())
		var center := Vector3(spot.x, -0.025, spot.y)
		for blade in range(4):
			var angle := rng.randf_range(0.0, TAU)
			var sideways := Vector3(sin(angle), 0, cos(angle)) * rng.randf_range(0.037, 0.066)
			var base := center + Vector3(rng.randf_range(-0.16, 0.16), 0, rng.randf_range(-0.16, 0.16))
			var tip := base + Vector3(sideways.x * 1.8, rng.randf_range(0.10, 0.30), sideways.z * 1.8)
			for vertex: Vector3 in [base - sideways, tip, base + sideways]:
				surface.set_normal(Vector3.UP)
				surface.set_color(shade.darkened(0.24) if vertex.y < 0.0 else shade)
				surface.add_vertex(vertex)
	var mesh := _add_mesh(surface.commit(), Color.WHITE)
	mesh.material_override.vertex_color_use_as_albedo = true


func _on_path(point: Vector2, layout: Dictionary) -> bool:
	var lodge: Array = layout.get("dungeon_lodge", [])
	if not lodge.is_empty() and absf(point.x - float(lodge[0])) <= float(lodge[2]):
		var offset := point.y - float(lodge[1])
		if offset >= float(lodge[3]) and offset <= float(lodge[4]):
			return true
	for area in [layout.get("lake", []), layout.get("guild", [])] + layout.get("mountains", []):
		if area.size() >= 3 and point.distance_to(Vector2(area[0], area[1])) <= float(area[2]) + 0.16:
			return true
	for line: Array in [layout.river] + layout.roads:
		var buffer: float = layout.river_radius + 0.42 if line == layout.river else 1.20
		for i in range(line.size() - 1):
			var a := Vector2(line[i][0], line[i][1])
			var b := Vector2(line[i + 1][0], line[i + 1][1])
			if point.distance_to(Geometry2D.get_closest_point_to_segment(point, a, b)) < buffer:
				return true
	return false


func _bridge(spot: Array, length: float, width: float) -> void:
	var planks: Array[Transform3D] = []
	var shades: Array[Color] = []
	var count := 13
	for plank in range(count):
		var x := float(spot[0]) + ((plank + 0.5) / count - 0.5) * length
		planks.append(Transform3D(Basis.IDENTITY, Vector3(x, 0.005, spot[1])))
		shades.append(Color("#a47a52").lightened((plank % 4) * 0.052))
	var board := BoxMesh.new()
	board.size = Vector3(length / count - 0.020, 0.085, width)
	_batch(board, planks, shades)


func _scenery(features: Array) -> void:
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.48
	trunk.bottom_radius = 1.0
	trunk.height = 1.0
	trunk.radial_segments = 7
	var form := SphereMesh.new()
	form.radius = 1.0
	form.height = 2.0
	form.radial_segments = 9
	form.rings = 5
	var trunks: Array[Transform3D] = []
	var canopies: Array[Transform3D] = []
	var stones: Array[Transform3D] = []
	var wood: Array[Color] = []
	var leaves: Array[Color] = []
	var gray: Array[Color] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 6721
	for feature in features:
		var spot := Vector3(feature[0], 0, feature[1])
		var radius: float = feature[2]
		var kind: String = feature[3]
		if PROPS.has(kind):
			var prop: Node3D = PROPS[kind].instantiate()
			add_child(prop)
			prop.position = spot + Vector3.DOWN * 0.024
			prop.rotation.y = rng.randf_range(0, TAU)
			continue
		if kind == "rock":
			var height := radius * rng.randf_range(0.55, 1.05)
			var rot := Basis(Vector3.UP, rng.randf_range(0, TAU))
			stones.append(Transform3D(rot.scaled(Vector3(radius, height, radius * 0.91)), spot + Vector3.UP * height * 0.67))
			gray.append(Color("#827d6c").lightened(rng.randf_range(0.0, 0.25)))
			continue
		var size := 0.8 + radius
		trunks.append(Transform3D(Basis.from_scale(Vector3(radius, size * 2.1, radius)), spot + Vector3.UP * size * 1.05))
		wood.append(Color("#674b34"))
		var color := Color("#536c39").lerp(Color("#859348"), rng.randf())
		for i in range(3):
			var angle := rng.randf_range(0, TAU)
			var offset := Vector3(cos(angle) * 0.53, 2.0 + 0.34 * i, sin(angle) * 0.53) * size
			var canopy := Basis.from_scale(Vector3(0.96, 0.92, 0.91) * size)
			canopies.append(Transform3D(canopy, spot + offset))
			leaves.append(color.lightened(i * 0.105))
	_batch(trunk, trunks, wood)
	_batch(form, canopies, leaves)
	_batch(form, stones, gray)


func _batch(mesh: Mesh, transforms: Array[Transform3D], colors: Array[Color]) -> void:
	if transforms.is_empty():
		return
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for index in range(transforms.size()):
		batch.set_instance_transform(index, transforms[index])
		batch.set_instance_color(index, colors[index])
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = batch
	instance.material_override = material
	add_child(instance)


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
