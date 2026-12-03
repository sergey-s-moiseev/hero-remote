extends Node3D

const RegionalRoster := preload("res://assets/monster_roster.gd")
const ActorScale := preload("res://actor_scale.gd")
const BASE_MODELS := {
	"training": "res://assets/encounters/training.glb",
	"forest": "res://assets/encounters/forest.glb",
	"dungeon": "res://assets/encounters/dungeon.glb",
	"boss": "res://assets/encounters/boss.glb",
	"boar": "res://assets/encounters/boar.glb",
	"fungus": "res://assets/encounters/fungus.glb",
	"sporeling": "res://assets/encounters/sporeling.glb",
	"crawler": "res://assets/encounters/crawler.glb",
	"bat": "res://assets/encounters/bat.glb",
	"rat": "res://assets/encounters/rat.glb",
	"seal_guard": "res://assets/encounters/seal_guard.glb",
	"warden": "res://assets/encounters/warden.glb",
	"overseer": "res://assets/encounters/overseer.glb",
	"dwarf_guard": "res://assets/encounters/dwarf_guard.glb",
	"forge_sentinel": "res://assets/encounters/forge_sentinel.glb",
	"bastion_captain": "res://assets/encounters/bastion_captain.glb",
	"furnace_keeper": "res://assets/encounters/furnace_keeper.glb",
	"fortress_castellan": "res://assets/encounters/fortress_castellan.glb",
	"mimic": "res://assets/encounters/mimic.glb",
	"chest": "res://assets/encounters/chest.glb",
}
const GAIT_JOINTS := {
	"thigh.L": "LegL", "thigh.R": "LegR", "shin.L": "ShinL", "shin.R": "ShinR",
	"foot.L": "FootL", "foot.R": "FootR",
}
const ENEMY_EXITS := {
	"beast": Vector3(0.9, 1.2, 1.0),
	"spore": Vector3(0.7, 1.0, 1.2),
	"crawler": Vector3(0.9, 1.0, 0.8),
	"mimic": Vector3(0.7, 1.0, 1.2),
	"humanoid": Vector3(0.9, 1.2, 1.0),
	"training": Vector3(0.6, 0.0, 0.0),
}
const EXIT_FADE := 0.6

static var MODELS := BASE_MODELS.merged(RegionalRoster.MODELS)
static var mixamo_walk: Dictionary

var kind: String
var pose_kind: String
var rarity_scale := 1.0
var lid: Node3D
var opened := false
var body: Node3D
var wings: Array[Node3D] = []
var legs: Array[Node3D] = []
var gait_joints := {}
var tail: Node3D
var slime: Node3D
var time := 0.0
var phase := 0.0
var _walk_phase := 0.0
var _walk_weight := 0.0
var _visual: Node3D
var _placeholder := false
var _pose_parts := {}
var _rest_pose := {}
var _exit_pose := {}
var _exit_base: Transform3D
var _exit_outcome := ""
var _exit_age := -1.0
var _prepared_cue := ""


func _init(model_kind: String) -> void:
	kind = model_kind
	pose_kind = RegionalRoster.POSES.get(kind, kind)
	if mount_model():
		return
	_placeholder = true
	_visual = MeshInstance3D.new()
	var marker := CapsuleMesh.new()
	marker.radius = 0.31
	marker.height = 0.91
	var finish := StandardMaterial3D.new()
	finish.albedo_color = Color("#936954")
	marker.material = finish
	(_visual as MeshInstance3D).mesh = marker
	_visual.position.y = 0.45
	add_child(_visual)


func show_stand_in(show_model: bool) -> void:
	if _placeholder:
		_visual.visible = show_model


