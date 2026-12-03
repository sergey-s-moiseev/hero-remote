extends Node3D

const WATER := preload("res://assets/environment/cellar_water.gdshader")
const PUDDLE := preload("res://assets/environment/cellar_puddle.gdshader")
const GRAIN := preload("res://assets/environment/water-grain.png")
const FLOODED := ["cellar_cistern", "cellar_hollows"]

signal water_cue(cue: String)

var rooms := {}
var water := ShaderMaterial.new()
var shallow_water := ShaderMaterial.new()
var ripple := StandardMaterial3D.new()
var drop := StandardMaterial3D.new()
var next_step := 0.0


func _init() -> void:
	water.shader = WATER
	water.set_shader_parameter("grain", GRAIN)
	water.render_priority = -1
	shallow_water.shader = PUDDLE
	ripple.albedo_color = Color(0.64, 0.79, 0.76, 0.42)
	ripple.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	drop.albedo_color = Color("#9fc7ca")
	drop.roughness = 0.24


func add_room(id: String, at: Vector3, seed: int, floor_tiles: Array) -> void:
	var room := Node3D.new()
	room.name = id
	add_child(room)
	room.position = at
	var rng := RandomNumberGenerator.new()
	rng.seed = seed + hash(id)
	var flooded := id in FLOODED
	var ground := 0.06 if flooded else 0.013
	if flooded:
		_piece(room, _flood_surface(floor_tiles, Vector2(at.x, at.z)), water, Vector3.UP * ground)
	else:
		var puddle := PlaneMesh.new()
		puddle.size = Vector2(1.35, 1.35)
		for index in range(rng.randi_range(2, 4)):
			var position := Vector3(rng.randf_range(-1.9, 1.9), ground, rng.randf_range(-1.35, 1.35))
			var model := _piece(room, puddle, shallow_water, position)
			model.scale = Vector3(rng.randf_range(0.55, 1.6), 1.0, rng.randf_range(0.48, 1.05))
			model.rotation.y = rng.randf_range(0.0, TAU)
	var seam := TorusMesh.new()
	seam.inner_radius = 0.45
	seam.outer_radius = 0.55
	seam.rings = 12
	seam.ring_segments = 4
	var droplet := SphereMesh.new()
	droplet.height = 0.066
	droplet.radius = 0.023
	droplet.radial_segments = 6
	droplet.rings = 3
	var points: Array[Dictionary] = []
	for index in range(6):
		var point := Vector3(rng.randf_range(-1.95, 1.95), ground + 0.009, rng.randf_range(-1.45, 1.45))
		var fall := _piece(room, droplet, drop, point)
		var ring := _piece(room, seam, ripple, point)
		fall.hide()
		ring.hide()
		points.append({"fall": fall, "ring": ring,
			"ground": point.y, "period": rng.randf_range(2.0, 6.0), "offset": rng.randf_range(0, 6.0), "phase": 0.0})
	rooms[id] = {"drops": points, "flooded": flooded}


func _flood_surface(floor_tiles: Array, center: Vector2) -> ArrayMesh:
	var cells := {}
	for tile: Array in floor_tiles:
		cells[Vector2(tile[0], tile[1]) - center] = true
	if cells.is_empty():
		for z in range(4):
			for x in range(4):
				cells[Vector2(x - 1.5, z - 1.5)] = true
	var banks := PackedVector2Array()
	for cell: Vector2 in cells:
		for direction: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
			if not cells.has(cell + direction):
				var edge := cell + direction * 0.5
				var tangent := direction.orthogonal() * 0.5
				banks.append(edge - tangent)
				banks.append(edge + tangent)
	var corners := [Vector2(-0.5, -0.5), Vector2(-0.5, 0.5), Vector2(0.5, 0.5), Vector2(0.5, -0.5)]
	var shore_by_vertex := {}
	var pool := SurfaceTool.new()
	pool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for cell: Vector2 in cells:
		for index in range(corners.size()):
			for vertex: Vector2 in [cell, cell + corners[index], cell + corners[(index + 1) % corners.size()]]:
				if not shore_by_vertex.has(vertex):
					var distance := INF
					for bank in range(0, banks.size(), 2):
						var point := Geometry2D.get_closest_point_to_segment(vertex, banks[bank], banks[bank + 1])
						distance = minf(distance, vertex.distance_squared_to(point))
					shore_by_vertex[vertex] = sqrt(distance)
				pool.set_uv(Vector2(shore_by_vertex[vertex], 0.0))
				pool.set_normal(Vector3.UP)
				pool.add_vertex(Vector3(vertex.x, 0.0, vertex.y))
	return pool.commit()


func advance(site: String, seconds: float, speed: float, less_motion: bool) -> void:
	if not less_motion:
		water.set_shader_parameter("ripple_time", seconds)
	if rooms.has(site) and rooms[site].flooded and speed > 0.4 and seconds >= next_step:
		next_step = seconds + 0.40
		water_cue.emit("cellar_splash")
	for id in rooms:
		for point: Dictionary in rooms[id].drops:
			var phase := fposmod(seconds + float(point.offset), float(point.period))
			point.fall.visible = phase < 0.53 and not less_motion
			if point.fall.visible:
				point.fall.position.y = float(point.ground) + 2.30 * (1.0 - pow(phase / 0.53, 2.0))
			point.ring.visible = phase >= 0.53 and phase < 1.25 and not less_motion
			if point.ring.visible:
				var spread := lerpf(0.10, 0.52, (phase - 0.53) / 0.72)
				point.ring.scale = Vector3(spread, 0.11, spread)
			if id == site and float(point.phase) < 0.53 and phase >= 0.53:
				water_cue.emit("cellar_drip")
			point.phase = phase


func _piece(parent: Node3D, mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)
	instance.position = at
	return instance
