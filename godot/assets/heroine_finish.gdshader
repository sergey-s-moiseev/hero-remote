shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D sculpt_texture : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D face_reference : source_color, filter_linear_mipmap, repeat_disable;
uniform bool use_face_reference = false;
uniform vec3 skin_scale = vec3(1.0);
uniform vec4 cloth_color : source_color = vec4(0.0);
uniform vec4 pants_color : source_color = vec4(0.0);
uniform vec4 hem_color : source_color = vec4(0.0);

float feather(vec2 position, vec2 center, vec2 radius) {
	return 1.0 - smoothstep(0.45, 1.0, length((position - center) / radius));
}

void fragment() {
	vec3 paint = texture(sculpt_texture, UV).rgb;
	float height = UV2.x * 2.0;
	float horizontal = 0.5 - UV2.y;
	float side = abs(horizontal);
	if (use_face_reference) {
		vec2 point = vec2(side, height);
		float eyes = feather(point, vec2(0.045, 1.700), vec2(0.024, 0.019));
		float mouth = feather(point, vec2(0.0, 1.632), vec2(0.035, 0.020));
		vec2 reference_uv = vec2(0.5 + horizontal / 0.266, (1.818 - height) / 0.239);
		vec3 detail = texture(face_reference, reference_uv).rgb;
		paint = mix(paint, mix(paint, detail, 0.9), max(eyes, mouth));
	}
	float above_collar = smoothstep(1.36, 1.46, height);
	float at_hands = smoothstep(0.24, 0.30, side) * (1.0 - smoothstep(1.02, 1.10, height));
	float warm = smoothstep(0.025, 0.12, paint.r - paint.g);
	float skin = max(above_collar, at_hands) * warm * smoothstep(0.14, 0.42, paint.r);
	vec3 finish = mix(paint, paint * skin_scale, skin);
	float teal = smoothstep(-0.018, 0.035, max(paint.g, paint.b) - paint.r);
	float shirt_height = smoothstep(0.99, 1.08, height) * (1.0 - smoothstep(1.43, 1.54, height));
	float trouser_height = smoothstep(0.31, 0.40, height) * (1.0 - smoothstep(0.97, 1.06, height));
	float trim = warm * smoothstep(0.10, 0.24, paint.r) * shirt_height * (1.0 - skin);
	float brightness = dot(paint, vec3(0.2126, 0.7152, 0.0722));
	float detail = 0.50 + 1.9 * brightness;
	finish = mix(finish, cloth_color.rgb * detail, shirt_height * teal * cloth_color.a);
	finish = mix(finish, pants_color.rgb * detail, trouser_height * (1.0 - at_hands) * pants_color.a);
	finish = mix(finish, hem_color.rgb * detail, trim * hem_color.a * 0.85);
	ALBEDO = finish;
	ROUGHNESS = mix(0.91, 0.78, skin);
	SPECULAR = mix(0.16, 0.23, skin);
}
