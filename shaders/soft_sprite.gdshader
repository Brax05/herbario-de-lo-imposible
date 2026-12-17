// Luz suave: halos de plantas que brillan y neblina. Se mezcla encima del papel.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
uniform sampler2D tex : source_color, filter_linear, repeat_disable;
uniform vec4 color : source_color = vec4(0.62, 0.92, 0.88, 1.0);
uniform float opacity = 0.5;
uniform float pulse = 0.0;    // velocidad del pulso (0 = fijo)
void fragment() {
	float p = 1.0;
	if (pulse > 0.0) {
		p = 0.72 + 0.28 * sin(TIME * pulse + NODE_POSITION_WORLD.x * 1.7 + NODE_POSITION_WORLD.z);
	}
	float a = texture(tex, UV).a * opacity * p;
	if (a < 0.004) { discard; }
	ALBEDO = color.rgb;
	ALPHA = a;
}
