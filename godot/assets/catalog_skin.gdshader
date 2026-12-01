shader_type spatial;

uniform sampler2D skin_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 skin_scale = vec3(1.0);
uniform bool painted_face = false;
uniform float surface_roughness = 0.72;
uniform vec4 eyes;
uniform float blink = 0.0;
uniform vec2 mouth;
uniform float jaw = 0.0;

vec3 shade_lid(vec3 texel, vec2 point, vec2 eye, float width) {
	vec2 offset = point - eye;
	float region = 1.0 - smoothstep(0.82, 1.16, length(offset / vec2(width, 0.016)));
	float seam = (1.0 - smoothstep(0.0008, 0.002, abs(offset.y + 0.001)))
		* (1.0 - smoothstep(width * 0.53, width * 0.84, abs(offset.x)));
	vec2 skin_uv = (vec2(point.x, eye.y - 0.018) + vec2(0.145, -0.755)) / vec2(0.29, 0.275);
	vec3 skin = texture(skin_texture, skin_uv).rgb;
	return mix(texel, skin * (1.0 - 0.70 * seam), blink * region);
}

void fragment() {
	vec3 texel = texture(skin_texture, UV).rgb;
	float strength = 1.0;
	if (painted_face) {
		vec2 point = UV * vec2(0.29, 0.275) + vec2(-0.145, 0.755);
		if (blink > 0.001) {
			texel = shade_lid(texel, point, eyes.xy, 0.028);
			texel = shade_lid(texel, point, eyes.zw, 0.024);
		}
		if (jaw > 0.01) {
			vec2 shape = (point - mouth + vec2(0.0, 0.002 * jaw)) /
				vec2(0.020 + jaw * 0.006, 0.0015 + jaw * 0.0055);
			float opening = 1.0 - smoothstep(0.65, 1.0, length(shape));
			texel = mix(texel, vec3(0.075, 0.022, 0.016), opening * jaw);
		}
		// Keep light eye whites and dark pupil details in the painted face texture.
		float midtones = smoothstep(0.08, 0.25, texel.r) * (1.0 - smoothstep(0.70, 0.90, texel.r));
		strength = midtones;
	}
	ALBEDO = texel * mix(vec3(1.0), skin_scale, strength);
	ROUGHNESS = surface_roughness;
}
