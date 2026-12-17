// Pintura transparente sobre el papel: multiplica, y aparece como una aguada que se extiende.
shader_type canvas_item;
render_mode blend_mul;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float progress = 1.0;
uniform vec2 origin = vec2(0.66, 0.62);

void fragment() {
	vec3 t = texture(TEXTURE, UV).rgb;
	if (progress < 0.999) {
		vec2 uv = UV * vec2(1.7778, 1.0);
		float n = (texture(noise_tex, uv * 1.3).r - 0.5) * 0.5 + (texture(noise_tex, uv * 6.0).r - 0.5) * 0.12;
		float f = 1.0 - length((UV - origin) * vec2(1.7778, 1.0)) + n;
		float thr = 1.25 - progress * 1.75;
		float k = smoothstep(thr, thr + 0.03, f);
		float orilla = k * (1.0 - smoothstep(thr + 0.02, thr + 0.12, f));
		orilla *= smoothstep(0.0, 0.08, 1.0 - min(t.r, t.b));   // solo donde hay pintura
		t = mix(vec3(1.0), t, k) * mix(vec3(1.0), vec3(0.80, 0.80, 0.72), orilla);
	}
	COLOR = vec4(t, 1.0);
}
