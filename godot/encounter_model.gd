extends Node3D

const MODELS := {
	"training": preload("res://assets/encounters/training.glb"),
	"forest": preload("res://assets/encounters/forest.glb"),
	"dungeon": preload("res://assets/encounters/dungeon.glb"),
	"boss": preload("res://assets/encounters/boss.glb"),
	"boar": preload("res://assets/encounters/boar.glb"),
	"fungus": preload("res://assets/encounters/fungus.glb"),
	"sporeling": preload("res://assets/encounters/sporeling.glb"),
	"crawler": preload("res://assets/encounters/crawler.glb"),
	"bat": preload("res://assets/encounters/bat.glb"),
	"rat": preload("res://assets/encounters/rat.glb"),
	"seal_guard": preload("res://assets/encounters/seal_guard.glb"),
	"warden": preload("res://assets/encounters/warden.glb"),
	"overseer": preload("res://assets/encounters/overseer.glb"),
	"dwarf_guard": preload("res://assets/encounters/dwarf_guard.glb"),
	"forge_sentinel": preload("res://assets/encounters/forge_sentinel.glb"),
	"bastion_captain": preload("res://assets/encounters/bastion_captain.glb"),
	"furnace_keeper": preload("res://assets/encounters/furnace_keeper.glb"),
	"fortress_castellan": preload("res://assets/encounters/fortress_castellan.glb"),
	"mimic": preload("res://assets/encounters/mimic.glb"),
	"chest": preload("res://assets/encounters/chest.glb"),
}
const GAIT_JOINTS := {
	"thigh.L": "LegL", "thigh.R": "LegR", "shin.L": "ShinL", "shin.R": "ShinR",
	"foot.L": "FootL", "foot.R": "FootR",
}

static var mixamo_walk: Dictionary

var kind: String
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


func _init(model_kind: String) -> void:
	kind = model_kind
	var visual: Node3D = MODELS[kind].instantiate()
	add_child(visual)
	lid = visual.find_child("Lid", true, false) as Node3D
	body = visual.find_child("Body", true, false) as Node3D
	tail = visual.find_child("Tail", true, false) as Node3D
	if kind == "forest":
		slime = visual.find_child("Torso", true, false) as Node3D
	if kind == "bat":
		for joint in ["WingR", "WingL"]:
			wings.append(visual.find_child(joint, true, false) as Node3D)
	elif kind in ["boar", "rat"]:
		for joint in ["FrontR", "FrontL", "RearL", "RearR"]:
			legs.append(visual.find_child(joint, true, false) as Node3D)
	elif kind == "crawler":
		for index in range(4):
			legs.append(visual.find_child("SpiderR%d" % index, true, false) as Node3D)
			legs.append(visual.find_child("SpiderL%d" % (3 - index), true, false) as Node3D)
	if visual.find_child("ShinL", true, false) != null:
		for track in GAIT_JOINTS:
			gait_joints[track] = visual.find_child(GAIT_JOINTS[track], true, false)
		if mixamo_walk.is_empty():
			mixamo_walk = JSON.parse_string(FileAccess.get_file_as_string("res://assets/meshy_walk.json"))


func set_enemy_size(stats: Dictionary) -> void:
	if kind == "training" or not stats.has("level"):
		return
	var level := maxf(1.0, float(stats.level))
	var attack := maxf(0.0, float(stats.get("attack", 0)))
	var health := maxf(0.0, float(stats.get("enemy_max_hp", stats.get("hp", 0))))
	var strength := 0.39 * attack / (attack + 9.0) + 0.29 * health / (health + 48.0)
	var size := 0.83 + 0.70 * (level - 1.0) / (level + 14.0) + strength
	scale = Vector3.ONE * size * lerpf(1.0, rarity_scale, 0.45)


func open_chest() -> void:
	if opened:
		return
	opened = true
	create_tween().tween_property(lid, "rotation:x", -1.1, 0.35).set_trans(Tween.TRANS_QUAD)


func animate_round(delta: float, age: float, distance: float, strike: float) -> void:
	_set_footwork(lerpf(0.08, 0.68, smoothstep(0.43, 0.86, age)), strike * 0.73)
	animate_pet(delta, distance, distance / maxf(delta, 0.001), strike)


func reset_round() -> void:
	_set_footwork(0.0, 0.0)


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
	if body == null:
		return
	var stride := smoothstep(0.08, 1.25, speed)
	if not wings.is_empty():
		var angle := sin(time * 12.0) * (0.63 + lunge * 0.16)
		wings[0].rotation.z = -angle
		wings[1].rotation.z = angle
		body.position.y = 0.93 + sin(time * 8.0) * 0.09 + 0.11 * stride + lunge * 0.13
		body.rotation.x = -0.25 * lunge
		return
	phase = fposmod(phase + distance * 10.0, TAU)
	for index in range(legs.size()):
		if kind == "crawler":
			var swing := sin(phase + (index % 2) * PI + (index >> 1) * PI)
			var side := -1.0 if index % 2 == 0 else 1.0
			legs[index].rotation.z = side * maxf(0.0, swing) * stride * 0.29
			legs[index].rotation.y = swing * stride * 0.29
		else:
			var side := -1.0 if index % 2 == 0 else 1.0
			legs[index].rotation.x = sin(phase) * side * stride * 0.59
	body.position.y = absf(sin(phase)) * stride * 0.07 + sin(time * 4.0) * 0.014 + lunge * 0.10
	body.rotation.x = 0.04 * sin(time * 2.0) * (1.0 - stride) - lunge * 0.19
	if tail != null:
		tail.rotation.y = sin(time * 6.0) * (0.14 + 0.25 * stride)
