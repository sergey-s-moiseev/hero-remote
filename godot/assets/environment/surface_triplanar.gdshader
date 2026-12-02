shader_type spatial;

uniform sampler2DArray atlas : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D source : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grain_pattern : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D painted_brick : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0);
uniform vec4 plaster_tint : source_color = vec4(1.0);
uniform bool textured = false;
uniform bool repeat_grain = false;
uniform bool baked_facade = false;
uniform bool drip_line = false;
uniform float tile = 0.0;
uniform float roof_tile = 4.0;
uniform float grain_scale = 0.52;
uniform float grain_strength = 1.0;
uniform float roughness = 0.88;

varying vec3 world_at;
varying vec3 world_normal;

void vertex() {
	world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float grain(vec2 uv, float index) {
	if (repeat_grain) {
		return texture(grain_pattern, uv).r;
	}
	return texture(atlas, vec3(uv, index)).r;
}

void fragment() {
	vec3 base = tint.rgb * (textured ? texture(source, UV).rgb : vec3(1.0));
	float material_tile = tile;
	vec3 n = normalize(world_normal);
	if (baked_facade) {
		float high = max(base.r, max(base.g, base.b));
		float low = min(base.r, min(base.g, base.b));
		float bright = dot(base, vec3(0.21, 0.72, 0.07));
		float roof = step(0.38, n.y) * step(0.34, world_at.y);
		float plaster = step(0.32, bright) * (1.0 - step(0.44, high - low)) * (1.0 - roof);
		float timber = (1.0 - plaster) * (1.0 - roof) * step(0.13, high - low);
		base *= mix(vec3(1.0), plaster_tint.rgb, plaster * 0.44);
		material_tile = mix(mix(tile, 3.0, timber), roof_tile, roof);
	}
	vec3 p = world_at * grain_scale;
	vec3 w = pow(abs(n), vec3(5.0));
	w /= max(dot(w, vec3(1.0)), 0.001);
	float texture_grain = dot(w, vec3(grain(p.zy, material_tile), grain(p.xz, material_tile), grain(p.xy, material_tile)));
	float weathering = 1.0;
	if (drip_line) {
		float stains = texture(atlas, vec3(p.xz * 0.65, 2.0)).r;
		float edge = 0.55 + 2.0 * (stains - 0.86);
		weathering = mix(0.56, 1.0, smoothstep(edge - 0.16, edge + 0.11, world_at.y));
	}
	float modulation = repeat_grain ? 1.0 + 0.82 * (texture_grain - 0.71) : mix(0.68, 1.16, texture_grain);
	modulation = mix(1.0, modulation, grain_strength);
	ALBEDO = base * modulation * weathering;
	if (drip_line) {
		vec3 wall = texture(painted_brick, p.zy).rgb * w.x
			+ texture(painted_brick, p.xz).rgb * w.y
			+ texture(painted_brick, p.xy).rgb * w.z;
		ALBEDO = mix(ALBEDO, wall * 1.32, 0.88) * mix(0.78, 1.0, weathering);
	}
	ROUGHNESS = roughness;
	SPECULAR = 0.34;
}
