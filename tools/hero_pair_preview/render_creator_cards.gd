extends SceneTree

func _initialize() -> void:
	render_cards.call_deferred()

func render_cards() -> void:
	var output: String = OS.get_cmdline_user_args()[0]
	root.size = Vector2i(1024, 512)
	var scene: Node3D = (load("res://showcase.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	for layer in scene.find_children("*", "CanvasLayer", false, false):
		layer.hide()
	scene.select_animation("Idle")
	scene.set_angle(-22)
	for character in range(2):
		DirAccess.make_dir_recursive_absolute(output.path_join(scene.CHARACTERS[character]))
	for kind in ["build", "face", "hair"]:
		var full: bool = kind == "build"
		var spacing := .50 if full else .24
		scene.pivots[0].position.x = -spacing
		scene.pivots[1].position.x = spacing
		var center := .54 if full else .925
		scene.camera.size = 1.13 if full else .43
		scene.camera.position = Vector3(0, center + .048, 4)
		scene.camera.look_at(Vector3(0, center, 0))
		for option in range(3 if full else 10):
			for character in range(2):
				if full:
					scene.select_body(character, option)
				else:
					if option == 0:
						scene.select_body(character, 0)
					scene.select_option(character, "face", option if kind == "face" else 0)
					scene.select_option(character, "hair", option if kind == "hair" else 2)
				var player: AnimationPlayer = scene.players[character]
				player.pause()
				player.seek(0.0, true)
			await process_frame
			await RenderingServer.frame_post_draw
			var frame := root.get_texture().get_image()
			for character in range(2):
				var center_x: float = scene.camera.unproject_position(Vector3(scene.pivots[character].position.x, center, 0)).x
				center_x *= frame.get_width() / root.get_visible_rect().size.x
				var height := roundi(frame.get_height() * (.99 if full else .64))
				var width := roundi(height * (.70 if full else 1.0))
				var left := clampi(roundi(center_x - width * .5), 0, frame.get_width() - width)
				var image := frame.get_region(Rect2i(left, (frame.get_height() - height) / 2, width, height))
				image.resize(144, 204 if full else 144, Image.INTERPOLATE_LANCZOS)
				var folder := output.path_join(scene.CHARACTERS[character])
				assert(image.save_webp(folder.path_join("%s-%d.webp" % [kind, option])) == OK)
	quit()
