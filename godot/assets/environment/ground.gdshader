shader_type spatial;
render_mode cull_disabled;

uniform sampler2D meadow : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D land : filter_linear, repeat_disable;
uniform sampler2D transitions : filter_linear, repeat_disable;
uniform vec4 map_rect;
uniform vec4 track : source_color = vec4(0.49, 0.36, 0.23, 1.0);
uniform vec4 sand : source_color = vec4(0.57, 0.52, 0.35, 1.0);
uniform vec4 mud : source_color = vec4(0.31, 0.34, 0.22, 1.0);
uniform float wetness = 0.0;

varying vec2 map_position;
varying vec2 biome_weights;

void vertex() {
	map_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	biome_weights = UV2;
}

float land_tile(vec2 uv, float index) {
	vec2 start = vec2(mod(index, 4.0), floor(index / 4.0)) * 256.0;
	return texture(land, (start + vec2(2.0) + fract(uv) * 252.0) / vec2(textureSize(land, 0))).r;
}

void fragment() {
	vec3 weights = texture(transitions, (map_position - map_rect.xy) / map_rect.zw).rgb;
	vec3 ground = COLOR.rgb * texture(meadow, UV).rgb;
	vec2 grain = map_position * 0.64;
	float forest = land_tile(grain, 1.0);
	float quarry = land_tile(grain, 6.0);
	ground = mix(ground, COLOR.rgb * forest, biome_weights.x);
	ground = mix(ground, COLOR.rgb * quarry, biome_weights.y);
	float grit = land_tile(grain, 3.0);
	float flecks = land_tile(map_position * 1.29 + vec2(0.37, 0.11), 3.0);
	float worn = smoothstep(0.08, 0.97, weights.r + (flecks - 0.46) * 0.35);
	float bank = smoothstep(0.06, 0.92, weights.g + (flecks - 0.46) * 0.26);
	ground = mix(ground, track.rgb * grit, worn);
	ground = mix(ground, sand.rgb * land_tile(grain, 4.0), bank * (1.0 - worn * 0.65));
	float patch = sin(map_position.x * 0.17 + map_position.y * 0.59) * sin(map_position.y * 0.24 - map_position.x * 0.31);
	ALBEDO = mix(ground, mud.rgb * land_tile(grain, 5.0), smoothstep(0.0, 1.0, weights.b))
		* (1.0 + 0.12 * patch) * mix(1.0, 0.7, wetness);
	ROUGHNESS = mix(mix(0.94, 0.72, weights.b), 0.35, wetness);
}
