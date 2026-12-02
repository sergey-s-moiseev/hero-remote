global uniform float weather_wind;
global uniform float cloth_motion;

vec3 flutter_offset(float loose, vec2 point, vec2 world_anchor, float time, float amplitude, vec3 direction) {
	float phase = dot(world_anchor, vec2(0.38, 0.21));
	float slow_wave = sin(time * 2.9 - point.x * 5.4 + point.y * 4.2 + phase);
	float ripple = sin(time * 7.8 + point.x * 12.5 - point.y * 8.1 + phase * 1.2);
	float storm = smoothstep(0.42, 1.0, weather_wind);
	float bend = (0.28 + 0.48 * slow_wave + (0.12 + 0.24 * storm) * ripple)
		* amplitude * weather_wind * cloth_motion * loose * loose;
	return direction * bend;
}
