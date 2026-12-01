shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 tint : source_color = vec4(1.0);
uniform int pattern = 0;
uniform float assembly = 0.0;

float spark(vec2 point, vec2 center, vec2 size) {
	return 1.0 - smoothstep(0.0, 1.0, length((point - center) / size));
}

void fragment() {
	vec2 point = UV * 2.0 - 1.0;
	float light = 0.0;
	if (pattern == 0) {
		light = 0.49 * (1.0 - smoothstep(0.025, 0.088, abs(length(point) - 0.77)));
	} else if (pattern == 1) {
		for (int index = 0; index < 5; index++) {
			float position = float(index) * 0.22;
			light += spark(point, vec2(position - 0.44, fract(TIME * 0.32 + position) - 0.5),
				vec2(0.018, 0.24)) * 0.40;
		}
	} else if (pattern == 2) {
		for (int index = 0; index < 3; index++) {
			float angle = TIME + float(index) * 2.0944;
			vec2 orbit = vec2(cos(angle) * 0.64, sin(angle) * 0.28 + 0.53);
			vec2 delta = abs(point - orbit) / vec2(0.089, 0.13);
			light += (1.0 - smoothstep(0.19, 0.53, abs(delta.x + delta.y - 1.0))) * 0.53;
		}
	} else if (pattern == 3) {
		for (int index = 0; index < 7; index++) {
			float seed = float(index) * 1.618;
			float rise = fract(TIME * 0.23 + seed);
			light += spark(point, vec2(sin(seed + rise * 0.9) * 0.77, rise * 1.76 - 0.92),
				vec2(0.067, 0.080)) * 0.56 * sin(rise * 3.14159);
		}
	} else if (pattern == 4) {
		for (int index = 0; index < 3; index++) {
			float age = fract(TIME * 0.80 + float(index) / 3.0);
			light += spark(point, vec2(age * 1.1 - 0.53, 0.12 * sin(age * 4.0)),
				vec2(0.37, 0.65)) * 0.21 * (1.0 - age);
		}
	} else {
		for (int index = 0; index < 4; index++) {
			float age = fract(TIME * 0.65 + float(index) / 4.0);
			float side = index % 2 == 0 ? 0.28 : -0.28;
			vec2 footprint = vec2(side, age * 1.7 - 0.78);
			light += spark(point, footprint, vec2(0.101, 0.18)) * (1.0 - age) * 0.49;
		}
	}
	if (assembly > 0.0) {
		float column = (1.0 - smoothstep(0.02, 0.19 + 0.30 * assembly, abs(point.x)));
		light += assembly * column * 0.70 + spark(point, vec2(0.0), vec2(0.92)) * assembly * assembly * 0.38;
	}
	ALBEDO = tint.rgb;
	ALPHA = clamp(light, 0.0, 1.0);
}
