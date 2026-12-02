extends Node3D

const CARDS := preload("res://assets/interiors/guild_cards/table_cards.glb")
const FACES := preload("res://assets/interiors/guild_cards/faces.png")
const BACK := preload("res://assets/interiors/guild_cards/back.png")

var player: AnimationPlayer
var duration := 0.0


func setup(cards: Array) -> void:
	var model := CARDS.instantiate()
	add_child(model)
	var back := _material(BACK)
	for mesh: MeshInstance3D in model.find_children("*Back", "MeshInstance3D", true, false):
		mesh.material_override = back
	for index in range(2):
		var face := model.find_child(["NearFace", "FarFace"][index], true, false) as MeshInstance3D
		var drawn: Array = cards[index]
		var material := _material(FACES)
		material.uv1_scale = Vector3(0.998 / 13.0, 0.998 / 4.0, 1)
		material.uv1_offset = Vector3((int(drawn[0]) - 2 + 0.001) / 13.0, (int(drawn[1]) + 0.001) / 4.0, 0)
		face.material_override = material
	player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var clip := &"GuildCards"
	duration = player.get_animation(clip).length
	player.play(clip)
	player.speed_scale = 0.0


func show_time(age: float) -> void:
	player.seek(clampf(age, 0.0, duration), true)


func _material(texture: Texture2D) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = texture
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	material.roughness = 0.84
	return material
