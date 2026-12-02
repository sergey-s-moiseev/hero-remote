class_name PoseMixer
extends RefCounted

enum Priority { WORK = 1, TALK = 2, ROUND = 3 }
enum Base { IDLE, STANCE, GAIT }

const Set = preload("res://assets/animation_set.gd")
const LIBRARY_PATH := "res://assets/animations/animation_library.res"
const LIBRARY_NAME := &"mix"
const OVERLAY_REQUEST := "parameters/overlay/request"
const OVERLAY_ACTIVE := "parameters/overlay/active"
const VARIATION_REQUEST := "parameters/variation/request"
const VARIATION_ACTIVE := "parameters/variation/active"

var _tree: AnimationTree
var _library: AnimationLibrary
var _stance := AnimationNodeAnimation.new()
var _gait := AnimationNodeAnimation.new()
var _variation_clip := AnimationNodeAnimation.new()
var _overlay_clip := AnimationNodeAnimation.new()
var _variation := AnimationNodeOneShot.new()
var _overlay := AnimationNodeOneShot.new()
var _rng := RandomNumberGenerator.new()

var _base := Base.IDLE
var _base_clip := &""
var _base_weight := 0.0
var _target_base := Base.IDLE
var _target_clip := &""
var _target_weight := 0.0
var _walk_rate := 1.0
var _stride_clip := &""
var _stride_model_scale := 0.0
var _seconds_per_meter := 0.0
var _stance_parameter := 0.0
var _gait_parameter := 0.0
var _rate_parameter := 1.0

var _overlays: Dictionary = {}
var _current: Dictionary = {}
var _overlay_serial := 0
var _overlay_elapsed := 0.0
var _overlay_fading := false

var _variations: Array = []
var _variation_masks: Dictionary = {}
var _night := false
var _variations_enabled := true
var _variation_wait := 0.0


func configure(player: AnimationPlayer, library: AnimationLibrary = null, actor_seed := 0) -> bool:
	if is_instance_valid(_tree) or not player or not player.is_inside_tree():
		return false
	var animation_root := player.get_node_or_null(player.root_node)
	if not animation_root:
		return false
	if library == null:
		if player.has_animation_library(LIBRARY_NAME):
			library = player.get_animation_library(LIBRARY_NAME)
		elif ResourceLoader.exists(LIBRARY_PATH):
			library = load(LIBRARY_PATH) as AnimationLibrary
	if library == null or not library.has_animation(Set.BASE_STANCE):
		return false
	if player.has_animation_library(LIBRARY_NAME):
		if player.get_animation_library(LIBRARY_NAME) != library:
			return false
	elif player.add_animation_library(LIBRARY_NAME, library) != OK:
		return false
	_library = library
	_rng.seed = actor_seed
	_reset_variation_timer()

	var idle := AnimationNodeAnimation.new()
	for node in [idle, _stance, _gait, _variation_clip, _overlay_clip]:
		node.animation = _qualified(Set.BASE_STANCE)
	var idle_clip := library.get_animation(Set.BASE_STANCE)
	for track in idle_clip.get_track_count():
		var path := idle_clip.track_get_path(track)
		if path.get_subname_count() == 0:
			continue
		var bone := String(path.get_subname(0))
		if bone in ["spine", "head"] or bone.begins_with("upper_arm.") \
				or bone.begins_with("forearm.") or bone.begins_with("hand."):
			_overlay.set_filter_path(path, true)
			_variation.set_filter_path(path, true)
	_variation.fadein_time = Set.TRANSITIONS["variation"].x
	_variation.fadeout_time = Set.TRANSITIONS["variation"].y
	var graph := AnimationNodeBlendTree.new()
	graph.add_node(&"idle_clip", idle)
	graph.add_node(&"stance_clip", _stance)
	graph.add_node(&"stance", AnimationNodeBlend2.new())
	graph.add_node(&"gait_clip", _gait)
	graph.add_node(&"walk_rate", AnimationNodeTimeScale.new())
	graph.add_node(&"gait", AnimationNodeBlend2.new())
	graph.add_node(&"variation_clip", _variation_clip)
	graph.add_node(&"variation", _variation)
	graph.add_node(&"overlay_clip", _overlay_clip)
	graph.add_node(&"overlay_rate", AnimationNodeTimeScale.new())
	graph.add_node(&"overlay", _overlay)
	graph.connect_node(&"stance", 0, &"idle_clip")
	graph.connect_node(&"stance", 1, &"stance_clip")
	graph.connect_node(&"walk_rate", 0, &"gait_clip")
	graph.connect_node(&"gait", 0, &"stance")
	graph.connect_node(&"gait", 1, &"walk_rate")
	graph.connect_node(&"variation", 0, &"gait")
	graph.connect_node(&"variation", 1, &"variation_clip")
	graph.connect_node(&"overlay_rate", 0, &"overlay_clip")
	graph.connect_node(&"overlay", 0, &"variation")
	graph.connect_node(&"overlay", 1, &"overlay_rate")
	graph.connect_node(&"output", 0, &"overlay")

	player.stop()
	_tree = AnimationTree.new()
	_tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_tree.tree_root = graph
	player.add_child(_tree)
	_tree.anim_player = _tree.get_path_to(player)
	_tree.root_node = _tree.get_path_to(animation_root)
	_tree.active = true
	return true


