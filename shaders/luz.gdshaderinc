// Luz compartida: la sombra de copas se calcula igual en el suelo y en los personajes,
// asi Malva se oscurece justo cuando pisa una zona de sombra.
float copa_en(sampler2D ruido, vec2 xz) {
	return smoothstep(0.52, 0.64, textureLod(ruido, xz * 0.032 + vec2(0.13, 0.57), 0.0).r);
}
