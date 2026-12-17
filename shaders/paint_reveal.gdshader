// Revelado a pinceladas: la imagen aparece como una aguada que se expande, con borde mojado.
// mode 0: muestra la textura donde ya se pinto (papel en lo demas)
// mode 1: cubre con papel (transicion) y deja un borde de pigmento
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float progress = 1.0;
uniform float mode = 0.0;
uniform vec2 origin = vec2(0.5, 0.5);
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 edge_col : source_color = vec4(0.48, 0.31, 0.63, 1.0);
uniform float aspect = 1.7778;

void fragment() {
	vec2 uv = UV;
	float n1 = texture(noise_tex, uv * vec2(aspect, 1.0) * 1.3).r;
	float n2 = texture(noise_tex, uv * vec2(aspect, 1.0) * 5.0 + vec2(0.4, 0.1)).r;
	float d = length((uv - origin) * vec2(aspect, 1.0)) / (aspect * 0.62);
	float field = 1.0 - d * 0.75 + (n1 - 0.5) * 0.55 + (n2 - 0.5) * 0.12;   // 1 en el centro
	float thr = 1.0 - progress * 1.35;
	float k = smoothstep(thr - 0.02, thr + 0.03, field);
	float edge = smoothstep(thr - 0.02, thr + 0.01, field) * (1.0 - smoothstep(thr + 0.01, thr + 0.07, field));
	if (mode < 0.5) {
		vec4 t = texture(TEXTURE, uv);
		vec3 col = mix(paper.rgb, t.rgb, k);
		col *= mix(vec3(1.0), vec3(0.82, 0.78, 0.76), edge * 0.9);
		COLOR = vec4(col, t.a);
	} else {
		vec3 col = mix(paper.rgb, paper.rgb * mix(vec3(1.0), edge_col.rgb, 0.55), edge);
		COLOR = vec4(col, max(k, edge) );
	}
}
