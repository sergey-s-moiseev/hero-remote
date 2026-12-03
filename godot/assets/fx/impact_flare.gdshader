shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 tint : source_color = vec4(1.0);
uniform float age = 0.0;
uniform bool circular = false;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1],
		INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 point = UV * 2.0 - 1.0;
	float radius = length(point);
	float fade = pow(max(1.0 - age, 0.0), 1.5);
	float veil = exp(-radius * 5.8);
	float core = pow(max(1.0 - radius, 0.0), 8.0);
	float shaft = exp(-min(abs(point.x), abs(point.y)) * 34.0) * max(1.0 - radius, 0.0);
	float wave = 1.0 - smoothstep(0.02, 0.105, abs(radius - mix(0.14, 0.90, age)));
	ALBEDO = mix(tint.rgb, vec3(1.0, 0.98, 0.90), clamp(core * 1.5 + shaft * 0.36, 0.0, 1.0));
	ALPHA = (veil * 0.72 + core * 0.83 + (circular ? wave * 0.42 : shaft * 0.66 + wave * 0.15)) * fade;
}