func set_base(stance := &"", gait := &"", speed := 0.0, model_scale := 1.0, gait_weight := 1.0) -> void:
	if _library and gait_weight > 0.0 and _library.has_animation(gait):
		_target_base = Base.GAIT
		_target_clip = gait
		_target_weight = clampf(gait_weight, 0.0, 1.0)
		if _stride_clip != gait or _stride_model_scale != model_scale:
			var animation := _library.get_animation(gait)
			var stride := float(animation.get_meta("distance", 0.0)) * model_scale
			_seconds_per_meter = animation.length / stride if stride > 0.0 else 0.0
			_stride_clip = gait
			_stride_model_scale = model_scale
		var limits := Set.WALK_RATE_RANGE
		_walk_rate = clampf(speed * _seconds_per_meter, limits.x, limits.y) if _seconds_per_meter > 0.0 else 1.0
	elif _library and _library.has_animation(stance):
		_target_base = Base.STANCE
		_target_clip = stance
		_target_weight = 1.0
	else:
		_target_base = Base.IDLE
		_target_clip = &""
		_target_weight = 0.0


func stance_weight() -> float:
	return _base_weight if _base == Base.STANCE else 0.0


func idle_weight() -> float:
	return 1.0 if _base == Base.IDLE else 1.0 - _base_weight


func has_stance_anchor() -> bool:
	return _base == Base.STANCE and _library.get_animation(_base_clip).has_meta("anchor")


func stance_anchor() -> Vector3:
	if _base != Base.STANCE:
		return Vector3.ZERO
	var clip := _library.get_animation(_base_clip)
	return clip.get_meta("anchor", Vector3.ZERO)


func set_variations(clips: Array, masks: Dictionary = {}, at_night := false, enabled := true) -> void:
	_variations = clips
	_variation_masks = masks
	_night = at_night
	_variations_enabled = enabled


# Persistent overlays remain requested while a higher priority owns the layer.
# A finite clip can repeat at an interval measured from the previous start.
func set_overlay(priority: Priority, clip: StringName, mask := &"", speed := 1.0, repeat_seconds := 0.0) -> void:
	if not _library or not _library.has_animation(clip):
		clear_overlay(priority)
		return
	var previous: Dictionary = _overlays.get(priority, {})
	if (previous.get("persistent", false) and previous.clip == clip and previous.mask == mask
			and previous.speed == speed and previous.repeat == repeat_seconds):
		return
	_request_overlay(priority, clip, mask, speed, true, repeat_seconds, 0.0)


# Replaces the previous one-shot even when the next round uses the same clip.
func play_overlay(priority: Priority, clip: StringName, mask := &"", speed := 1.0, duration := 0.0) -> void:
	if _library and _library.has_animation(clip):
		_request_overlay(priority, clip, mask, speed, false, 0.0, duration)


func clear_overlay(priority: Priority) -> void:
	_overlays.erase(priority)


func active_overlay() -> StringName:
	if not is_instance_valid(_tree) or not _tree.get(OVERLAY_ACTIVE):
		return &""
	return _current.get("clip", &"")


func overlay_priority() -> int:
	return int(_current.get("priority", 0)) if active_overlay() != &"" else 0


func advance(delta: float) -> void:
	if not is_instance_valid(_tree):
		return
	_update_base(delta)
	_update_overlay()
	_update_variation(delta)
	_tree.advance(delta)
	_overlay_elapsed += delta


func _qualified(clip: StringName) -> StringName:
	return StringName(String(LIBRARY_NAME) + "/" + String(clip))


func has_clip(clip: StringName) -> bool:
	return _library != null and _library.has_animation(clip)


func _base_transition() -> Vector2:
	if _base == Base.GAIT:
		return Set.TRANSITIONS["gait"]
	return Set.TRANSITIONS["aim" if _base_clip == &"aim" else "anchored_stance"]


