extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const ActorPerformance = preload("res://actor_performance.gd")
const FIXTURE_PATH := "res://assets/animation_bench.json"
const RENDER_SIZE := Vector2i(1280, 800)
const WARMUP_FRAMES := 120
const SAMPLE_FRAMES := 600
const WALK_SPEED := 1.5
const GRID_SPACING := 1.35
const WORK := ["write", "hammer", "pull", "sweep", "chop", "dig", "scan", "pray", "inspect"]

var _mode := ""
var _actors: Array[HeroAvatar] = []
var _label := Label.new()
var _clock := 0.0
var _frame := 0
var _start_usec := 0
var _process_ms := 0.0
var _setup_ms := 0.0


static func fixture() -> Dictionary:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(FIXTURE_PATH))
	return data if data is Dictionary else {}


static func configure_render_target(window: Window) -> void:
	window.content_scale_size = RENDER_SIZE
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	window.content_scale_factor = 1.0
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT


func setup(mode: String, rows: Array, center: Vector3, hero: HeroAvatar) -> void:
	_mode = mode
	process_priority = -1
	if rows.size() != 25:
		push_error("Animation benchmark requires exactly 25 character looks.")
		set_process(false)
		return
	for index in rows.size():
		var row: Dictionary = rows[index]
		var actor: HeroAvatar
		if index == 0:
			actor = hero
		else:
			actor = HeroAvatar.new()
			add_child(actor)
		actor.configure(row.gender, row.equipment, row.equipment_details, false, row.appearance)
		var cell := 12 if index == 0 else (index - 1 if index <= 12 else index)
		actor.position = center + Vector3((cell % 5 - 2) * GRID_SPACING, 0.0, (floori(cell / 5.0) - 2) * GRID_SPACING)
		actor.rotation.y = 0.16
		var activity := "combat"
		var context := {"actor_id": row.id, "role": row.role}
		if index in range(1, 13):
			activity = "walk"
			actor.gait_phase = float(index) / 12.0
		elif index in range(13, 22):
			activity = WORK[index - 13]
		elif index == 22 or index == 23:
			activity = "sit"
			actor.set_seated(true)
		elif index == 24:
			activity = "sleep"
			actor.set_anchor(Vector3.ZERO, 0.0)
		actor.set_activity(activity, context)
		_actors.append(actor)
	var mixing := 0
	for actor in _actors:
		mixing += int(actor.uses_mixamo())
	_build_hud()
	if mixing != (25 if mode == "bench" else 0):
		_label.text = "Замер недоступен · Mixamo %d/25" % mixing
		push_error("Animation benchmark mode mismatch: %s, %d Mixamo actors." % [mode, mixing])
		set_process(false)
		if OS.get_cmdline_user_args().has("--animation-bench-quit"):
			get_tree().quit(1)
		return
	print("ANIMATION_BENCH_READY ", JSON.stringify({"mode": mode, "actors": _actors.size(), "mixamo": mixing}))


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	var theme_box := StyleBoxFlat.new()
	theme_box.bg_color = Color("#19232aee")
	theme_box.content_margin_left = 12
	theme_box.content_margin_right = 12
	theme_box.content_margin_top = 10
	theme_box.content_margin_bottom = 10
	panel.add_theme_stylebox_override("panel", theme_box)
	layer.add_child(panel)
	var content := VBoxContainer.new()
	panel.add_child(content)
	_label.text = "%s · разогрев" % _mode
	content.add_child(_label)
	if OS.has_feature("web"):
		var presets := HBoxContainer.new()
		content.add_child(presets)
		for mode in ["bench", "bench-legacy"]:
			var button := Button.new()
			button.text = "Mixamo" if mode == "bench" else "Legacy"
			button.pressed.connect(_open_preset.bind(mode))
			presets.add_child(button)


func _open_preset(mode: String) -> void:
	JavaScriptBridge.eval("""
		const preset = new URL(location.href);
		preset.searchParams.set('animation', %s);
		location.assign(preset);
	""" % JSON.stringify(mode))


func _process(delta: float) -> void:
	if _actors.size() != 25:
		return
	_clock += delta
	for index in _actors.size():
		var actor := _actors[index]
		if index == 0:
			actor.animate(delta, 0.0, 0.0, "attack", fposmod(_clock, ActorPerformance.ROUND_TIME))
		elif index <= 12:
			actor.animate(delta, WALK_SPEED * delta, WALK_SPEED, "idle", 1.0)
		else:
			actor.animate(delta, 0.0, 0.0, "idle", 1.0)
			if index == 22 or index == 23:
				actor.sit_at_table(_clock, Vector3.ZERO, false)
			elif index == 24 and not actor.uses_mixamo():
				actor.present(Vector3.ZERO, -PI / 2.0)
	_frame += 1
	if _frame == WARMUP_FRAMES:
		_start_usec = Time.get_ticks_usec()
	elif _frame > WARMUP_FRAMES and _frame <= WARMUP_FRAMES + SAMPLE_FRAMES:
		_process_ms += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
		_setup_ms += RenderingServer.get_frame_setup_time_cpu()
		if _frame == WARMUP_FRAMES + SAMPLE_FRAMES:
			_finish()


func _finish() -> void:
	var process := _process_ms / SAMPLE_FRAMES
	var setup := _setup_ms / SAMPLE_FRAMES
	var fps := 1000000.0 * SAMPLE_FRAMES / maxi(Time.get_ticks_usec() - _start_usec, 1)
	_label.text = "%s · %d кадров\nCPU %.2f мс (процесс %.2f + подготовка %.2f) · %.2f кадр/с" % [
		_mode, SAMPLE_FRAMES, process + setup, process, setup, fps]
	var size := get_viewport().get_texture().get_size()
	var display := DisplayServer.get_name()
	var target_valid := Vector2i(size) == RENDER_SIZE and display != "headless"
	if not target_valid and display != "headless":
		_label.text += "\nРазмер буфера %d × %d · замер недействителен" % [size.x, size.y]
	var result := {"mode": _mode, "actors": _actors.size(), "warmup_frames": WARMUP_FRAMES, "frames": SAMPLE_FRAMES,
		"process_ms": process, "setup_ms": setup, "cpu_ms": process + setup, "fps": fps,
		"width": size.x, "height": size.y, "target_valid": target_valid, "display": display,
		"renderer": RenderingServer.get_current_rendering_method()}
	print("ANIMATION_BENCH_RESULT ", JSON.stringify(result))
	if OS.get_cmdline_user_args().has("--animation-bench-quit"):
		get_tree().quit(0 if target_valid or display == "headless" else 1)
