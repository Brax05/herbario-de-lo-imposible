// Pincel dibujado: la punta se tine con el pigmento que esta pintando y brilla humeda.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_opaque, depth_test_disabled;
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D tip_tex : filter_linear_mipmap, repeat_disable;
uniform vec4 pigment : source_color = vec4(0.47, 0.58, 0.31, 1.0);
uniform float load = 1.0;      // cuanta pintura tiene cargada
void fragment() {
	vec4 c = texture(tex, UV);
	if (c.a < 0.1) { discard; }
	float t = texture(tip_tex, UV).r;
	vec3 wet = c.rgb / 0.62 * pigment.rgb * mix(0.75, 1.0, load);
	// brillo humedo en el lado de la luz
	float shine = smoothstep(0.38, 0.30, UV.x) * smoothstep(0.75, 0.85, UV.y) * 0.25 * load;
	vec3 col = mix(c.rgb, wet + shine, t);
	ALBEDO = col;
	ALPHA = c.a;
}
