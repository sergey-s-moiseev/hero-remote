extends RefCounted

const COLORS := {
	"heal": Color("#88e2ac"), "supply_potion": Color("#78dbc9"), "lost_potion": Color("#966bad"),
	"ward": Color("#8ad8ff"), "foe_barrier": Color("#9574ed"), "foe_exposed": Color("#e7a373"),
	"frailty": Color("#c679e2"), "headwind": Color("#ced4ec"), "lightning": Color("#a79aff"),
	"mend_gear": Color("#b4e4f3"), "wear_gear": Color("#e18d54"),
	"gold_gain": Color("#ffc567"), "gold_loss": Color("#b68a53"),
	"gift_gear": Color("#ffd895"), "boon_xp": Color("#ede7a4"),
}


static func play(parent: Node3D, at: Vector3, effect: String, sequence: int) -> Color:
	var color: Color = COLORS.get(effect, Color("#e9c69d"))
	var root := Node3D.new()
	parent.add_child(root)
	root.position = at
	var rng := RandomNumberGenerator.new()
	rng.seed = sequence
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	var wind := effect == "headwind"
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
	if effect == "lightning":
		var fork := [Vector3(-0.31, 3.6, 0), Vector3(0.17, 2.86, 0),
			Vector3(-0.17, 2.28, 0), Vector3(0.06, 1.12, 0)]
		for index in range(1, fork.size()):
			var line: Vector3 = fork[index] - fork[index - 1]
			var bolt := BoxMesh.new()
			bolt.size = Vector3(0.075, line.length(), 0.061)
			var segment := _instance(root, bolt, material, (fork[index - 1] + fork[index]) * 0.5)
			segment.rotation.z = -atan2(line.x, line.y)
	for index in range(7):
		var phase := TAU * (index / 7.0 + rng.randf_range(-0.035, 0.035))
		var side := Vector3(cos(phase), 0, sin(phase))
		var origin := side * 0.30 + Vector3.UP * (1.36 if falling else 0.55)
		var destination := side * rng.randf_range(0.72, 1.28) + Vector3.UP * (0.13 if falling else 2.01)
		var mesh: Mesh
		if effect.begins_with("gold"):
			var coin := CylinderMesh.new()
			coin.top_radius = 0.093
			coin.bottom_radius = 0.093
			coin.height = 0.029
			coin.radial_segments = 8
			mesh = coin
		else:
			var spark := BoxMesh.new()
			spark.size = Vector3(0.46, 0.03, 0.045) if wind else Vector3(0.055, 0.15, 0.06)
			mesh = spark
		if wind:
			origin = Vector3(-1.8, rng.randf_range(0.30, 1.65), side.z * 0.76)
			destination = origin + Vector3(3.85, 0.15, -0.35)
		var particle := _instance(root, mesh, material, origin)
		particle.rotation_degrees = Vector3(rng.randf_range(0, 65), index * 32, index * 13)
		root.create_tween().tween_property(particle, "position", destination, 0.72).set_ease(Tween.EASE_OUT)
	var fade := root.create_tween()
	fade.tween_property(material, "albedo_color:a", 0.0, 0.72)
	fade.tween_callback(root.queue_free)
	return color


static func _instance(parent: Node3D, mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var model := MeshInstance3D.new()
	model.mesh = mesh
	model.material_override = material
	model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(model)
	model.position = at
	return model
