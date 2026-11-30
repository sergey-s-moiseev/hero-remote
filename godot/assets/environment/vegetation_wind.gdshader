shader_type spatial;

global uniform float weather_wind;
uniform sampler2D painted_texture : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 painted_color : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float bend = 1.0;

void vertex() {
	vec2 anchor = MODEL_MATRIX[3].xz;
	float weight = max(VERTEX.y, 0.0);
	float gust = sin(TIME * 2.1 + dot(anchor, vec2(0.43, 0.61)));
	VERTEX.xz += vec2(0.068, 0.032) * gust * weight * bend * weather_wind;
}

void fragment() {
	ALBEDO = painted_color.rgb * texture(painted_texture, UV).rgb;
	ROUGHNESS = roughness;
}
