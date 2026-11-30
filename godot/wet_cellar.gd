extends Node3D

const WATER := preload("res://assets/environment/water.gdshader")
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
	water.set_shader_parameter("river", false)
	water.set_shader_parameter("vessel", true)
	water.set_shader_parameter("flow_velocity", 0.042)
	water.set_shader_parameter("deep_water", Color("#244546"))
	water.set_shader_parameter("shallow_water", Color("#5d7364"))
	water.set_shader_parameter("shore_foam", Color("#bdc5a5"))
	shallow_water.shader = PUDDLE
	ripple.albedo_color = Color(0.64, 0.79, 0.76, 0.42)
	ripple.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	drop.albedo_color = Color("#9fc7ca")
	drop.roughness = 0.24


func add_room(id: String, at: Vector3, seed: int, floor_tiles: Array) -> void:
	var room := Node3D.new()
	add_child(room)
	room.position = at
	room.hide()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed + hash(id)
	var flooded := id in FLOODED
	var ground := 0.06 if flooded else 0.013
	if flooded:
		var pool := SurfaceTool.new()
		pool.begin(Mesh.PRIMITIVE_TRIANGLES)
		for tile: Array in floor_tiles:
			var relative := Vector3(float(tile[0]) - at.x, ground, float(tile[1]) - at.z)
			for corner: Vector2 in [Vector2(-.5, -.5), Vector2(-.5, .5), Vector2(.5, -.5),
					Vector2(.5, -.5), Vector2(-.5, .5), Vector2(.5, .5)]:
				pool.set_uv(corner + Vector2(.5, .5))
				pool.set_normal(Vector3.UP)
				pool.add_vertex(relative + Vector3(corner.x, 0, corner.y))
		if floor_tiles.is_empty():
			var plane := PlaneMesh.new()
			plane.size = Vector2(4.0, 4.0)
			_piece(room, plane, water, Vector3.UP * ground)
		else:
			_piece(room, pool.commit(), water, Vector3.ZERO)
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
		points.append({"fall": _piece(room, droplet, drop, point), "ring": _piece(room, seam, ripple, point),
			"ground": point.y, "period": rng.randf_range(2.0, 6.0), "offset": rng.randf_range(0, 6.0), "phase": 0.0})
	rooms[id] = {"root": room, "drops": points, "flooded": flooded}


func advance(site: String, seconds: float, speed: float, less_motion: bool) -> void:
	for id in rooms:
		rooms[id].root.visible = id == site
	if not rooms.has(site):
		return
	var room: Dictionary = rooms[site]
	if room.flooded and speed > 0.4 and seconds >= next_step:
		next_step = seconds + 0.40
		water_cue.emit("cellar_splash")
	for point: Dictionary in room.drops:
		var phase := fposmod(seconds + float(point.offset), float(point.period))
		point.fall.visible = phase < 0.53 and not less_motion
		point.fall.position.y = float(point.ground) + 2.30 * (1.0 - pow(phase / 0.53, 2.0))
		point.ring.visible = phase >= 0.53 and phase < 1.25
		var spread := lerpf(0.10, 0.52, clampf((phase - 0.53) / 0.72, 0.0, 1.0))
		point.ring.scale = Vector3(spread, 0.11, spread)
		if float(point.phase) < 0.53 and phase >= 0.53:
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
