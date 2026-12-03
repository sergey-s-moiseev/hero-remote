extends RefCounted

const SHADER := preload("res://assets/environment/surface_triplanar.gdshader")
const ARCHITECTURE := preload("res://assets/environment/surfaces-architecture.png")
const CELLAR := preload("res://assets/environment/surfaces-cellar.png")
const WET_BRICK := preload("res://assets/environment/cellar-wet-brick.webp")
const PLASTER := [Color("#ebc787"), Color("#fae9c8"), Color("#a6b78c")]


static func apply(root: Node3D, kind: String, seed: int = 0) -> void:
	var materials := {}
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for surface in range(node.mesh.get_surface_count()):
			var source := node.get_active_material(surface) as StandardMaterial3D
			if source == null:
				continue
			var key := source.resource_name.to_lower()
			var tile := _tile(key, kind, seed)
			if tile < 0:
				continue
			if not materials.has(source):
				var wet := kind == "wet_brick" or kind == "cellar_floor"
				var calm_stone := kind in ["guild", "archive"] and tile in [6, 9]
				var material := make(tile, source.albedo_color, wet, kind == "wet_brick",
					null if calm_stone else source.albedo_texture)
				if calm_stone:
					var unified := Color("#969085") if kind == "guild" else Color("#81827d")
					material.set_shader_parameter("tint", unified.lerp(source.albedo_color, .14))
					material.set_shader_parameter("grain_scale", .23)
					material.set_shader_parameter("grain_strength", .26)
				if kind in ["terracotta_facade", "slate_facade"]:
					material.set_shader_parameter("baked_facade", true)
					material.set_shader_parameter("plaster_tint", PLASTER[posmod(seed, PLASTER.size())])
					material.set_shader_parameter("roof_tile", 5.0 if kind == "slate_facade" else 4.0)
				materials[source] = material
			node.set_surface_override_material(surface, materials[source])


static func make(tile: int, color: Color, wet := false, drips := false, source: Texture2D = null) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = SHADER
	material.set_shader_parameter("atlas", CELLAR if wet else ARCHITECTURE)
	material.set_shader_parameter("tile", float(tile))
	material.set_shader_parameter("tint", color)
	material.set_shader_parameter("grain_scale", 0.59 if wet else 0.52)
	material.set_shader_parameter("roughness", 0.30 if wet else 0.89)
	material.set_shader_parameter("drip_line", drips)
	if drips:
		material.set_shader_parameter("painted_brick", WET_BRICK)
	if source != null:
		material.set_shader_parameter("textured", true)
		material.set_shader_parameter("source", source)
	return material


static func _tile(material: String, kind: String, seed: int) -> int:
	if kind in ["terracotta_facade", "slate_facade"]:
		return posmod(seed, PLASTER.size())
	if kind == "wet_brick":
		return 0
	if kind == "cellar_floor":
		return 1
	if material == "guild_floor":
		return 9
	if material.begins_with("floor"):
		return 8
	if material in ["limewash", "plaster", "cream_wall"]:
		return 9
	if material.begins_with("roof"):
		return 5
	if material in ["mortar", "stone", "sandstone", "flagstone", "cut_stone", "ashlar", "limestone", "shale"]:
		return 6
	if material in ["dark_wood", "oak", "oak_shadow", "oak_edge", "maple"]:
		return 7 if kind == "guild" else 3
	return -1
