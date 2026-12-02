shader_type canvas_item;
render_mode unshaded;

uniform float intensity;

float rain_layer(vec2 uv, vec2 grid, float speed) {
	vec2 point = vec2(uv.x + uv.y * 0.21, uv.y) * grid;
	float column = floor(point.x);
	point.y -= TIME * speed + fract(sin(column * 71.1) * 137.8) * 45.0;
	vec2 cell = floor(point);
	vec2 offset = fract(point);
	float seed = fract(sin(dot(cell, vec2(45.61, 81.13))) * 1334.12);
	float line = 1.0 - smoothstep(0.018, 0.056, abs(offset.x - (0.18 + seed * 0.64)));
	return line * smoothstep(0.2, 0.68, offset.y) * (1.0 - smoothstep(0.7, 0.91, offset.y))
		* step(seed, intensity * 0.74);
}

void fragment() {
	float drops = rain_layer(UV, vec2(83.0, 15.0), 25.0) + rain_layer(UV, vec2(51.0, 10.0), 16.0) * 0.44;
	COLOR = vec4(0.77, 0.88, 1.0, drops * intensity * 0.39);
}
