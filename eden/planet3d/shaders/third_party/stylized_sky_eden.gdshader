shader_type sky;
// Derived from gdquest-demos/godot-4-stylized-sky (sky/stylized_sky.gdshader, commit 8b7168395a), MIT for code,
// see LICENSE.godot-4-stylized-sky. Its Voronoi star field is by Inigo Quilez (MIT, 2013). Kept: the two-colour
// gradient, the sun scatter at the horizon, the Voronoi stars. Removed: clouds, high clouds, shooting stars and the
// sun/moon sprite, because they need the demo's textures, which are CC-BY-NC-SA and are not used here.
// Changed for EDEN: "up" is the observer's up on a small planet (`up_dir`) instead of +Y; day and night colours are
// mixed by `day` (set by main.gd); a flat sun disc; colours from the first-garden palette (pale stone, teal) and the
// night palette (indigo, silver) of docs/EDEN_WORLD.md section 6.

uniform float day : hint_range(0.0, 1.0) = 1.0;
uniform vec3 up_dir = vec3(1.0, 0.0, 0.0);
uniform vec3 day_top : source_color = vec3(0.36, 0.66, 0.72);
uniform vec3 day_bottom : source_color = vec3(0.86, 0.90, 0.84);
uniform vec3 night_top : source_color = vec3(0.03, 0.03, 0.10);
uniform vec3 night_bottom : source_color = vec3(0.10, 0.10, 0.24);
uniform vec3 sun_scatter : source_color = vec3(0.95, 0.62, 0.38);
uniform float stars_intensity : hint_range(0.0, 5.0, 0.1) = 2.0;

vec3 hash(vec3 x) {
	x = vec3(dot(x, vec3(127.1, 311.7, 74.7)), dot(x, vec3(269.5, 183.3, 246.1)), dot(x, vec3(113.5, 271.9, 124.6)));
	return fract(sin(x) * 43758.5453123);
}

vec3 voronoi(in vec3 x) {
	vec3 p = floor(x);
	vec3 f = fract(x);
	float id = 0.0;
	vec2 res = vec2(100.0);
	for (int k = -1; k <= 1; k++)
	for (int j = -1; j <= 1; j++)
	for (int i = -1; i <= 1; i++) {
		vec3 b = vec3(float(i), float(j), float(k));
		vec3 r = vec3(b) - f + hash(p + b);
		float d = dot(r, r);
		if (d < res.x) {
			id = dot(p + b, vec3(1.0, 57.0, 113.0));
			res = vec2(d, res.x);
		} else if (d < res.y) {
			res.y = d;
		}
	}
	return vec3(sqrt(res), abs(id));
}

void sky() {
	float h = dot(EYEDIR, normalize(up_dir));
	float horizon_mask = abs(h);
	vec3 top = mix(night_top, day_top, day);
	vec3 bottom = mix(night_bottom, day_bottom, day);
	vec3 sky_color = mix(bottom, top, clamp(h, 0.0, 1.0));
	// sunset band: strongest when the sun is near the horizon
	float dusk = day * (1.0 - day) * 4.0;
	sky_color = clamp(sky_color + sun_scatter * (1.0 - horizon_mask) * dusk * 0.6, 0.0, 1.0);
	// stars, fading out by day (twinkle removed so that a frame depends only on the time of day)
	vec2 stars = voronoi(EYEDIR * 25.0).xz;
	float star = smoothstep(0.05, 0.0, stars.x) * step(0.55, fract(stars.y * 0.137));
	sky_color += vec3(0.85, 0.88, 1.0) * star * stars_intensity * (1.0 - day);
	if (LIGHT0_ENABLED) {
		float c = dot(EYEDIR, LIGHT0_DIRECTION);
		sky_color = mix(sky_color, vec3(1.0, 0.96, 0.86) * 2.0, smoothstep(0.9990, 0.9993, c));
	}
	COLOR = sky_color;
}
