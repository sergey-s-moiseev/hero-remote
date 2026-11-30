extends Node3D

const WATER := preload("res://assets/environment/water.gdshader")
const WATER_GRAIN := preload("res://assets/environment/water-grain.png")

var puddles: MultiMeshInstance3D
var drops: MultiMeshInstance3D
var eaves: Array[Vector3] = []


func build(layout: Dictionary, town: Node3D, seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var puddle_mesh := CylinderMesh.new()
	puddle_mesh.top_radius = 0.5
	puddle_mesh.bottom_radius = 0.5
	puddle_mesh.height = 0.003
	puddle_mesh.radial_segments = 14
	var water := ShaderMaterial.new()
	water.shader = WATER
	water.set_shader_parameter("grain", WATER_GRAIN)
	water.set_shader_parameter("river", false)
	water.set_shader_parameter("vessel", true)
	water.set_shader_parameter("flow_velocity", 0.065)
	water.set_shader_parameter("deep_water", Color("#4a6060"))
	water.set_shader_parameter("shallow_water", Color("#879c93"))
	puddles = _batch(puddle_mesh, water, 40)
	var sites := _sites(layout, town, rng)
	for index in range(sites.size()):
		var shape := Vector3(rng.randf_range(0.38, 0.85), 1.0, rng.randf_range(0.24, 0.62))
		var basis := Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled_local(shape)
		puddles.multimesh.set_instance_transform(index, Transform3D(basis, sites[index]))
	puddles.multimesh.visible_instance_count = sites.size()

	eaves.assign(town.weather_eaves())
	var drop_mesh := SphereMesh.new()
	drop_mesh.radius = 0.017
	drop_mesh.height = 0.11
	drop_mesh.radial_segments = 6
	drop_mesh.rings = 2
	var drop_material := StandardMaterial3D.new()
	drop_material.albedo_color = Color("#9ab3c0")
	drop_material.roughness = 0.27
	drops = _batch(drop_mesh, drop_material, eaves.size())
	hide()


func show_weather(wetness: float, rain: float, seconds: float) -> void:
	show()
	puddles.visible = wetness >= 0.6
	drops.visible = rain > 0.1
	if not drops.visible:
		return
	for index in range(eaves.size()):
		var phase := fposmod(seconds * lerpf(1.6, 2.4, rain) + index * 0.37, 1.0)
		var origin := eaves[index]
		origin.y = lerpf(origin.y, 0.04, phase * phase)
		drops.multimesh.set_instance_transform(index, Transform3D(Basis.IDENTITY, origin))


func _batch(mesh: Mesh, material: Material, size: int) -> MultiMeshInstance3D:
	var transforms := MultiMesh.new()
	transforms.transform_format = MultiMesh.TRANSFORM_3D
	transforms.mesh = mesh
	transforms.instance_count = size
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = transforms
	instance.material_override = material
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
	instance.hide()
	return instance


func _sites(layout: Dictionary, town: Node3D, rng: RandomNumberGenerator) -> Array[Vector3]:
	var sites: Array[Vector3] = []
	for attempt in range(100):
		var point := Vector2(rng.randf_range(-9.4, 9.4), rng.randf_range(-5.6, 4.8))
		if Vector2(point.x / 9.4, (point.y + 0.55) / 5.1).length() < 1.0 and town.weather_paving_clear(point):
			sites.append(Vector3(point.x, 0.035, point.y))
			if sites.size() == 20:
				break
	var roads: Array = layout.get("roads", [])
	for attempt in range(160):
		if roads.is_empty() or sites.size() == 40:
			break
		var road: Array = roads[rng.randi_range(0, roads.size() - 1)]
		if road.size() < 2:
			continue
		var index := rng.randi_range(0, road.size() - 2)
		var start := Vector2(float(road[index][0]), float(road[index][1]))
		var end := Vector2(float(road[index + 1][0]), float(road[index + 1][1]))
		var point := start.lerp(end, rng.randf_range(0.15, 0.85))
		point += (end - start).normalized().orthogonal() * rng.randf_range(-0.27, 0.27)
		if point.length() > 10.5 and town.weather_paving_clear(point):
			sites.append(Vector3(point.x, -0.018, point.y))
	return sites