func mount_model() -> bool:
	if _visual != null and not _placeholder:
		return true
	var path: String = MODELS[kind]
	if not ResourceLoader.exists(path):
		return false
	if _visual != null:
		remove_child(_visual)
		_visual.queue_free()
	var scene := load(path) as PackedScene
	var visual: Node3D = scene.instantiate()
	_visual = visual
	_placeholder = false
	add_child(visual)
	lid = visual.find_child("Lid", true, false) as Node3D
	body = visual.find_child("Body", true, false) as Node3D
	tail = visual.find_child("Tail", true, false) as Node3D
	if pose_kind == "forest":
		slime = visual.find_child("Torso", true, false) as Node3D
	if pose_kind == "bat":
		for joint in ["WingR", "WingL"]:
			wings.append(visual.find_child(joint, true, false) as Node3D)
	elif pose_kind in ["boar", "rat"]:
		for joint in ["FrontR", "FrontL", "RearL", "RearR"]:
			legs.append(visual.find_child(joint, true, false) as Node3D)
	elif pose_kind == "crawler":
		for index in range(4):
			legs.append(visual.find_child("SpiderR%d" % index, true, false) as Node3D)
			legs.append(visual.find_child("SpiderL%d" % (3 - index), true, false) as Node3D)
	if visual.find_child("ShinL", true, false) != null:
		for track in GAIT_JOINTS:
			gait_joints[track] = visual.find_child(GAIT_JOINTS[track], true, false)
		if mixamo_walk.is_empty():
			mixamo_walk = JSON.parse_string(FileAccess.get_file_as_string("res://assets/meshy_walk.json"))
	for name in ["Head", "Helmet", "Torso", "Trunk", "Lid", "ArmL", "ArmR"]:
		var part := visual.find_child(name, true, false) as Node3D
		if part != null:
			_pose_parts[name] = part
			_rest_pose[part] = part.transform
	for part in legs + wings:
		_rest_pose[part] = part.transform
	if body != null:
		_rest_pose[body] = body.transform
	if pose_kind == "dungeon":
		prepare_telegraph("", 0.0)
	return true


func set_enemy_size(stats: Dictionary) -> void:
	if pose_kind == "training" or not stats.has("level"):
		return
	scale = Vector3.ONE * ActorScale.for_level(float(stats.level)) * lerpf(1.0, rarity_scale, 0.45)


func open_chest() -> void:
	if opened:
		return
	opened = true
	create_tween().tween_property(lid, "rotation:x", -1.1, 0.35).set_trans(Tween.TRANS_QUAD)


func animate_round(delta: float, age: float, distance: float, strike: float) -> void:
	animate_pet(delta, distance, distance / maxf(delta, 0.001), strike)
	if strike > 0.0:
		_set_footwork(lerpf(0.08, 0.68, smoothstep(0.43, 0.86, age)), strike * 0.73)


func reset_round() -> void:
	_walk_weight = 0.0
	_set_footwork(0.0, 0.0)
	prepare_telegraph("", 0.0)


func _set_footwork(step: float, weight: float) -> void:
	for track in gait_joints:
		var joint: Node3D = gait_joints[track]
		if weight <= 0.0:
			joint.quaternion = Quaternion.IDENTITY
			continue
		var frames: Array = mixamo_walk[track]
		var sample := step * (frames.size() - 1)
		var first: Array = frames[int(sample)]
		var second: Array = frames[mini(int(sample) + 1, frames.size() - 1)]
		var a := Quaternion(first[0], first[1], first[2], first[3]).normalized()
		var b := Quaternion(second[0], second[1], second[2], second[3]).normalized()
		joint.quaternion = Quaternion.IDENTITY.slerp(a.slerp(b, fposmod(sample, 1.0)), weight)


