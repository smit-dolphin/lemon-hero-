shader_type spatial;
render_mode cull_disabled, unshaded;

uniform vec3 foam_color : source_color = vec3(0.82, 0.90, 0.86);
uniform vec3 water_color : source_color = vec3(0.20, 0.36, 0.35);
uniform float speed = 1.9;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void fragment() {
	vec2 uv = UV;
	float t = TIME * speed;
	// Vertical streaks racing down the fall.
	float n = vnoise(vec2(uv.x * 7.0, uv.y * 2.2 - t * 1.4)) * 0.55;
	n += vnoise(vec2(uv.x * 15.0 + 2.0, uv.y * 4.0 - t * 2.3)) * 0.30;
	n += vnoise(vec2(uv.x * 31.0, uv.y * 7.0 - t * 3.1)) * 0.15;
	vec3 col = mix(water_color, foam_color, smoothstep(0.34, 0.78, n));
	float side = smoothstep(0.0, 0.16, uv.x) * smoothstep(0.0, 0.16, 1.0 - uv.x);
	float ends = smoothstep(1.0, 0.86, uv.y) * smoothstep(0.0, 0.05, uv.y);
	ALBEDO = col * 0.9;
	ALPHA = side * ends * 0.94;
}
