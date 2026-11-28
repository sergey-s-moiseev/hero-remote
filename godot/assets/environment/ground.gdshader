shader_type spatial;
render_mode cull_disabled;

uniform sampler2D meadow : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D earth : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D transitions : filter_linear, repeat_disable;
uniform vec4 map_rect;
uniform vec4 track : source_color = vec4(0.49, 0.36, 0.23, 1.0);
uniform vec4 sand : source_color = vec4(0.57, 0.52, 0.35, 1.0);
uniform vec4 mud : source_color = vec4(0.31, 0.34, 0.22, 1.0);

varying vec2 map_position;

void vertex() {
	map_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec3 weights = texture(transitions, (map_position - map_rect.xy) / map_rect.zw).rgb;
	vec3 ground = COLOR.rgb * texture(meadow, UV).rgb;
	vec3 grit = texture(earth, map_position * 0.67).rgb;
	float flecks = texture(earth, map_position * 1.41 + vec2(0.37, 0.11)).r;
	float worn = smoothstep(0.08, 0.97, weights.r + (flecks - 0.46) * 0.35);
	float bank = smoothstep(0.06, 0.92, weights.g + (flecks - 0.46) * 0.26);
	ground = mix(ground, track.rgb * grit, worn);
	ground = mix(ground, sand.rgb * grit, bank * (1.0 - worn * 0.65));
	ALBEDO = mix(ground, mud.rgb * grit, smoothstep(0.0, 1.0, weights.b));
	ROUGHNESS = mix(0.94, 0.72, weights.b);
}
