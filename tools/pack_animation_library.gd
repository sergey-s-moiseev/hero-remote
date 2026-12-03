extends SceneTree
## Packs Blender's world-space bone deltas into local Godot animation tracks.

const REFERENCE := "res://hero_catalog/male.glb"
const LIBRARY_BUDGET := 1048576
const FPS := 24.0
const MAX_ROTATION_ERROR := 0.00872665  # 0.5 degrees
const BONES := [
	"hips", "spine", "head", "upper_arm.L", "forearm.L", "hand.L",
	"upper_arm.R", "forearm.R", "hand.R", "thigh.L", "shin.L", "foot.L",
	"thigh.R", "shin.R", "foot.R",
]
const CONTACT_TIMES := {
	"slash": 0.24, "slash_alt": 0.24, "strike_down": 0.24, "punch": 0.24,
	"cast": 0.24, "heal": 0.24, "shoot": 0.18,
}

var error := ""


func _initialize() -> void:
	quit(pack())


func absolute_path(path: String) -> String:
	if path.begins_with("res://") or path.begins_with("user://"):
		return ProjectSettings.globalize_path(path)
	if path.is_absolute_path():
		return path
	return DirAccess.open(".").get_current_dir().path_join(path).simplify_path()


func read_json(path: String) -> Variant:
	var json := JSON.new()
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		error = "cannot open %s: %s" % [path, error_string(FileAccess.get_open_error())]
		return null
	if json.parse(file.get_as_text()) != OK:
		error = "%s:%d: %s" % [path, json.get_error_line(), json.get_error_message()]
		return null
	return json.data


func fail(message: String) -> int:
	printerr(message)
	return 1


func pack() -> int:
	var args := Array(OS.get_cmdline_user_args())
	var input_index := args.find("--in")
	var output_index := args.find("--out")
	if input_index < 0 or output_index < 0 or maxi(input_index, output_index) + 1 >= args.size():
		return fail("usage: -- --in <bake directory> --out <library.res> [--no-compress]")
	var input := absolute_path(args[input_index + 1])
	var output := absolute_path(args[output_index + 1])
	if not output.ends_with(".res"):
		return fail("the animation library output must end with .res")
	var entries: Variant = read_json(input.path_join("index.json"))
	if not entries is Array or entries.is_empty():
		return fail(error if not error.is_empty() else "index.json must contain a nonempty array")
	var reference := load(REFERENCE) as PackedScene
	if reference == null:
		return fail("cannot load the reference body %s; import it first" % REFERENCE)
	var body := reference.instantiate()
	var skeletons := body.find_children("*", "Skeleton3D", true, false)
	if skeletons.size() != 1 or skeletons[0].get_bone_count() != BONES.size():
		body.free()
		return fail("reference body lacks the 15-bone skeleton")
	var skeleton := skeletons[0] as Skeleton3D
	var skeleton_path := String(body.get_path_to(skeleton))
	var rests := {}
	var parents := {}
	for bone in BONES:
		var index := skeleton.find_bone(bone)
		if index < 0:
			body.free()
			return fail("reference body lacks bone %s" % bone)
		var parent := skeleton.get_bone_parent(index)
		parents[bone] = "" if parent == -1 else skeleton.get_bone_name(parent)
		rests[bone] = skeleton.get_bone_global_rest(index).basis.get_rotation_quaternion().normalized()
	var hips_rest := skeleton.get_bone_rest(skeleton.find_bone("hips")).origin
	body.free()

	var library := AnimationLibrary.new()
	for entry in entries:
		if not entry is Dictionary or not String(entry.get("id", "")).is_valid_identifier():
			return fail("invalid clip id in index.json")
		var id := String(entry["id"])
		if library.has_animation(id):
			return fail("%s: duplicate clip id" % id)
		var clip: Variant = read_json(input.path_join(id + ".json"))
		if not clip is Dictionary:
			return fail(error if not error.is_empty() else "%s: expected a JSON object" % id)
		var metadata: Dictionary = clip.duplicate()
		metadata.erase("frames")
		if metadata != entry:
			return fail("%s: clip metadata does not match index.json" % id)
		var animation := make_animation(clip, skeleton_path, rests, parents, hips_rest,
			not args.has("--no-compress"))
		if animation == null:
			return fail("%s: %s" % [id, error])
		if library.add_animation(id, animation) != OK:
			return fail("%s: cannot add clip to library" % id)
	return save_with_budget(library, output)


