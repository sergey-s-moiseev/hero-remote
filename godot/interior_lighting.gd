extends RefCounted

const MASK := 1 << 1


static func include(root: Node3D) -> void:
	for instance: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		instance.layers |= MASK


static func hide_fixture_shadow(root: Node3D) -> void:
	if root is GeometryInstance3D:
		root.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for instance: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func restrict(light: OmniLight3D) -> void:
	light.light_cull_mask = MASK
	light.shadow_caster_mask = MASK
	lamp_shadows(light)


static func lamp_shadows(light: OmniLight3D) -> void:
	light.shadow_enabled = true
	light.shadow_opacity = 0.60
	light.shadow_bias = 0.055
	light.shadow_normal_bias = 0.70
	light.omni_attenuation = 1.25
