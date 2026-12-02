shader_type spatial;

uniform sampler2D skin_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 skin_scale = vec3(1.0);
uniform bool painted_face = false;
uniform float surface_roughness = 0.72;

void fragment() {
	vec3 texel = texture(skin_texture, UV).rgb;
	float strength = 1.0;
	if (painted_face) {
		// Keep light eye whites and dark pupil details in the painted face texture.
		float midtones = smoothstep(0.08, 0.25, texel.r) * (1.0 - smoothstep(0.70, 0.90, texel.r));
		strength = midtones;
	}
	ALBEDO = texel * mix(vec3(1.0), skin_scale, strength);
	ROUGHNESS = surface_roughness;
}