func make_animation(clip: Dictionary, skeleton_path: String, rests: Dictionary,
		parents: Dictionary, hips_rest: Vector3, compress: bool) -> Animation:
	var frames: Variant = clip.get("frames")
	if not frames is Array or frames.is_empty() or clip.get("fps") != FPS:
		error = "missing frames or source is not at 24 fps"
		return null
	var expected: float = CONTACT_TIMES.get(clip.id, -1.0)
	if expected >= 0.0:
		var contact: Variant = clip.get("contact")
		if not (contact is float or contact is int) or absf(contact - expected) > 0.030001:
			error = "contact must be within 0.03 s of %.2f s" % expected
			return null
	var animation := Animation.new()
	animation.resource_name = clip.id
	animation.length = frames.size() / FPS
	animation.loop_mode = Animation.LOOP_LINEAR if clip.loop else Animation.LOOP_NONE
	animation.step = 1.0 / FPS
	for key in ["id", "loop", "distance", "travel", "mask", "contact", "source", "start", "end"]:
		var value: Variant = clip.get(key)
		if value != null:
			animation.set_meta(key, value)
	var anchor: Variant = clip.get("anchor")
	if anchor != null:
		if not valid_vector(anchor, 3):
			error = "invalid seating anchor"
			return null
		animation.set_meta("anchor", Vector3(anchor[0], anchor[1], anchor[2]))
	for bone in BONES:
		var track := animation.add_track(Animation.TYPE_ROTATION_3D)
		animation.track_set_path(track, NodePath("%s:%s" % [skeleton_path, bone]))
	var hips_track := animation.add_track(Animation.TYPE_POSITION_3D)
	animation.track_set_path(hips_track, NodePath(skeleton_path + ":hips"))

	var previous := {}
	var times: Array[float] = []
	var world_frames: Array[Dictionary] = []
	var last_time := -1.0
	for frame in frames:
		if not frame is Dictionary or not valid_vector(frame.get("hips_t"), 3):
			error = "frame has invalid hip translation"
			return null
		var time := float(frame.get("time", -1.0))
		if not is_finite(time) or time <= last_time or time < 0 or time > animation.length:
			error = "frame times must increase and stay within the clip"
			return null
		times.append(time)
		last_time = time
		var world := {}
		for bone in BONES:
			var delta: Variant = frame.get(bone)
			if not valid_vector(delta, 4):
				error = "frame has invalid rotation for %s" % bone
				return null
			var rotation := Quaternion(delta[0], delta[1], delta[2], delta[3])
			if absf(rotation.length() - 1.0) > 0.0001:
				error = "frame has non-unit rotation for %s" % bone
				return null
			world[bone] = (rotation.normalized() * rests[bone]).normalized()
		world_frames.append(world)
		for track in range(BONES.size()):
			var bone: String = BONES[track]
			var parent: Quaternion = world.get(parents[bone], Quaternion.IDENTITY)
			var local: Quaternion = (parent.inverse() * world[bone]).normalized()
			if previous.has(bone) and local.dot(previous[bone]) < 0.0:
				local = -local
			previous[bone] = local
			animation.rotation_track_insert_key(track, time, local)
		var shift: Array = frame.hips_t
		animation.position_track_insert_key(hips_track, time, hips_rest + Vector3(shift[0], shift[1], shift[2]))

	var optimized := animation.duplicate() as Animation
	optimized.optimize(0.01, 0.0087, 3.0)
	var problem := first_world_error(optimized, times, world_frames, parents)
	if problem.is_empty():
		animation = optimized
	else:
		print("%s: retained original keys (%s)" % [clip.id, problem])
		error = first_world_error(animation, times, world_frames, parents)
		if not error.is_empty():
			return null
	if compress:
		var compressed := animation.duplicate() as Animation
		compressed.compress()
		problem = first_compression_error(animation, compressed, times)
		if problem.is_empty():
			problem = first_world_error(compressed, times, world_frames, parents)
		if problem.is_empty():
			animation = compressed
		else:
			print("%s: retained uncompressed tracks (%s)" % [clip.id, problem])
	return animation


func first_world_error(animation: Animation, times: Array[float], expected: Array[Dictionary],
		parents: Dictionary) -> String:
	for frame in times.size():
		var time := times[frame]
		var world := {}
		for track in BONES.size():
			var bone: String = BONES[track]
			var parent: Quaternion = world.get(parents[bone], Quaternion.IDENTITY)
			var local := animation.rotation_track_interpolate(track, time)
			var actual := (parent * local).normalized()
			var target: Quaternion = expected[frame][bone]
			var angle := actual.angle_to(target)
			if not is_finite(angle) or angle > MAX_ROTATION_ERROR:
				return "world pose %s at %.3f s differs by %.3f°" % [bone, time, rad_to_deg(angle)]
			world[bone] = actual
	return ""


func first_compression_error(original: Animation, compressed: Animation, times: Array[float]) -> String:
	for track in BONES.size():
		for time in times:
			var before := original.rotation_track_interpolate(track, time)
			var after := compressed.rotation_track_interpolate(track, time)
			var angle := before.angle_to(after)
			if not is_finite(angle) or angle > MAX_ROTATION_ERROR:
				return "compression changes %s by %.3f° at %.3f s" % [BONES[track], rad_to_deg(angle), time]
	return ""


func valid_vector(value: Variant, size: int) -> bool:
	if not value is Array or value.size() != size:
		return false
	for component in value:
		if not (component is float or component is int) or not is_finite(float(component)):
			return false
	return true


func byte_size(path: String) -> int:
	var file := FileAccess.open(path, FileAccess.READ)
	return file.get_length() if file else -1


func save_with_budget(library: AnimationLibrary, output: String) -> int:
	if DirAccess.make_dir_recursive_absolute(output.get_base_dir()) != OK:
		return fail("cannot create library output directory")
	var scratch := "%s.%d.res" % [output.get_basename(), Time.get_ticks_usec()]
	var result := ResourceSaver.save(library, scratch)
	if result != OK:
		return fail("cannot save library: %s" % error_string(result))
	var size := byte_size(scratch)
	if size < 0:
		DirAccess.remove_absolute(scratch)
		return fail("cannot measure the packed library")
	if size > LIBRARY_BUDGET:
		DirAccess.remove_absolute(scratch)
		printerr("Clip\tBytes (standalone resource)")
		for name in library.get_animation_list():
			if ResourceSaver.save(library.get_animation(name), scratch) == OK:
				printerr("%s\t%d" % [name, byte_size(scratch)])
				DirAccess.remove_absolute(scratch)
		return fail("library: %d bytes, budget: %d bytes" % [size, LIBRARY_BUDGET])
	result = DirAccess.rename_absolute(scratch, output)
	if result != OK:
		DirAccess.remove_absolute(scratch)
		return fail("cannot publish library: %s" % error_string(result))
	print("%d clips, %d bytes: %s" % [library.get_animation_list().size(), size, output])
	return 0
