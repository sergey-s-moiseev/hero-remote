extends RefCounted


static func place(parent: Node3D, scene: PackedScene, at: Vector3, size := Vector3.ONE, yaw := 0.0) -> Node3D:
	var prop: Node3D = scene.instantiate()
	prop.position = at
	prop.scale = size
	prop.rotation.y = yaw
	parent.add_child(prop)
	return prop


static func tint(part: MeshInstance3D, color: Color) -> void:
	for index in part.mesh.get_surface_count():
		var source := part.get_active_material(index) as StandardMaterial3D
		var finish := source.duplicate() as StandardMaterial3D
		finish.albedo_color = color
		part.set_surface_override_material(index, finish)


static func pennant(parent: Node3D, scene: PackedScene, at: Vector3, size: Vector3, yaw: float, tint_color: Color) -> void:
	var prop := place(parent, scene, at, size, yaw)
	var cloth := prop.find_child("Cloth", true, false) as MeshInstance3D
	tint(cloth, tint_color)
	preload("res://cloth_wind.gd").hanging(cloth, .23)
