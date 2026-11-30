shader_type spatial;
render_mode blend_mix, depth_draw_never;

uniform vec4 wet_stone : source_color = vec4(0.17, 0.21, 0.20, 1.0);
uniform vec4 deep_water : source_color = vec4(0.23, 0.35, 0.34, 1.0);
uniform vec4 reflection_tint : source_color = vec4(0.72, 0.79, 0.68, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 1.0;

varying vec2 world_at;
varying float shape_phase;

void vertex() {
	world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	shape_phase = fract(dot(MODEL_MATRIX[3].xz, vec2(0.173, 0.317))) * TAU;
}

float grain_at(vec2 cell) {
	return fract(sin(dot(cell, vec2(127.1, 311.7))) * 43758.5453);
}

float soft_grain(vec2 point) {
	vec2 cell = floor(point);
	vec2 f = smoothstep(vec2(0.0), vec2(1.0), fract(point));
	return mix(mix(grain_at(cell), grain_at(cell + vec2(1.0, 0.0)), f.x),
		mix(grain_at(cell + vec2(0.0, 1.0)), grain_at(cell + vec2(1.0)), f.x), f.y);
}

void fragment() {
	vec2 local = UV * 2.0 - 1.0;
	float angle = atan(local.y, local.x + 0.0001);
	float mottling = soft_grain(world_at * 9.0);
	float outline = 0.72 + 0.082 * sin(3.0 * angle + shape_phase)
		+ 0.054 * cos(5.0 * angle - shape_phase) + 0.034 * (mottling - 0.5);
	float distance_to_edge = outline - length(local);
	float seepage = smoothstep(-0.12, 0.035, distance_to_edge);
	float depth = smoothstep(0.015, 0.25, distance_to_edge);
	float glancing = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.0);
	float light_patch = smoothstep(0.35, 0.85, soft_grain(world_at * 3.5));
	float sheen = light_patch * depth * (0.34 + 0.66 * glancing);
	float rim = (1.0 - smoothstep(0.0, 0.035, abs(distance_to_edge - 0.04))) * light_patch;
	ALBEDO = mix(wet_stone.rgb, deep_water.rgb, depth) * (0.90 + 0.20 * mottling);
	EMISSION = reflection_tint.rgb * (0.25 * sheen + 0.10 * rim);
	ROUGHNESS = mix(0.82, 0.19, depth);
	ALPHA = opacity * seepage * (0.30 + 0.40 * depth + 0.13 * rim);
}
