// Lo que se esta construyendo: aparece desde el suelo hacia arriba, con el borde a medio pintar.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float p = 0.0;
void fragment() {
	vec4 c = texture(tex, UV);
	float n = texture(noise_tex, UV * 0.8).r - 0.5;
	float k = smoothstep(-0.04, 0.04, p * 1.3 - 0.15 - (1.0 - UV.y) + n * 0.22);
	ALBEDO = c.rgb;
	ALPHA = c.a * k;
}
