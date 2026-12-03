shader_type spatial;

#include "res://assets/environment/cloth_wind.gdshaderinc"

uniform sampler2D material_texture : source_color, filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D wear_mask : filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec4 material_color : source_color = vec4(1.0);
uniform vec4 quality_color : source_color = vec4(1.0);
uniform vec2 texture_scale = vec2(1.0);
uniform vec2 texture_offset = vec2(0.0);
uniform bool cloth_weave = false;
uniform bool vertex_color = false;
uniform bool mapped_normal = false;
uniform float normal_depth = 1.0;
uniform float base_roughness = 1.0;
uniform float base_metallic = 0.0;
uniform float base_specular = 0.5;
uniform float saturation = 1.0;
uniform float brightness = 1.0;
uniform float wear_strength = 0.0;
uniform float mip_bias = 0.0;
uniform float glow = 0.0;
uniform vec2 cloth_height = vec2(0.0, 1.0);
uniform float cloth_strength = 0.0;

void vertex() {
	if (cloth_strength > 0.0) {
		float loose = 1.0 - smoothstep(cloth_height.x, cloth_height.y, VERTEX.y);
		vec2 point = vec2(VERTEX.x, VERTEX.y - cloth_height.x) * 1.36;
		VERTEX += flutter_offset(loose, point, MODEL_MATRIX[3].xz, TIME, cloth_strength, vec3(0.12, 0.10, -1.0));
	}
}

void fragment() {
	vec2 sample_uv = UV * texture_scale + texture_offset;
	vec3 texture_color = texture(material_texture, sample_uv, mip_bias).rgb;
	if (cloth_weave) {
		vec3 median = texture(material_texture, vec2(0.5), 8.0).rgb;
		texture_color = vec3(clamp(length(texture_color) / max(length(median), 0.01), 0.72, 1.28));
	}
	vec3 paint = material_color.rgb * texture_color;
	if (vertex_color) {
		paint *= COLOR.rgb;
	}
	float edge = pow(1.0 - abs(dot(normalize(NORMAL), VIEW)), 2.0);
	float worn = wear_strength * texture(wear_mask, UV).r * (0.55 + 0.45 * edge);
	float luma = dot(paint, vec3(0.2126, 0.7152, 0.0722));
	ALBEDO = max(vec3(0.0), mix(vec3(luma), paint, saturation) * brightness * (1.0 - worn * 0.65));
	ROUGHNESS = min(1.0, base_roughness + worn * 0.3);
	METALLIC = base_metallic;
	SPECULAR = base_specular;
	EMISSION = quality_color.rgb * glow * (0.04 + 0.26 * edge);
	if (mapped_normal) {
		NORMAL_MAP = texture(normal_texture, sample_uv).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
}
