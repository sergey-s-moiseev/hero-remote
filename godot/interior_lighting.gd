extends RefCounted

const MASK := 1 << 1


static func include(root: Node3D) -> void:
	for instance: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		instance.layers |= MASK


static func restrict(light: OmniLight3D) -> void:
	light.light_cull_mask = MASK
	light.shadow_enabled = true
	light.shadow_opacity = 0.76
	light.shadow_bias = 0.08
	light.shadow_normal_bias = 0.83
