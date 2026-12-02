extends SceneTree
## Replays a packed library against its baked motion on all six catalogue bodies.

const BODY_NAMES := ["male", "female", "male-slim", "male-fuller", "female-slim", "female-fuller"]
const FPS := 24.0
const BONE_COUNT := 15
const BUDGET := 1048576
const ANGLE_LIMIT := 0.00872665  # 0.5 degrees
const CONTACT_TIMES := {
	"slash": 0.24, "slash_alt": 0.24, "strike_down": 0.24, "punch": 0.24,
	"cast": 0.24, "heal": 0.24, "shoot": 0.18,
}
const METADATA := ["id", "source", "loop", "distance", "travel", "mask", "start", "end", "contact"]

var reference_rests := {}
var reference_hips := Vector3.ZERO
var reference_leg := 0.0
var worst_angle := 0.0


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var input := _argument(args, "--in")
	var output := _argument(args, "--library")
	if input.is_empty() or output.is_empty():
		_finish("usage: -- --in <bake directory> --library <library.res>")
		return
	var file := FileAccess.open(output, FileAccess.READ)
	if file == null or file.get_length() > BUDGET:
		_finish("missing library or size exceeds 1 MiB: " + output)
		return
	var library := ResourceLoader.load(output) as AnimationLibrary
	var entries: Variant = _read_json(input.path_join("index.json"))
	if library == null or not entries is Array or entries.is_empty():
		_finish("expected a packed animation library and nonempty bake index")
		return
	if library.get_animation_list().size() != entries.size():
		_finish("library clip count differs from bake index")
		return

	var baked: Array[Dictionary] = []
	var seen := {}
	for entry in entries:
		if not entry is Dictionary or not entry.get("id", "") is String \
				or not entry.id.is_valid_identifier() or not library.has_animation(entry.id) or seen.has(entry.id):
			_finish("bake index names an invalid, duplicate or missing animation")
			return
		seen[entry.id] = true
		var clip: Variant = _read_json(input.path_join(entry.id + ".json"))
		if not clip is Dictionary or not clip.get("frames") is Array or clip.frames.is_empty():
			_finish("invalid baked frames for " + entry.id)
			return
		for key in METADATA + ["anchor", "fps"]:
			if entry.get(key) != clip.get(key):
				_finish("%s: bake index differs on %s" % [entry.id, key])
				return
		var problem := _check_clip(library.get_animation(entry.id), clip)
		if not problem.is_empty():
			_finish("%s: %s" % [entry.id, problem])
			return
		baked.append(clip)

	for body_name in BODY_NAMES:
		var scene := ResourceLoader.load("res://hero_catalog/%s.glb" % body_name) as PackedScene
		if scene == null:
			_finish("missing imported catalogue body: " + body_name)
			return
		var model := scene.instantiate()
		root.add_child(model)
		var rigs := model.find_children("*", "Skeleton3D", true, false)
		if rigs.size() != 1 or rigs[0].get_bone_count() != BONE_COUNT:
			model.free()
			_finish("%s: expected one catalogue skeleton with 15 bones" % body_name)
			return
		var rig := rigs[0] as Skeleton3D
		var problem := _check_body(model, rig, library, baked)
		model.free()
		if not problem.is_empty():
			_finish("%s: %s" % [body_name, problem])
			return
	print("%d clips × %d bodies; maximum world rotation error %.3f°" %
		[baked.size(), BODY_NAMES.size(), rad_to_deg(worst_angle)])
	_finish("")


func _argument(args: Array, flag: String) -> String:
	var index := args.find(flag)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else ""


func _read_json(path: String) -> Variant:
	var file := FileAccess.open(path, FileAccess.READ)
	return JSON.parse_string(file.get_as_text()) if file != null else null


func _finish(problem: String) -> void:
	if not problem.is_empty():
		printerr(problem)
	quit(0 if problem.is_empty() else 1)


func _vector(values: Array) -> Vector3:
	return Vector3(values[0], values[1], values[2])


func _check_clip(animation: Animation, clip: Dictionary) -> String:
	var expected_loop := Animation.LOOP_LINEAR if clip.loop else Animation.LOOP_NONE
	if clip.fps != FPS or not is_equal_approx(animation.length, clip.frames.size() / FPS) \
			or animation.loop_mode != expected_loop or not is_equal_approx(animation.step, 1.0 / FPS):
		return "unexpected rate, length or loop mode"
	if animation.get_track_count() != BONE_COUNT + 1:
		return "expected 15 rotation tracks and one hip position track"
	for key in METADATA:
		if animation.get_meta(key, "") != clip.get(key, "") \
				and not (clip.get(key) == null and not animation.has_meta(key)):
			return "metadata mismatch: " + key
	var anchor: Variant = clip.get("anchor")
	if anchor != null and animation.get_meta("anchor", "") != _vector(anchor):
		return "seating anchor mismatch"
	var expected_contact: float = CONTACT_TIMES.get(clip.id, -1.0)
	if expected_contact >= 0.0:
		var contact := float(animation.get_meta("contact", -1.0))
		if absf(contact - expected_contact) > 0.030001:
			return "combat contact outside allowed window"
	return ""


