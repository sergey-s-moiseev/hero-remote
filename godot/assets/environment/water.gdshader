shader_type spatial;
render_mode cull_disabled;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 deep_water : source_color = vec4(0.16, 0.42, 0.46, 1.0);
uniform vec4 shallow_water : source_color = vec4(0.34, 0.60, 0.52, 1.0);
uniform vec4 shore_foam : source_color = vec4(0.67, 0.81, 0.69, 1.0);
uniform vec4 wet_shore : source_color = vec4(0.31, 0.34, 0.22, 1.0);
uniform float flow_velocity = 0.18;
uniform bool river = true;
uniform bool vessel = false;
uniform bool sea = false;

varying vec2 map_position;

void vertex() {
	map_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float edge = clamp(UV.y, 0.0, 1.0);
	float time = TIME * flow_velocity;
	vec2 world = map_position * (vessel ? vec2(1.85, 2.35) : vec2(0.32, 0.43));
	vec2 flow = river ? vec2(UV.x * 0.45 - time, UV.y * 2.2) : world - vec2(time, time * 0.36);
	float wash = texture(grain, flow).r;
	float detail = texture(grain, flow * 2.28 + vec2(0.41, time * 0.24)).r;
	float highlight = smoothstep(0.53, 0.65, wash - detail * 0.18) * (1.0 - edge * 0.4);
	float depths = vessel ? wash * 0.35 : smoothstep(0.28, 0.91, edge + (wash - 0.45) * 0.23);
	float foam = vessel ? 0.0 : smoothstep(0.70, 0.89, edge) * (1.0 - smoothstep(0.92, 1.0, edge));
	foam *= smoothstep(0.34, 0.67, texture(grain, flow * vec2(3.8, 1.15)).r);
	vec3 water = mix(deep_water.rgb, shallow_water.rgb, depths);
	water *= 0.88 + 0.24 * wash;
	float reflection = vessel ? smoothstep(0.45, 0.63, wash - 0.13 * detail) * 0.36 : highlight * 0.26;
	water = mix(water, shore_foam.rgb, clamp(reflection + foam * 0.76, 0.0, 0.85));
	if (sea) {
		float depth = UV.y;
		vec2 at = map_position;
		float swell = texture(grain, vec2(at.x * 0.14 - time, at.y * 0.20)).r;
		float cap = smoothstep(0.53, 0.65, swell) * smoothstep(0.36, 0.70, wash);
		float surf = 1.0 - smoothstep(0.10, 0.83, abs(depth - 0.54 - sin(at.y * 0.73 + time * 8.0) * 0.32));
		surf *= smoothstep(0.27, 0.68, texture(grain, vec2(at.y * 0.19 - time, depth * 0.32)).r);
		vec3 sea_color = mix(shallow_water.rgb, deep_water.rgb, smoothstep(0.15, 13.0, depth));
		water = mix(sea_color * (0.91 + 0.16 * detail + 0.15 * (swell - 0.45)), shore_foam.rgb,
			clamp(0.15 * cap + 0.84 * surf, 0.0, 0.79));
		edge = 0.0;
		reflection = cap * 0.19;
	}
	ALBEDO = vessel ? water : mix(water, wet_shore.rgb, smoothstep(0.87, 1.0, edge + (texture(grain, map_position * 1.12).r - 0.5) * 0.11));
	ROUGHNESS = vessel ? 0.27 : 0.32 + 0.40 * edge;
	SPECULAR = 0.30;
	EMISSION = water * (0.09 + reflection * (vessel ? 0.46 : 0.10));
}