func animate_pet(delta: float, distance: float, speed: float, lunge: float) -> void:
	time += delta
	if slime != null:
		slime.scale.y = 1.0 + sin(time * 4.0) * 0.07 - 0.12 * lunge
	var stride := smoothstep(0.08, 1.25, speed)
	if not gait_joints.is_empty():
		_walk_phase = fposmod(_walk_phase + distance / 1.25, 1.0)
		_walk_weight = lerpf(_walk_weight, stride, 1.0 - exp(-delta * 14.0))
		if lunge <= 0.0:
			_set_footwork(_walk_phase, _walk_weight)
	if body == null:
		return
	if not wings.is_empty():
		var angle := sin(time * 12.0) * (0.63 + lunge * 0.16)
		wings[0].rotation.z = -angle
		wings[1].rotation.z = angle
		var rest: Transform3D = _rest_pose[body]
		body.position.y = rest.origin.y + sin(time * 8.0) * 0.09 + 0.11 * stride + lunge * 0.13
		body.rotation.x = -0.25 * lunge
		return
	phase = fposmod(phase + distance * 10.0, TAU)
	for index in range(legs.size()):
		if pose_kind == "crawler":
			var swing := sin(phase + (index % 2) * PI + (index >> 1) * PI)
			var side := -1.0 if index % 2 == 0 else 1.0
			legs[index].rotation.z = side * maxf(0.0, swing) * stride * 0.29
			legs[index].rotation.y = swing * stride * 0.29
		else:
			var side := -1.0 if index % 2 == 0 else 1.0
			legs[index].rotation.x = sin(phase) * side * stride * 0.59
	if pose_kind in ["toad", "worm"]:
		body.rotation.y = sin(time * 5.0 + phase) * (0.12 if pose_kind == "worm" else 0.035)
		if pose_kind == "toad":
			body.position.y = maxf(0.0, sin(phase)) * stride * .24 + lunge * .14
			body.rotation.x = -.19 * lunge
			return
	body.position.y = absf(sin(phase)) * stride * 0.07 + sin(time * 4.0) * 0.014 + lunge * 0.10
	body.rotation.x = 0.04 * sin(time * 2.0) * (1.0 - stride) - lunge * 0.19
	if tail != null:
		tail.rotation.y = sin(time * 6.0) * (0.14 + 0.25 * stride)


func _set_part(name: String, angles: Vector3, offset := Vector3.ZERO, exiting := false) -> void:
	var part: Node3D = _pose_parts.get(name)
	if part != null:
		var baseline: Dictionary = _exit_pose if exiting else _rest_pose
		part.transform = baseline[part]
		part.rotation += angles
		part.position += offset


func prepare_telegraph(cue: String, progress: float) -> void:
	if _placeholder:
		return
	var p := clampf(progress, 0.0, 1.0)
	match pose_kind:
		"dungeon":
			var adjust := sin(PI * clampf(p / 0.62, 0.0, 1.0)) if cue == "guard" else 0.0
			var guard := smoothstep(0.34, 0.88, p) if cue == "guard" else 0.0
			_set_part("Torso", Vector3(0.11 + 0.10 * guard, 0, 0))
			_set_part("Helmet", Vector3(-0.14 * adjust, 0, -0.20 + 0.30 * adjust))
			_set_part("ArmR", Vector3(-1.78 * adjust, 0, 0.34 * adjust))
			_set_part("ArmL", Vector3(0.16 - 0.82 * guard, 0, -0.12 * guard))
		"boar":
			var charge := smoothstep(0.0, 0.64, p) if cue == "charge" else 0.0
			_set_part("Head", Vector3(0.46 * charge, 0, 0), Vector3.DOWN * 0.045 * charge)
			var hoof := legs[0]
			if charge > 0.0:
				body.position.y = -0.055 * charge
				body.rotation.x = 0.12 * charge
				hoof.transform = _rest_pose[hoof]
				hoof.rotation.x += sin(p * TAU * 3.0) * 0.48 * charge
			elif _prepared_cue == "charge":
				hoof.transform = _rest_pose[hoof]
			body.rotation.y = 0.0
			body.rotation.z = 0.0
			body.position.x = 0.0
		"mimic":
			var bite := smoothstep(0.0, 0.78, p) if cue == "bite" else 0.0
			var reveal := smoothstep(0.0, 0.75, p) if cue == "reveal" else 1.0
			var rest: Transform3D = _rest_pose[lid]
			_set_part("Lid", Vector3(-rest.basis.get_euler().x * (1.0 - reveal) - 0.48 * bite, 0, 0))
			_set_part("Trunk", Vector3(0.18 * bite, 0, -0.09 * bite),
				Vector3(0, 0.08 * sin(reveal * PI), 0.12 * bite))
			_set_part("ArmR", Vector3(-0.36 * bite, 0, 0.20 * (1.0 - reveal)))
			_set_part("ArmL", Vector3(-0.36 * bite, 0, -0.20 * (1.0 - reveal)))
	_prepared_cue = cue


