shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 tint : source_color = vec4(1.0);
uniform float age : hint_range(0.0, 1.0) = 0.0;
uniform int shape = 0;
uniform bool billboard = true;
uniform float intensity = 1.0;

void vertex() {
	if (billboard) {
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1],
			INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	}
}

float stroke(float distance_to_line, float width) {
	return 1.0 - smoothstep(width, width + 0.025, abs(distance_to_line));
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float radius = length(p);
	float angle = atan(p.y, p.x + 0.00001);
	float life = 1.0 - smoothstep(0.35, 1.0, age);
	float reach = mix(0.34, 0.95, age);
	float corona = stroke(radius - reach, 0.013) * (0.35 + 0.65 * pow(abs(sin(angle * 5.0)), 4.0));
	float core = exp(-radius * radius * 32.0) * (1.0 - age);
	float detail = 0.0;

	if (shape == 1) { // Fire tongues and drifting embers.
		float tongue = angle * 6.0 + 2.4 * radius - age * 6.0;
		detail = pow(0.5 + 0.5 * sin(tongue), 4.0)
			* smoothstep(0.12, 0.35, radius) * (1.0 - smoothstep(reach - 0.24, reach, radius));
		corona *= 0.26;
	} else if (shape == 2) { // Six ridges of ice.
		float facet = abs(sin(angle * 3.0));
		detail = (1.0 - smoothstep(0.055, 0.24, facet)) * smoothstep(0.12, 0.32, radius)
			* (1.0 - smoothstep(reach - 0.08, reach, radius));
		detail += stroke(facet - 0.32 - radius * 0.44, 0.028)
			* smoothstep(0.36, 0.47, radius) * (1.0 - smoothstep(0.72, 0.82, radius)) * life;
		corona *= 0.22;
	} else if (shape == 3) { // Two wave fronts and a band of foam.
		float ripples = radius + 0.018 * sin(angle * 9.0 + age * 7.0);
		detail = stroke(ripples - reach, 0.026) + 0.55 * stroke(ripples - reach * 0.66, 0.018);
		corona = 0.28 * exp(-abs(ripples - reach * 0.82) * 10.0);
		core *= 0.25;
	} else if (shape == 4) { // Forked electrical discharge.
		float bend = sin(p.y * 13.0 + age * 4.0) * 0.12 + sin(p.y * 31.0) * 0.04;
		float bolt = stroke(p.x - bend + p.y * 0.31, 0.015);
		float fork = stroke(p.x + p.y * 0.62 - 0.13, 0.009) * smoothstep(0.0, 0.24, -p.y);
		detail = (bolt + fork * 0.62) * (1.0 - smoothstep(0.50, 0.95, abs(p.y)));
		corona *= 0.18;
	} else if (shape == 5) { // Golden rays and the luminous central point.
		detail = pow(abs(cos(angle * 6.0)), 22.0) * exp(-radius * 2.6)
			* (1.0 - smoothstep(reach - 0.16, reach + 0.08, radius));
		core *= 1.6;
	} else if (shape == 6) { // Leaf-like healing motes.
		float leaf = pow(0.5 + 0.5 * cos(angle * 5.0 - radius * 7.0 - age), 9.0);
		detail = leaf * smoothstep(0.20, 0.38, radius) * (1.0 - smoothstep(reach - 0.2, reach, radius));
		corona *= 0.30;
	} else if (shape == 7) { // Crescent for weapon strikes.
		detail = stroke(length(p + vec2(0.22, 0.13)) - reach, 0.035)
			* (0.35 + 0.65 * smoothstep(-0.35, 0.45, p.x));
		core *= 0.4;
		corona *= 0.24;
	} else if (shape == 8) { // Low-contrast dust and smoke.
		detail = exp(-radius * radius * 5.0) * (0.45 + 0.38 * sin(angle * 7.0 + radius * 14.0));
		core = 0.0;
		corona = 0.0;
	} else { // Arcane rings with short glyph marks.
		float marks = pow(abs(cos(angle * 9.0 + age)), 12.0);
		detail = stroke(radius - reach * 0.76, 0.018) * (0.22 + marks * 0.78);
		detail += stroke(radius - reach * 0.59, 0.009) * 0.44;
	}

	float envelope = (1.0 - smoothstep(0.86, 1.02, radius)) * life;
	float light = min(1.0, core + detail + corona);
	ALBEDO = mix(tint.rgb, vec3(1.0, 0.96, 0.86), clamp(core, 0.0, 0.7));
	ALPHA = light * envelope * tint.a * intensity;
}
