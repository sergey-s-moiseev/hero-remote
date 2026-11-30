shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;

uniform float strength = 0.0;

void fragment() {
	float edge = pow(1.0 - max(0.0, dot(normalize(NORMAL), normalize(VIEW))), 3.3);
	float streak = 0.75 + 0.25 * sin(VERTEX.x * 31.3 + VERTEX.y * 17.4);
	ALBEDO = vec3(0.39, 0.53, 0.60);
	ALPHA = min(0.26, edge * strength * streak);
}
