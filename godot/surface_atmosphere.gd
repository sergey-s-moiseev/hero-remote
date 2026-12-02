extends RefCounted

const SKY_SHADER := preload("res://surface_sky.gdshader")
const RAIN_SHADER := preload("res://surface_rain.gdshader")
const WEATHER_TRANSITION_SECONDS := 10.0
const TICKS_PER_SECOND := 4.0
# Cloud cover, rain intensity and fog strength.
const WEATHER := {
	"clear": Vector3(0.15, 0.0, 0.0),
	"cloudy": Vector3(0.65, 0.0, 0.0),
	"rain": Vector3(0.92, 0.60, 0.0),
	"fog": Vector3(0.75, 0.0, 1.0),
	"storm": Vector3(1.0, 0.96, 0.0),
}
const WIND_BY_WEATHER := {"clear": 0.2, "cloudy": 0.4, "rain": 0.6, "fog": 0.3, "storm": 1.0}
const SUN_PEAK := 64.0
const LIGHT_FLOOR := 6.0
const MOON_DIRECTION := Vector3(-0.72, 0.54, 0.44)
const DAY_COLOR := Color("#fff0de")
const GOLD_COLOR := Color("#ffd9a0")
const HORIZON_COLOR := Color("#ff9666")
const NIGHT_COLOR := Color("#91b4ff")
const FOG_DAY_COLOR := Color("#b4bdb8")
const FOG_NIGHT_COLOR := Color("#435465")
const GROUND_FOG_HEIGHT := 1.4

var sky_material := ShaderMaterial.new()
var rain_material := ShaderMaterial.new()
var rain := ColorRect.new()
var weather_kind := ""
var weather_start := 0.0
var weather_from := Vector3.ZERO
var weather_view := Vector3.ZERO
var next_flash_tick := -1
var flash_end_ms := 0
var wetness := 0.0
var wind := 0.2
var wind_from := 0.2
var last_surface_tick := -1.0


func attach(scene: Node, environment: Environment) -> void:
	var sky := Sky.new()
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	sky_material.shader = SKY_SHADER
	sky.sky_material = sky_material
	environment.sky = sky
	restore_surface_fog(environment)
	var overlay := CanvasLayer.new()
	scene.add_child(overlay)
	rain_material.shader = RAIN_SHADER
	rain.material = rain_material
	rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(rain)
	rain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	rain.hide()


func restore_surface_fog(environment: Environment) -> void:
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_depth_begin = 12.0
	environment.fog_density = 0.0
	environment.fog_height = GROUND_FOG_HEIGHT
	environment.fog_height_density = 0.0
	environment.fog_sky_affect = 0.18


func show_dungeon_fog(environment: Environment, first_person: bool) -> void:
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_depth_begin = 2.0 if first_person else 12.0
	environment.fog_depth_end = 9.0 if first_person else 26.0
	environment.fog_density = 1.0
	environment.fog_height_density = 0.0
	environment.fog_light_color = environment.background_color
	environment.fog_sky_affect = 1.0
	environment.fog_enabled = true


func update_surface(environment: Environment, sun: DirectionalLight3D, tick: float,
		cycle_tick: float, daylight: float, day_cycle: float, night: float,
		weather: Dictionary, less_motion: bool) -> void:
	environment.background_mode = Environment.BG_SKY
	var flash := _update_weather(environment, tick, weather, less_motion)
	var daylight_phase := clampf(cycle_tick / daylight, 0.0, 1.0)
	var night_phase := clampf((cycle_tick - daylight) / (day_cycle - daylight), 0.0, 1.0)
	var heading := deg_to_rad(lerpf(-71.0, 71.0, daylight_phase - smoothstep(0.0, 1.0, night_phase)))
	var elevation := SUN_PEAK * (sin(daylight_phase * PI) - sin(night_phase * PI) *
		(day_cycle - daylight) / daylight)
	var sun_direction := _direction(heading, elevation)
	var twilight := 1.0 - smoothstep(0.0, 10.0, elevation)
	var sky_twilight := twilight * smoothstep(-6.0, -1.0, elevation)
	var clouds := weather_view.x
	sky_material.set_shader_parameter("sun_direction", sun_direction)
	sky_material.set_shader_parameter("night", night)
	sky_material.set_shader_parameter("dusk", sky_twilight)
	sky_material.set_shader_parameter("sun_visibility", smoothstep(-1.5, 0.0, elevation))
	sky_material.set_shader_parameter("weather", clouds)
	sky_material.set_shader_parameter("cloud_shift", 0.0 if less_motion else tick * 0.001)
	var light_direction := _direction(heading, maxf(elevation, LIGHT_FLOOR)).slerp(
		MOON_DIRECTION.normalized(), night)
	sun.look_at_from_position(Vector3.ZERO, -light_direction)
	var warm_color := DAY_COLOR.lerp(GOLD_COLOR, 1.0 - smoothstep(10.0, 30.0, elevation))
	warm_color = warm_color.lerp(HORIZON_COLOR, twilight)
	sun.light_color = DAY_COLOR.lerp(warm_color, 1.0 - clouds).lerp(NIGHT_COLOR, night)
	var day_energy := 0.75 * (0.45 + 0.55 * smoothstep(0.0, 25.0, elevation))
	sun.light_energy = lerpf(day_energy * lerpf(1.0, 0.52, clouds), 0.24, night) + flash * 0.85
	environment.ambient_light_color = Color("#fff3ee").lerp(Color("#93a9ef"), night)
	environment.ambient_light_energy = lerpf(0.35, 0.27, night)
	environment.fog_light_color = FOG_DAY_COLOR.lerp(FOG_NIGHT_COLOR, night)