func present_combat_motion(windup: float, strike: float, guard: float, recoil: float, skid: float) -> void:
	if _placeholder:
		return
	match pose_kind:
		"dungeon":
			_set_part("Torso", Vector3(0.11 + 0.12 * guard - 0.16 * recoil, 0, 0))
			_set_part("Helmet", Vector3(-0.08 * recoil, 0, -0.20 + 0.14 * recoil))
			_set_part("ArmL", Vector3(0.16 - 0.82 * guard, 0, -0.12 * guard))
		"boar":
			_set_part("Head", Vector3(0.36 * windup + 0.18 * strike - 0.31 * skid, 0.16 * skid, 0),
				Vector3.DOWN * 0.04 * windup)
			body.rotation.y = -0.38 * skid
			body.rotation.z = 0.17 * skid
			body.position.x = 0.16 * skid
		"mimic":
			var rest: Transform3D = _rest_pose[lid]
			_set_part("Lid", Vector3(-0.44 * windup - rest.basis.get_euler().x * strike - 0.16 * recoil, 0, 0))
			_set_part("Trunk", Vector3(0.16 * windup - 0.19 * strike, 0, -0.08 * windup),
				Vector3(0, 0, 0.11 * windup + 0.16 * strike))
			_set_part("ArmR", Vector3(-0.35 * windup - 0.27 * strike, 0, 0))
			_set_part("ArmL", Vector3(-0.35 * windup - 0.27 * strike, 0, 0))


func _exit_group() -> String:
	match pose_kind:
		"rat", "bat", "boar", "toad", "worm":
			return "beast"
		"forest", "fungus", "sporeling":
			return "spore"
		"crawler", "mimic", "training":
			return pose_kind
		_:
			return "humanoid"


func exit_duration(outcome: String) -> float:
	var motion: Vector3 = ENEMY_EXITS[_exit_group()]
	match outcome:
		"defeated":
			return motion.x + (0.0 if pose_kind == "training" else EXIT_FADE)
		"hero_fled":
			return motion.y
		"interrupted":
			return motion.z
	return 0.0


func departure_copy() -> Node3D:
	var copy = get_script().new(kind)
	copy.transform = transform
	copy.rarity_scale = rarity_scale
	copy.opened = opened
	copy.time = time
	copy.phase = phase
	copy._visual.transform = _visual.transform
	for part in _visual.find_children("*", "Node3D", true, false):
		var twin: Node3D = copy._visual.get_node_or_null(_visual.get_path_to(part))
		if twin != null:
			twin.transform = part.transform
	return copy


func animate_exit(outcome: String, age: float, away := Vector3.ZERO) -> bool:
	var duration := exit_duration(outcome)
	if duration <= 0.0:
		return true
	if _placeholder:
		_visual.scale = Vector3.ONE * maxf(0.05, 1.0 - age / duration)
		if age >= duration:
			hide()
		return age >= duration
	var delta := maxf(0.0, age - _exit_age)
	if outcome != _exit_outcome or age < _exit_age:
		delta = 0.0
		_exit_outcome = outcome
		_exit_base = _visual.transform
		_exit_pose.clear()
		for part in _rest_pose:
			_exit_pose[part] = part.transform
	_exit_age = age
	_visual.transform = _exit_base
	var group := _exit_group()
	match outcome:
		"defeated":
			var motion: Vector3 = ENEMY_EXITS[group]
			_pose_defeat(group, clampf(age / motion.x, 0.0, 1.0))
			if pose_kind != "training":
				_visual.scale *= 1.0 - 0.98 * smoothstep(motion.x, duration, age)
		"hero_fled":
			_pose_warning(group, clampf(age / duration, 0.0, 1.0))
		"interrupted":
			var progress := clampf(age / duration, 0.0, 1.0)
			var world_direction := Vector3(away.x, 0, away.z)
			var direction := global_basis.inverse() * world_direction.normalized() if world_direction.length_squared() > 0.0 else Vector3.BACK
			var travel := 0.9 if group in ["spore", "mimic"] else 1.65
			_visual.position += direction * travel * smoothstep(0.0, 1.0, progress)
			_visual.scale *= 1.0 - 0.98 * smoothstep(0.78, 1.0, progress)
			if group == "mimic":
				var rest: Transform3D = _exit_pose[lid]
				_set_part("Lid", Vector3(-rest.basis.get_euler().x, 0, 0), Vector3.ZERO, true)
				_visual.rotation.z += sin(progress * TAU * 2.0) * 0.06
			elif group == "humanoid":
				_set_footwork(fposmod(progress * 2.0, 1.0), 0.62)
			else:
				animate_pet(delta, travel * delta / duration, travel / duration, 0.0)
	if age >= duration and (outcome == "interrupted" or (outcome == "defeated" and pose_kind != "training")):
		hide()
	return age >= duration