func _update_base(delta: float) -> void:
	# Fade the old base layer fully to idle before fading in a different one.
	# Only two locomotion clips can contribute alongside the two overlay layers.
	var remaining := delta
	if (_base != _target_base or _base_clip != _target_clip) and _base_weight > 0.0:
		var fade_out := _base_transition().y
		remaining = maxf(0.0, remaining - _base_weight * fade_out)
		_base_weight = move_toward(_base_weight, 0.0, delta / fade_out)
	if _base_weight == 0.0 and (_base != _target_base or _base_clip != _target_clip):
		_base = _target_base
		_base_clip = _target_clip
		if _base == Base.STANCE:
			_stance.animation = _qualified(_base_clip)
		elif _base == Base.GAIT:
			_gait.animation = _qualified(_base_clip)
	if _base == _target_base and _base_clip == _target_clip and _base != Base.IDLE:
		var transition := _base_transition()
		var fade := transition.x if _target_weight > _base_weight else transition.y
		_base_weight = move_toward(_base_weight, _target_weight, remaining / fade)
	var stance_weight := _base_weight if _base == Base.STANCE else 0.0
	var gait_weight := _base_weight if _base == Base.GAIT else 0.0
	if stance_weight != _stance_parameter:
		_stance_parameter = stance_weight
		_tree.set("parameters/stance/blend_amount", stance_weight)
	if gait_weight != _gait_parameter:
		_gait_parameter = gait_weight
		_tree.set("parameters/gait/blend_amount", gait_weight)
	if _base == Base.GAIT and _base_clip == _target_clip and _walk_rate != _rate_parameter:
		_rate_parameter = _walk_rate
		_tree.set("parameters/walk_rate/scale", _walk_rate)


func _request_overlay(priority: Priority, clip: StringName, mask: StringName, speed: float,
		persistent: bool, repeat_seconds: float, duration: float) -> void:
	_overlay_serial += 1
	_overlays[priority] = {"priority": priority, "clip": clip, "mask": mask, "speed": speed,
		"persistent": persistent, "repeat": repeat_seconds, "duration": duration, "serial": _overlay_serial}


func _resolved_mask(clip: StringName, mask: StringName) -> StringName:
	return mask if mask != &"" else StringName(_library.get_animation(clip).get_meta("mask", "all"))


func _fire_overlay(request: Dictionary) -> void:
	var transition: Vector2 = Set.TRANSITIONS["round" if request.priority == Priority.ROUND else "overlay_loop"]
	_overlay.fadein_time = transition.x
	_overlay.fadeout_time = transition.y
	_overlay.filter_enabled = _resolved_mask(request.clip, request.mask) == &"upper"
	_overlay_clip.animation = _qualified(request.clip)
	_tree.set("parameters/overlay_rate/scale", request.speed)
	_tree.set(OVERLAY_REQUEST, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	_current = request
	_overlay_elapsed = 0.0
	_overlay_fading = false


func _update_overlay() -> void:
	var playing: bool = _tree.get(OVERLAY_ACTIVE)
	if not _current.is_empty():
		var expired := float(_current.duration) > 0.0 and _overlay_elapsed >= float(_current.duration)
		if not _current.persistent and (expired or not playing):
			var pending: Dictionary = _overlays.get(_current.priority, {})
			if pending.get("serial") == _current.serial:
				_overlays.erase(_current.priority)
		if _overlay_fading and not playing:
			_current = {}
	for priority in [Priority.ROUND, Priority.TALK, Priority.WORK]:
		var request: Dictionary = _overlays.get(priority, {})
		if request.is_empty():
			continue
		if request.serial != _current.get("serial") or (not playing and _overlay_elapsed >= float(request.repeat)):
			_fire_overlay(request)
		return
	if playing and not _overlay_fading:
		_tree.set(OVERLAY_REQUEST, AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)
		_overlay_fading = true


func _reset_variation_timer() -> void:
	_variation_wait = _rng.randf_range(Set.VARIATION_INTERVAL.x, Set.VARIATION_INTERVAL.y)


func _update_variation(delta: float) -> void:
	var allowed: bool = (_variations_enabled and not _variations.is_empty() and _overlays.is_empty()
		and not _tree.get(OVERLAY_ACTIVE) and _target_base != Base.GAIT
		and (_target_base == Base.IDLE or _target_clip == &"sit_idle")
		and (_base == Base.IDLE or _base_clip == &"sit_idle"))
	if not allowed:
		if _tree.get(VARIATION_ACTIVE):
			_tree.set(VARIATION_REQUEST, AnimationNodeOneShot.ONE_SHOT_REQUEST_ABORT)
		return
	if _tree.get(VARIATION_ACTIVE):
		return
	_variation_wait -= delta
	if _variation_wait > 0.0:
		return
	_reset_variation_timer()
	var options := _variations.duplicate()
	if _night and &"yawn" in options:
		for extra in range(1, int(Set.NIGHT_YAWN_WEIGHT)):
			options.append(&"yawn")
	var clip := StringName(options[_rng.randi_range(0, options.size() - 1)])
	if _library.has_animation(clip):
		_variation_clip.animation = _qualified(clip)
		_variation.filter_enabled = _resolved_mask(clip, _variation_masks.get(clip, &"")) == &"upper"
		_tree.set(VARIATION_REQUEST, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
