extends RefCounted

const SHADER := preload("res://assets/environment/cloth_wind.gdshader")
enum Attachment { TOP, RIDGE, CENTER, SIDE }


static func hanging(part: MeshInstance3D, amplitude := 0.24) -> void:
	var aabb := part.get_aabb()
	var height := Vector2(aabb.position.y, aabb.end.y)
	part.extra_cull_margin = amplitude
	for index in part.mesh.get_surface_count():
		var source := part.get_active_material(index) as StandardMaterial3D
		if source == null:
			continue
		var finish := painted(source.albedo_color, amplitude, Attachment.TOP, source)
		finish.set_shader_parameter("height_span", height)
		part.set_surface_override_material(index, finish)
	part.material_override = null


static func canopy(model: Node3D) -> void:
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var source := part.get_active_material(index) as StandardMaterial3D
			if source != null and source.resource_name.begins_with("canvas_"):
				part.set_surface_override_material(index, painted(source.albedo_color, 0.22, Attachment.RIDGE, source))
				part.extra_cull_margin = 0.22


static func painted(color: Color, amplitude: float, attachment: Attachment,
		source: StandardMaterial3D = null) -> ShaderMaterial:
	var finish := ShaderMaterial.new()
	finish.shader = SHADER
	finish.set_shader_parameter("tint", color)
	finish.set_shader_parameter("amplitude", amplitude)
	finish.set_shader_parameter("attachment", attachment)
	if source:
		finish.set_shader_parameter("fabric", source.albedo_texture)
		finish.set_shader_parameter("roughness", source.roughness)
	return finish
