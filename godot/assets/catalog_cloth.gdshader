shader_type spatial;

uniform sampler2D cloth_texture : source_color, filter_linear_mipmap;
uniform vec4 cloth_color : source_color = vec4(1.0);

void fragment() {
	vec3 texel = texture(cloth_texture, UV).rgb;
	vec3 median = texture(cloth_texture, vec2(0.5), 8.0).rgb;
	float detail = length(texel) / max(length(median), 0.01);
	ALBEDO = cloth_color.rgb * clamp(detail, 0.72, 1.28);
	ROUGHNESS = 0.86;
}
