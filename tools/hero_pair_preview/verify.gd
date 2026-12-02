extends SceneTree

func _initialize() -> void:
	verify.call_deferred()

func verify() -> void:
	var scene: Node3D = (load("res://showcase.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	var combination_count := 0
	for character in range(2):
		var variants: Dictionary = scene.catalog[scene.CHARACTERS[character]]
		assert(variants["faces"].size() == 10)
		assert(variants["hair"].size() == 10)
		for build_id in range(3):
			scene.select_body(character, build_id)
			assert(scene.hair_meshes[character].size() == 9)
			var body: MeshInstance3D = scene.body_meshes[character]
			var geometry := body.mesh as ArrayMesh
			assert(geometry.get_blend_shape_count() == 9)
			var rig := scene.actors[character].find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
			var head := rig.find_bone("head")
			var player: AnimationPlayer = scene.players[character]
			for clip in ["Idle", "Walk", "Wave"]:
				assert(player.has_animation(clip))
			# Every face has an independent target and hair remains on the head.
			for face in range(10):
				scene.select_option(character, "face", face)
				for index in geometry.get_blend_shape_count():
					assert(body.get_blend_shape_value(index) == float(String(geometry.get_blend_shape_name(index)) == "Face%d" % face))
			for hair in range(10):
				scene.select_option(character, "hair", hair)
				for option in scene.hair_meshes[character]:
					assert(scene.hair_meshes[character][option].visible == (option == hair))
				assert(scene.hair_color_options[character].disabled == (hair == 1))
			for tone in range(4):
				scene.select_option(character, "skin", tone)
				var skin_material := body.get_surface_override_material(0)
				assert((skin_material is ShaderMaterial) == (tone != 0))
			scene.select_option(character, "hair", 2)
			var crest: MeshInstance3D = scene.hair_meshes[character][2]
			for color in range(4):
				scene.select_option(character, "hair_color", color)
				assert((crest.get_surface_override_material(0) is StandardMaterial3D) == (color != 1))
			var head_y := (rig.global_transform * rig.get_bone_global_pose(head)).origin.y
			var crest_y := (crest.global_transform * crest.get_aabb().get_center()).y
			assert(absf(crest_y - head_y) < .27, "Hair does not follow skull")
			assert(scene.selections[character] == {"face":9,"hair":2,"skin":3,"hair_color":3})
		var distinct := {}
		for face in range(10):
			scene.select_option(character, "face", face)
			for skin in range(4):
				scene.select_option(character, "skin", skin)
				for hair in range(10):
					scene.select_option(character, "hair", hair)
					for color in range(1 if hair == 1 else 4):
						scene.select_option(character, "hair_color", color)
						var selected: Dictionary = scene.selections[character]
						assert(selected == {"face":face,"hair":hair,"skin":skin,"hair_color":color})
						distinct["%s/%s/%s/%s" % [face, skin, hair, color]] = true
		assert(distinct.size() == 1480)
		combination_count += distinct.size()
		print(scene.CHARACTERS[character], " · 3 bodies, 1,480 cosmetic combinations, 3 animations")
	assert(combination_count == 2960)
	print("2,960 distinct cosmetic combinations")
	quit()
