extends RefCounted

const COIN := preload("res://assets/work/coin.glb")
const COLORS := {
	"heal": Color("#88e2ac"), "supply_potion": Color("#78dbc9"), "lost_potion": Color("#966bad"),
	"ward": Color("#8ad8ff"), "foe_barrier": Color("#9574ed"), "foe_exposed": Color("#e7a373"),
	"frailty": Color("#c679e2"), "headwind": Color("#ced4ec"), "lightning": Color("#a79aff"),
	"mend_gear": Color("#b4e4f3"), "wear_gear": Color("#e18d54"),
	"gold_gain": Color("#ffc567"), "gold_loss": Color("#b68a53"),
	"gift_gear": Color("#ffd895"), "boon_xp": Color("#ede7a4"),
}


static func play(parent: Node3D, at: Vector3, effect: String, sequence: int, good: bool, less_motion: bool) -> Color:
	var color: Color = COLORS.get(effect, Color("#e9c69d"))
	var root := Node3D.new()
	parent.add_child(root)
	root.position = at
	if good:
		_blessing(root, less_motion)
	else:
		_warning(root, less_motion)
	var rng := RandomNumberGenerator.new()
	rng.seed = sequence
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	var wind := effect == "headwind"
	var gold := effect.begins_with("gold")
	var coin_materials := {}
	var falling := effect in ["gold_loss", "lost_potion", "wear_gear", "frailty"]
	if effect in ["ward", "foe_barrier", "foe_exposed", "frailty", "heal"]:
		var ring := TorusMesh.new()
		ring.inner_radius = 0.42
		ring.outer_radius = 0.49
		ring.rings = 24
		ring.ring_segments = 6
		var halo := _instance(root, ring, material, Vector3.UP * (0.64 if effect != "heal" else 0.16))
		halo.scale *= 0.68
		root.create_tween().tween_property(halo, "scale", Vector3.ONE * 2.4, 0.68)
	for index in range(3 if less_motion else 7):
		var phase := TAU * (index / 7.0 + rng.randf_range(-0.035, 0.035))
		var side := Vector3(cos(phase), 0, sin(phase))
		var origin := side * 0.30 + Vector3.UP * (1.36 if falling else 0.55)
		var destination := side * rng.randf_range(0.72, 1.28) + Vector3.UP * (0.13 if falling else 2.01)
		if wind:
			origin = Vector3(-1.8, rng.randf_range(0.30, 1.65), side.z * 0.76)
			destination = origin + Vector3(3.85, 0.15, -0.35)
		var particle: Node3D
		if gold:
			particle = _coin(root, origin, color, coin_materials)
		else:
			var spark := BoxMesh.new()
			spark.size = Vector3(0.46, 0.03, 0.045) if wind else Vector3(0.055, 0.15, 0.06)
			particle = _instance(root, spark, material, origin)
		particle.rotation_degrees = Vector3(rng.randf_range(0, 65), index * 32, index * 13)
		if not less_motion:
			root.create_tween().tween_property(particle, "position", destination, 0.72).set_ease(Tween.EASE_OUT)
	var fade := root.create_tween()
	fade.tween_property(material, "albedo_color:a", 0.0, 0.72)
	for finish in coin_materials.values():
		fade.parallel().tween_property(finish, "albedo_color:a", 0.0, 0.72)
	root.create_tween().tween_callback(root.queue_free).set_delay(1.2 if good else 1.0)
	return color


static func _coin(root: Node3D, at: Vector3, color: Color, finishes: Dictionary) -> Node3D:
	var model := COIN.instantiate() as Node3D
	root.add_child(model)
	model.position = at
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for index in part.mesh.get_surface_count():
			var source := part.get_active_material(index) as StandardMaterial3D
			if not source:
				continue
			if not finishes.has(source):
				var finish := source.duplicate() as StandardMaterial3D
				finish.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				finish.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				finish.albedo_color *= color
				finishes[source] = finish
			part.set_surface_override_material(index, finishes[source])
	return model


static func _blessing(root: Node3D, less_motion: bool) -> void:
	var glow := _material(Color(1.0, 0.83, 0.47, 0.12 if less_motion else 0.25))
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.cull_mode = BaseMaterial3D.CULL_DISABLED
	var beam := CylinderMesh.new()
	beam.top_radius = 0.72
	beam.bottom_radius = 0.36
	beam.height = 4.1
	beam.radial_segments = 18
	beam.cap_top = false
	beam.cap_bottom = false
	var column := _instance(root, beam, glow, Vector3.UP * 2.09)
	var ring := TorusMesh.new()
	ring.inner_radius = 0.32
	ring.outer_radius = 0.37
	ring.rings = 24
	ring.ring_segments = 5
	var halo := _instance(root, ring, glow, Vector3.UP * 0.05)
	if not less_motion:
		column.scale.y = 0.40
		column.position.y = 3.33
		var descent := column.create_tween().set_parallel()
		descent.tween_property(column, "scale:y", 1.0, 0.27)
		descent.tween_property(column, "position:y", 2.09, 0.27)
		halo.create_tween().tween_property(halo, "scale", Vector3.ONE * 3.2, 1.15).set_ease(Tween.EASE_OUT)
	root.create_tween().tween_property(glow, "albedo_color:a", 0.0, 0.83).set_delay(0.33)


static func _warning(root: Node3D, less_motion: bool) -> void:
	var cloud := SphereMesh.new()
	cloud.radius = 0.38
	cloud.height = 0.47
	cloud.radial_segments = 12
	cloud.rings = 6
	var haze := _material(Color(0.27, 0.25, 0.40, 0.84))
	for point in [Vector3(-0.39, 2.73, 0.04), Vector3(-0.08, 2.93, 0.03),
			Vector3(0.31, 2.81, -0.04), Vector3(0.53, 2.70, 0.07), Vector3(0.03, 2.62, 0.12)]:
		_instance(root, cloud, haze, point)
	root.create_tween().tween_property(haze, "albedo_color:a", 0.0, 0.35).set_delay(0.63)
	if less_motion:
		return
	var bolt := _material(Color("#eee2ff"))
	var points := [Vector3(0.13, 2.67, 0), Vector3(-0.18, 2.23, 0),
		Vector3(0.13, 2.26, 0), Vector3(-0.14, 1.74, 0), Vector3(0.48, 2.12, 0)]
	for index in range(1, points.size()):
		var origin: Vector3 = points[1 if index == 4 else index - 1]
		var line: Vector3 = points[index] - origin
		var mesh := BoxMesh.new()
		mesh.size = Vector3(0.060, line.length() + 0.04, 0.048)
		var segment := _instance(root, mesh, bolt, origin + line * 0.5)
		segment.rotation.z = -atan2(line.x, line.y)
		segment.hide()
		segment.create_tween().tween_callback(segment.show).set_delay(0.10 + mini(index, 3) * 0.045)
	root.create_tween().tween_property(bolt, "albedo_color:a", 0.0, 0.12).set_delay(0.33)
	var shadow := CylinderMesh.new()
	shadow.top_radius = 0.68
	shadow.bottom_radius = 0.68
	shadow.height = 0.008
	var shade := _material(Color(0.13, 0.10, 0.20, 0.24))
	_instance(root, shadow, shade, Vector3.UP * 0.024)
	root.create_tween().tween_property(shade, "albedo_color:a", 0.0, 0.55).set_delay(0.12)


static func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	return material


static func _instance(parent: Node3D, mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var model := MeshInstance3D.new()
	model.mesh = mesh
	model.material_override = material
	model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(model)
	model.position = at
	return model
