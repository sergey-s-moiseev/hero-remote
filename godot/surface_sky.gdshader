shader_type sky;

uniform vec3 sun_direction = vec3(0.8, 0.36, -0.48);
uniform float night;
uniform float dusk;
uniform float weather;
uniform float cloud_shift;

float hash_cell(vec2 cell) {
	return fract(sin(dot(cell, vec2(127.1, 311.7))) * 43758.5453);
}

float soft_noise(vec2 point) {
	vec2 cell = floor(point);
	vec2 blend = fract(point);
	blend = blend * blend * (3.0 - 2.0 * blend);
	return mix(mix(hash_cell(cell), hash_cell(cell + vec2(1.0, 0.0)), blend.x),
		mix(hash_cell(cell + vec2(0.0, 1.0)), hash_cell(cell + vec2(1.0)), blend.x), blend.y);
}

void sky() {
	vec3 ray = EYEDIR;
	float height = smoothstep(-0.08, 0.72, ray.y);
	vec3 horizon = mix(vec3(0.74, 0.86, 0.83), vec3(0.11, 0.17, 0.29), night);
	vec3 zenith = mix(vec3(0.27, 0.58, 0.81), vec3(0.025, 0.045, 0.12), night);
	horizon = mix(horizon, vec3(0.93, 0.55, 0.35), dusk * (1.0 - weather * 0.65));
	horizon = mix(horizon, vec3(0.44, 0.52, 0.57), weather * 0.65);
	zenith = mix(zenith, vec3(0.23, 0.32, 0.43), weather * 0.65);
	vec3 color = mix(horizon, zenith, height);
	if (!AT_CUBEMAP_PASS && ray.y > -0.06) {
		float sun_dot = dot(ray, sun_direction);
		float glow = pow(max(0.0, sun_dot), 20.0) * (1.0 - night) * (1.0 - weather * 0.7);
		float disc = smoothstep(0.9985, 0.9993, sun_dot) * (1.0 - night);
		color += vec3(0.28, 0.17, 0.07) * glow;
		color = mix(color, vec3(1.0, 0.91, 0.64), disc);
		vec2 cloud_uv = ray.xz * 3.7 / max(0.32, ray.y + 0.36) + vec2(cloud_shift, 0.0);
		float cloud = soft_noise(cloud_uv) * 0.72 + soft_noise(cloud_uv * 2.2 + 3.8) * 0.28;
		float coverage = smoothstep(0.69 - weather * 0.32, 0.8 - weather * 0.30, cloud);
		coverage *= smoothstep(-0.06, 0.16, ray.y);
		vec3 lit_cloud = mix(vec3(0.95, 0.95, 0.89), vec3(0.69, 0.76, 0.77), weather);
		lit_cloud = mix(lit_cloud, vec3(0.96, 0.71, 0.55), dusk * (1.0 - weather));
		lit_cloud = mix(lit_cloud, vec3(0.15, 0.21, 0.34), night);
		color = mix(color, lit_cloud, coverage);
	}
	COLOR = color;
}
