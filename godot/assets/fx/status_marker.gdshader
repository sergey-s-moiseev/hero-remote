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
	float radius = length(point);
	float ring = 1.0 - smoothstep(0.028, 0.085, abs(radius - 0.81));
	float glint = pow(abs(cos(atan(point.y, point.x + 0.00001) * 4.0)), 14.0);
	float ground = (1.0 - smoothstep(0.80, 0.91, radius)) * 0.54;
	ALBEDO = mix(vec3(0.037, 0.029, 0.022), tint.rgb, max(fill, ring * (0.42 + glint * 0.58)));
	ALPHA = max(ground, max(fill, ring * .76));
}