func _update_weather(environment: Environment, tick: float, weather: Dictionary, less_motion: bool) -> float:
	var kind := String(weather.get("kind", "clear"))
	var since := tick
	if not WEATHER.has(kind):
		kind = "clear"
	elif weather.get("since_tick") != null:
		since = float(weather.since_tick)
	var target: Vector3 = WEATHER[kind]
	var now := Time.get_ticks_msec()
	if weather_kind != kind:
		weather_from = target if weather_kind.is_empty() else weather_view
		wind_from = float(WIND_BY_WEATHER[kind]) if weather_kind.is_empty() else wind
		weather_start = tick
		weather_kind = kind
		next_flash_tick = int(tick) + 60 + posmod(int(since), 55)
		flash_end_ms = 0
	var blend := smoothstep(0.0, WEATHER_TRANSITION_SECONDS * TICKS_PER_SECOND, tick - weather_start)
	weather_view = weather_from.lerp(target, blend)
	wind = lerpf(wind_from, float(WIND_BY_WEATHER[kind]), blend)
	_update_wetness(kind, tick, since)
	rain_material.set_shader_parameter("intensity", weather_view.y * (0.32 if less_motion else 1.0))
	rain.visible = weather_view.y > 0.01
	environment.fog_enabled = weather_view.z > 0.01
	environment.fog_depth_end = lerpf(160.0, 60.0, weather_view.z)
	environment.fog_density = 0.85 * weather_view.z
	environment.fog_height_density = 0.34 * weather_view.z
	if kind != "storm":
		return 0.0
	if tick >= next_flash_tick:
		var strike := int(tick)
		next_flash_tick = strike + 76 + posmod(hash(strike), 85)
		flash_end_ms = now + 120
		if OS.has_feature("web"):
			var delay := 1000 + posmod(hash(strike + 1), 2001)
			JavaScriptBridge.eval("window.parent.postMessage({type:'hero-remote-thunder',delay:%d},location.origin)" % delay)
	return float(not less_motion and now < flash_end_ms)


func _update_wetness(kind: String, tick: float, since: float) -> void:
	var target := 1.0 if kind in ["rain", "storm"] else 0.2 if kind == "fog" else 0.0
	if last_surface_tick < 0.0:
		wetness = minf(target, maxf(0.0, tick - since) / (20.0 * TICKS_PER_SECOND))
	else:
		var step := maxf(0.0, tick - last_surface_tick) / TICKS_PER_SECOND
		wetness = move_toward(wetness, target, step / (20.0 if target > wetness else 60.0))
	last_surface_tick = tick


func _direction(heading: float, elevation: float) -> Vector3:
	var angle := deg_to_rad(elevation)
	var horizontal := cos(angle)
	return Vector3(cos(heading) * horizontal, sin(angle), sin(heading) * horizontal)


func hide_surface(environment: Environment) -> void:
	environment.background_mode = Environment.BG_COLOR
	environment.fog_enabled = false
	environment.fog_height_density = 0.0
	rain.hide()
	weather_kind = ""
	flash_end_ms = 0
