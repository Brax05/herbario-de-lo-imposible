// Aguada de noche, atardecer y lluvia. Se dibuja en chico (scripts/cielo.gd) y despues multiplica la escena. Los fuegos, faroles, ventanas y plantas abren claros.
shader_type canvas_item;
render_mode blend_disabled, unshaded;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 tinte = vec3(1.0);
uniform float aspecto = 1.7778;
uniform int cuantas = 0;
uniform vec4 luces[14];        // centro en pantalla (xy), radio en altos de pantalla, fuerza (negativa = luz fria)
uniform vec2 corre = vec2(0.0);       // el papel se mueve con la camara

void fragment() {
	vec2 p = UV * vec2(aspecto, 1.0);
	float n = texture(noise_tex, (p + corre) * 0.55).r - 0.5;
	// la noche no es pareja: pigmento que se junta
	vec3 c = tinte * (1.0 + n * 0.22 * (1.0 - tinte.r));
	float calida = 0.0, fria = 0.0;
	for (int i = 0; i < cuantas; i++) {
		vec4 l = luces[i];
		float d = length((p - l.xy * vec2(aspecto, 1.0)) * vec2(1.0, 1.22)) / l.z + n * 0.32;
		// tres escalones blandos, como capas de aguada
		float k = smoothstep(1.0, 0.86, d) * 0.34 + smoothstep(0.78, 0.60, d) * 0.33 + smoothstep(0.50, 0.28, d) * 0.33;
		if (l.w > 0.0) { calida = max(calida, k * l.w); } else { fria = max(fria, k * -l.w); }
	}
	c = mix(c, vec3(0.74, 0.97, 0.98), fria);
	c = mix(c, vec3(1.0, 0.94, 0.80), calida);
	COLOR = vec4(min(c, vec3(1.0)), 1.0);
}