func _pose_defeat(group: String, progress: float) -> void:
	var fall := smoothstep(0.0, 0.73, progress)
	var bounce := sin(PI * smoothstep(0.40, 0.84, progress)) * 0.14
	match group:
		"beast":
			_visual.rotation.z += 1.52 * fall
			_visual.position.y += bounce - 0.10 * fall
			if body != null and pose_kind == "bat":
				var rest: Transform3D = _exit_pose[body]
				body.position.y = lerpf(rest.origin.y, 0.25, fall)
		"spore":
			_visual.scale.y *= lerpf(1.0, 0.20, fall)
			_visual.scale.x *= 1.0 + 0.23 * fall
			_visual.scale.z *= 1.0 + 0.23 * fall
		"crawler":
			for index in legs.size():
				var leg := legs[index]
				leg.transform = _exit_pose[leg]
				leg.rotation.z += (-1.0 if index % 2 == 0 else 1.0) * 0.66 * fall
			_visual.rotation.z += PI * fall
			_visual.position.y += bounce + 0.38 * fall
		"mimic":
			var rest: Transform3D = _exit_pose[lid]
			_set_part("Lid", Vector3(-rest.basis.get_euler().x * smoothstep(0.0, 0.25, progress), 0, 0),
				Vector3.ZERO, true)
		"training":
			_visual.rotation.z += sin(progress * TAU * 2.5) * (1.0 - progress) * 0.16
		_:
			_set_part("ArmR", Vector3(-0.95 * fall, 0, -0.33 * fall), Vector3.ZERO, true)
			_set_part("ArmL", Vector3(-0.51 * fall, 0, 0.46 * fall), Vector3.ZERO, true)
			_visual.rotation.z += 1.49 * fall
			_visual.rotation.x -= 0.30 * fall
			_visual.position.y += bounce + 0.12 * fall


func _pose_warning(group: String, progress: float) -> void:
	var accent := sin(PI * progress)
	match group:
		"beast":
			if pose_kind == "boar":
				_set_part("Head", Vector3(0.24 * accent * sin(progress * TAU * 2.0), 0, 0),
					Vector3.ZERO, true)
				var hoof := legs[0]
				hoof.transform = _exit_pose[hoof]
				hoof.rotation.x += sin(progress * TAU * 3.0) * 0.47 * accent
			else:
				_visual.rotation.x -= 0.21 * accent
				_visual.position.y += 0.13 * accent
		"spore":
			_visual.rotation.z += 0.16 * accent * sin(progress * TAU * 2.0)
		"crawler":
			for index in [0, 1]:
				var leg := legs[index]
				leg.transform = _exit_pose[leg]
				leg.rotation.z += (-1.0 if index == 0 else 1.0) * 0.44 * accent
		"mimic":
			_set_part("Lid", Vector3(-0.34 * accent + 0.17 * sin(progress * TAU * 3.0) * accent, 0, 0),
				Vector3.ZERO, true)
		_:
			_set_part("ArmR", Vector3(-0.86 * accent, 0, -0.52 * sin(progress * PI * 2.0) * accent),
				Vector3.ZERO, true)
			_set_part("Torso", Vector3(-0.12 * accent, 0, 0), Vector3.ZERO, true)
