// Hologram drawn over a monster while it is being scanned.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back;

uniform float line_y = 0.0;   // world height of the laser
uniform float done_y = 0.0;   // everything below this has been read
uniform vec3 tint : source_color = vec3(0.1, 0.85, 1.0);

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 cell = abs(fract(world * 9.0) - 0.5);
	float grid = step(0.44, max(cell.x, max(cell.y, cell.z)));
	float read = step(world.y, done_y);
	float band = exp(-pow((world.y - line_y) / 0.045, 2.0));
	float stripes = 0.5 + 0.5 * sin(world.y * 110.0 - TIME * 14.0);
	float rim = pow(1.0 - abs(dot(NORMAL, VIEW)), 2.0);
	ALBEDO = tint * (0.07 + rim * 0.6 + read * (grid * 0.45 + stripes * 0.08)) + vec3(0.8, 1.0, 1.0) * band;
	ALPHA = 1.0;
}
