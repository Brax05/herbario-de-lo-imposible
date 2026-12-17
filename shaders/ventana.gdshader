// Ventanas encendidas: se suman sobre la casa cuando oscurece
shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float fuerza = 1.0;

void fragment() {
	vec4 c = texture(tex, UV);
	ALBEDO = c.rgb * c.a * fuerza * 0.8;
}
