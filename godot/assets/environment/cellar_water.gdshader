shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float ripple_time = 0.0;
uniform vec4 shallows : source_color = vec4(0.29, 0.41, 0.37, 1.0);
uniform vec4 depth_tint : source_color = vec4(0.12, 0.25, 0.26, 1.0);
uniform vec4 sheen_tint : source_color = vec4(0.57, 0.68, 0.62, 1.0);

varying vec2 world_at;

void vertex() {
	world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 flow = world_at * 0.37 + vec2(0.041, -0.022) * ripple_time;
	float swell = texture(grain, flow).r;
	float ripple = texture(grain, world_at * 0.73 + vec2(-0.038, -0.017) * ripple_time).r;
	float next_x = texture(grain, flow + vec2(0.034, 0.0)).r;
	float next_z = texture(grain, flow + vec2(0.0, 0.034)).r;
	vec3 wave = vec3(swell - next_x, 0.0, swell - next_z) * 0.43;
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(wave, 0.0)).xyz);

	float shore_distance = UV.x;
	float basin_depth = smoothstep(0.12, 1.8, shore_distance + 0.32 * (swell - 0.5));
	float wet_edge = smoothstep(0.02, 0.29, shore_distance + 0.15 * (ripple - 0.5));
	float rim = (1.0 - smoothstep(0.025, 0.15, abs(shore_distance - 0.19)))
		* smoothstep(0.44, 0.68, swell);
	float grazing = pow(1.0 - clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0), 2.1);
	float reflection = smoothstep(0.43, 0.68, 0.66 * swell + 0.34 * ripple) * (0.43 + 0.57 * grazing);

	ALBEDO = mix(shallows.rgb, depth_tint.rgb, basin_depth) * (0.84 + 0.26 * ripple);
	ROUGHNESS = mix(0.35, 0.18, basin_depth);
	SPECULAR = 0.66;
	EMISSION = sheen_tint.rgb * (0.19 * reflection + 0.09 * rim);
	ALPHA = wet_edge * (0.37 + 0.25 * basin_depth + 0.09 * reflection + 0.05 * rim);
}
