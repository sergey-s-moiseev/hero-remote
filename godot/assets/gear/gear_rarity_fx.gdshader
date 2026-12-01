shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D effect_atlas : filter_linear, repeat_disable;
uniform vec4 quality_color : source_color = vec4(1.0);
uniform bool legendary = false;
uniform bool less_motion = false;
uniform bool has_atlas = false;
uniform float phase = 0.0;
uniform float halo_scale = 1.0;
uniform bool sparks = true;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1],
			INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

float spark(vec2 point, vec2 center, float radius) {
	vec2 sample_uv = (point - center) / (2.0 * radius) + 0.5;
	if (any(lessThan(sample_uv, vec2(0.0))) || any(greaterThan(sample_uv, vec2(1.0)))) {
		return 0.0;
	}
	vec2 atlas_uv = (vec2(1.0, 449.0) + sample_uv * vec2(62.0, 54.0)) / 512.0;
	return texture(effect_atlas, atlas_uv).a;
}

void fragment() {
	vec2 point = UV * 2.0 - 1.0;
	float distance_to_center = length(point);
	float halo = legendary ? (1.0 - smoothstep(0.0, 1.0, distance_to_center)) * 0.18 * halo_scale : 0.0;
	float light = 0.0;
	if (has_atlas && !less_motion && sparks && legendary) {
		for (int index = 0; index < 3; index++) {
			float angle = TIME * 1.35 + float(index) * 2.0944 + phase;
			vec2 orbit = vec2(cos(angle), sin(angle) * 0.61) * 0.56;
			light += spark(point, orbit, 0.17) * 0.57;
		}
	} else if (has_atlas && !less_motion && sparks) {
		float interval = 2.0 + phase * 0.25;
		float age = mod(TIME + phase, interval);
		float pulse = smoothstep(0.0, 0.065, age) * (1.0 - smoothstep(0.12, 0.34, age));
		light = spark(point, vec2(0.27, -0.18), 0.25) * pulse * 0.70;
	}
	ALBEDO = quality_color.rgb;
	ALPHA = min(1.0, light + halo);
}