func _leg_length(rig: Skeleton3D) -> float:
	var thigh := rig.get_bone_global_rest(rig.find_bone("thigh.R")).origin
	var shin := rig.get_bone_global_rest(rig.find_bone("shin.R")).origin
	var foot := rig.get_bone_global_rest(rig.find_bone("foot.R")).origin
	return thigh.distance_to(shin) + shin.distance_to(foot)


func _check_body(model: Node, rig: Skeleton3D, library: AnimationLibrary,
		baked: Array[Dictionary]) -> String:
	var rests: Array[Quaternion] = []
	for index in BONE_COUNT:
		var rest := rig.get_bone_global_rest(index).basis.get_rotation_quaternion().normalized()
		rests.append(rest)
	var hips := rig.find_bone("hips")
	if hips < 0 or rig.find_bone("thigh.R") < 0 or rig.find_bone("shin.R") < 0 or rig.find_bone("foot.R") < 0:
		return "missing hip or leg bones"
	var hip_origin := rig.get_bone_rest(hips).origin
	var leg_length := _leg_length(rig)
	if reference_rests.is_empty():
		for index in BONE_COUNT:
			reference_rests[rig.get_bone_name(index)] = rests[index]
		reference_hips = hip_origin
		reference_leg = leg_length
	if leg_length <= 0.0 or reference_leg <= 0.0:
		return "invalid leg length"
	var leg_ratio := leg_length / reference_leg
	var factors: Array[Quaternion] = []
	for index in BONE_COUNT:
		var reference: Quaternion = reference_rests.get(rig.get_bone_name(index), Quaternion.IDENTITY)
		factors.append((reference.inverse() * rests[index]).normalized())

	var player := AnimationPlayer.new()
	model.add_child(player)
	player.root_node = NodePath("..")
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	if player.add_animation_library(&"proof", library) != OK:
		return "cannot attach library to skeleton"
	var path := String(model.get_path_to(rig))
	for clip in baked:
		var animation := library.get_animation(clip.id)
		var tracks := _track_map(animation, rig, path)
		if tracks.is_empty():
			return "%s: incorrect skeletal track paths or types" % clip.id
		player.play("proof/" + clip.id)
		for frame in clip.frames:
			var time: float = frame.time
			player.seek(time, true)
			_apply_rest_correction(rig, factors, hips, hip_origin, leg_ratio)
			var expected_hips := hip_origin + (animation.position_track_interpolate(tracks.hips_position, time)
				- reference_hips) * leg_ratio
			if not rig.get_bone_pose_position(hips).is_equal_approx(expected_hips):
				return "%s at %.3f s: incorrect hip track or leg scaling" % [clip.id, time]
			rig.force_update_all_bone_transforms()
			for index in BONE_COUNT:
				var bone := rig.get_bone_name(index)
				var q: Array = frame[bone]
				var delta := Quaternion(q[0], q[1], q[2], q[3]).normalized()
				var expected := (delta * rests[index]).normalized()
				var actual := rig.get_bone_global_pose(index).basis.get_rotation_quaternion().normalized()
				var angle := expected.angle_to(actual)
				if not is_finite(angle) or angle > ANGLE_LIMIT:
					return "%s at %.3f s [%s]: %.3f° exceeds 0.5°" % [clip.id, time, bone, rad_to_deg(angle)]
				worst_angle = maxf(worst_angle, angle)
	return ""


func _track_map(animation: Animation, rig: Skeleton3D, path: String) -> Dictionary:
	var rotations := {}
	var hips_position := -1
	for track in animation.get_track_count():
		var target := animation.track_get_path(track)
		if String(target.get_concatenated_names()) != path or target.get_subname_count() != 1:
			return {}
		var bone := target.get_subname(0)
		var kind := animation.track_get_type(track)
		if kind == Animation.TYPE_ROTATION_3D and rig.find_bone(bone) >= 0 and not rotations.has(bone):
			rotations[bone] = track
		elif kind == Animation.TYPE_POSITION_3D and bone == &"hips" and hips_position == -1:
			hips_position = track
		else:
			return {}
	if rotations.size() != BONE_COUNT or hips_position == -1:
		return {}
	return {"hips_position": hips_position}


func _apply_rest_correction(rig: Skeleton3D, factors: Array[Quaternion], hips: int,
		hip_origin: Vector3, leg_ratio: float) -> void:
	for index in BONE_COUNT:
		var parent := rig.get_bone_parent(index)
		var left := factors[parent].inverse() if parent >= 0 else Quaternion.IDENTITY
		var right := factors[index]
		if not left.is_equal_approx(Quaternion.IDENTITY) or not right.is_equal_approx(Quaternion.IDENTITY):
			var packed := rig.get_bone_pose_rotation(index)
			rig.set_bone_pose_rotation(index, (left * packed * right).normalized())
	if not is_equal_approx(leg_ratio, 1.0) or not hip_origin.is_equal_approx(reference_hips):
		var shift := rig.get_bone_pose_position(hips) - reference_hips
		rig.set_bone_pose_position(hips, hip_origin + shift * leg_ratio)
