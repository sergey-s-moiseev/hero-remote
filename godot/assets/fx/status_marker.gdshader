shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform int symbol = 0;
uniform vec4 tint : source_color;

void fragment() {
	vec2 point = UV * 2.0 - 1.0;
	vec2 axis = abs(point);
	float shape = pow(axis.x, 0.64) + pow(axis.y, 0.64) - 0.81;
	if (symbol == 1) {
		shape = min(max(axis.x - 0.24, axis.y - 0.65), max(axis.x - 0.65, axis.y - 0.24));
	} else if (symbol == 2) {
		shape = axis.x + axis.y - 0.68;
	} else if (symbol == 3) {
		shape = max(axis.x * 1.57 - point.y * 0.67 - 0.47, point.y - 0.53);
	}
	float edge = max(fwidth(shape), 0.02);
	float fill = 1.0 - smoothstep(-edge, edge, shape);
	ALBEDO = mix(vec3(0.058, 0.035, 0.047), tint.rgb, fill);
	ALPHA = 1.0 - smoothstep(0.10 - edge, 0.10 + edge, shape);
}
