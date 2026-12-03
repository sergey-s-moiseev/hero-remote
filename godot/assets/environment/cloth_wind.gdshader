shader_type spatial;
render_mode cull_disabled;

#include "res://assets/environment/cloth_wind.gdshaderinc"

uniform sampler2D fabric : source_color, filter_linear_mipmap, repeat_enable, hint_default_white;
uniform vec4 tint : source_color = vec4(1.0);
uniform vec4 stripe : source_color = vec4(0.0);
uniform float roughness = 0.9;
uniform float amplitude = 0.25;
uniform vec2 height_span = vec2(0.0, 1.0);
uniform int attachment = 0;

void vertex() {
	float loose;
	vec3 direction;
	if (attachment == 0) {
		loose = 1.0 - smoothstep(height_span.x, height_span.y, VERTEX.y);
		direction = vec3(0.16, 0.10, 1.0);
	} else if (attachment == 3) {
		loose = smoothstep(0.05, 1.0, UV.x);
		direction = vec3(0.06, 0.08, 1.0);
	} else {
		float hem = attachment == 1 ? UV.y : abs(UV.y * 2.0 - 1.0);
		loose = smoothstep(0.06, 0.38, hem)
			* smoothstep(0.57, 1.0, max(hem, 0.8 * abs(UV.x * 2.0 - 1.0)));
		direction = vec3(0.04, 1.0, 0.12);
	}
	VERTEX += flutter_offset(loose, UV, MODEL_MATRIX[3].xz, TIME, amplitude, direction);
}

void fragment() {
	float band = 1.0 - smoothstep(0.076, 0.092, abs(UV.y - 0.70));
	ALBEDO = mix(tint.rgb, stripe.rgb, stripe.a * band) * texture(fabric, UV).rgb;
	ROUGHNESS = roughness;
}
