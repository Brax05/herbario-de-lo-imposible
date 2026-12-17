// Bordes que se funden a papel blanco, irregulares, con salpicaduras de tinta.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform sampler2D splat_tex : filter_linear;
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);

void fragment() {
	vec2 uv = SCREEN_UV;
	float n = texture(noise_tex, uv * vec2(2.2, 1.3)).r;
	float n2 = texture(noise_tex, uv * vec2(9.0, 5.0) + 0.3).r;
	float n3 = texture(noise_tex, uv * vec2(4.0, 2.3) + 0.6).r;
	vec2 d = abs(uv - 0.5) * 2.0;
	float edge = pow(pow(d.x, 4.0) + pow(d.y * 1.05, 4.0), 0.25);
	float v = smoothstep(0.74, 0.92, edge + (n - 0.5) * 0.34 + (n3 - 0.5) * 0.12 + (n2 - 0.5) * 0.04);
	vec4 s = texture(splat_tex, uv);
	vec3 col = mix(paper.rgb, s.rgb, s.a);
	COLOR = vec4(col, max(v, s.a * 0.9));
}
