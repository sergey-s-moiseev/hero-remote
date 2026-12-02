// Cellular patterns and a moving pulse inspired by teeeece's CC0 force field.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 tint : source_color = vec4(0.45, 0.81, 1.0, 1.0);
uniform float age : hint_range(0.0, 1.0) = 0.0;
uniform float intensity = 1.0;

void fragment() {
	vec2 tiles = UV * vec2(16.0, 9.0);
	vec2 cell = fract(tiles + vec2(floor(tiles.y) * 0.5, 0.0)) - 0.5;
	vec2 h = abs(cell);
	float edge = max(h.x, h.x * 0.55 + h.y * 0.90);
	float cells = smoothstep(0.40, 0.465, edge);
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.8);
	float sweep = exp(-abs(UV.y - mix(0.76, 0.17, age)) * 23.0);
	float fade = smoothstep(0.0, 0.11, age) * (1.0 - smoothstep(0.46, 1.0, age));
	ALBEDO = mix(tint.rgb, vec3(1.0), min(0.72, rim + sweep * 0.28));
	ALPHA = min(0.7, 0.045 + rim * 0.44 + cells * (0.12 + sweep * 0.42)) * fade * tint.a * intensity;
}
