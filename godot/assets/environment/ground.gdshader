shader_type spatial;
render_mode cull_disabled;

uniform sampler2D meadow : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D forest_floor : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D quarry_stone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D shore_sand : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray land : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D packed_earth : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D sand_grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D transitions : filter_linear_mipmap, repeat_disable;
uniform vec4 map_rect;
uniform vec4 track : source_color = vec4(0.49, 0.36, 0.23, 1.0);
uniform vec4 mud : source_color = vec4(0.31, 0.34, 0.22, 1.0);
uniform float wetness = 0.0;

varying vec2 map_position;
varying vec2 biome_weights;

void vertex() {
	map_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	biome_weights = UV2;
}

vec2 mirrored_tile(vec2 point) {
	return 1.0 - abs(mod(point, 2.0) - 1.0);
}

void fragment() {
	vec3 weights = texture(transitions, (map_position - map_rect.xy) / map_rect.zw).rgb;
	vec3 ground = texture(meadow, mirrored_tile(UV)).rgb * vec3(0.91, 0.91, 0.87);
	vec2 grain = map_position * 0.64;
	if (biome_weights.x > 0.01) {
		vec3 leaf_litter = texture(forest_floor, mirrored_tile(map_position * 0.77)).rgb;
		ground = mix(ground, leaf_litter * 0.78, smoothstep(0.01, 0.72, biome_weights.x));
	}
	if (biome_weights.y > 0.01) {
		vec3 scree = texture(quarry_stone, mirrored_tile(map_position * 0.37)).rgb;
		ground = mix(ground, scree * 0.82, smoothstep(0.01, 0.9, biome_weights.y));
	}
	float grit = texture(packed_earth, map_position * 0.36).r;
	float worn = smoothstep(0.12, 0.85, weights.r);
	float sand_detail = texture(sand_grain, grain).r;
	float bank = smoothstep(0.06, 0.92, weights.g + (sand_detail - 0.71) * 0.15);
	float patch = texture(land, vec3(map_position * 0.082, 0.0)).r;
	ground *= 1.0 + 0.55 * (patch - 0.87);
	ground = mix(ground, track.rgb * grit, worn);
	if (bank > 0.01) {
		vec3 beach = texture(shore_sand, mirrored_tile(map_position * 0.33)).rgb;
		ground = mix(ground, beach * 0.79, bank * (1.0 - worn * 0.65));
	}
	ALBEDO = mix(ground, mud.rgb * sand_detail, smoothstep(0.0, 1.0, weights.b))
		* mix(1.0, 0.7, wetness);
	ROUGHNESS = mix(mix(0.94, 0.72, weights.b), 0.35, wetness);
}
