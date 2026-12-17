// Charco de luz cian en el suelo (plantas que brillan). Se suma encima de la acuarela.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, shadows_disabled;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 color : source_color = vec4(0.42, 0.95, 0.85, 1.0);
uniform float strength = 0.35;
uniform float pulse = 2.0;
void fragment() {
	vec2 c = UV - 0.5;
	vec2 wp = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz;
	float n = texture(noise_tex, wp * 0.5 + TIME * 0.02).r;
	float r = length(c) * 2.0 + (n - 0.5) * 0.35;
	float a = pow(clamp(1.0 - r, 0.0, 1.0), 1.8);
	float p = 0.75 + 0.25 * sin(TIME * pulse + NODE_POSITION_WORLD.x * 1.7 + NODE_POSITION_WORLD.z);
	// anillo un poco mas brillante, como pigmento que se seca en el borde
	float ring = smoothstep(0.55, 0.7, r) * (1.0 - smoothstep(0.7, 0.85, r)) * 0.35;
	ALBEDO = color.rgb * (a + ring) * strength * p;
}
