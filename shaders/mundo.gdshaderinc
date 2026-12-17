// Tamano del mundo. Igual que MUNDO y DESDE en scripts/terreno.gd y COLOR_M en scripts/main.gd.
const vec2 MUNDO = vec2(1536.0, 960.0);
const vec2 MUNDO_DESDE = vec2(-576.0, -576.0);
const float COLOR_M = 256.0;

// metros -> memoria de lo explorado, terreno, tinte y regiones
vec2 uv_mundo(vec2 m) {
	return (m - MUNDO_DESDE) / MUNDO;
}

// metros -> mascara de color: una ventana de 256 m que se repite (siempre hay una sola vuelta a la vista)
vec2 uv_color(vec2 m) {
	return m / COLOR_M;
}
