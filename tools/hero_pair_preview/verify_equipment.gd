extends SceneTree

const Avatar = preload("res://assets/hero_avatar.gd")
const EquipmentPreview = preload("res://hero_equipment.gd")

var faults := 0


func _initialize() -> void:
	call_deferred("run")


func check(condition: bool, error: String) -> void:
	if not condition:
		printerr(error)
		faults += 1


func shield_axis(actor: Avatar, shield: Node3D) -> Vector3:
	var up := actor.body.global_basis.y.normalized()
	return (shield.global_position - actor.body.global_position).slide(up).normalized()


func run() -> void:
	for profile in ["male", "female"]:
		for build in range(3):
			var preview := EquipmentPreview.new()
			root.add_child(preview)
			preview.set_process(false)
			var appearance := {"model": "catalog", "hair": 2, "torso": build}
			var visuals := {"main_hand": {"visual": {"shape": "sword", "color": "#8195a5",
				"accent": "#b69d57", "level": 2, "scale": 1.0}}}
			preview.apply_look({"gender": profile, "appearance": appearance,
				"equipment": {"main_hand": "short_sword", "off_hand": "pot_lid"}, "details": visuals})
			var actor: Avatar = preview.avatar
			actor.show()
			var skin: MeshInstance3D = actor.meshy.catalog.face
			var right_grip := skin.find_blend_shape_by_name("GripR")
			var left_grip := skin.find_blend_shape_by_name("GripL")
			check(right_grip >= 0 and left_grip >= 0, "Catalogue avatar lacks gripping hands")
			if right_grip >= 0 and left_grip >= 0:
				check(skin.get_blend_shape_value(right_grip) == 1 and skin.get_blend_shape_value(left_grip) == 1,
					"Holding a sword and shield leaves hands open")
				actor.set_seated(true)
				check(skin.get_blend_shape_value(right_grip) == 0 and skin.get_blend_shape_value(left_grip) == 0,
					"Empty hands stay clenched when seated")
				actor.set_seated(false)
			var sword: Node3D = actor.generated.main_hand
			var shield: Node3D = actor.generated.off_hand
			check(sword.get_parent() == actor.meshy.hand_sockets.R, "Sword not mounted to right wrist")
			check(shield.get_parent() == actor.meshy.hand_sockets.L, "Shield not mounted to left wrist")
			check(is_equal_approx(sword.scale.y, 1.0), "Sword does not use the fitted asset scale")
			var plate := shield.get_child(0) as Node3D
			var clearance := plate.position.z * shield.scale.z
			check(clearance >= .08 and clearance <= .10, "Shield plate is too close to or too far from the hand")
			var idle := Vector3.ZERO
			for frame in range(12):
				actor.animate(.016, 0, 0, "idle", 1)
				actor._process(0)
				await process_frame
				check(sword.global_position.distance_to(sword.get_parent().global_position) < .002, "Sword slips from grip")
				check(shield.global_position.distance_to(shield.get_parent().global_position) < .002, "Shield slips from grip")
				var away := shield_axis(actor, shield)
				check(shield.global_basis.z.normalized().dot(away) > .98, "Shield is not facing away from the torso")
				check((plate.global_position - shield.global_position).dot(away) > .08,
					"Shield plate is not outside the grip")
				if frame == 0:
					idle = sword.global_position
			check(idle.distance_to(sword.global_position) > .00001, "Idle does not animate grip")
			actor.animate(.12, .15, 2, "attack", .27)
			actor._process(0)
			await process_frame
			check(idle.distance_to(sword.global_position) > .12, "Attack does not move the equipped sword")
			actor.animate(.12, 0, 0, "defend", .24)
			actor._process(0)
			await process_frame
			check(shield.global_basis.z.normalized().dot(shield_axis(actor, shield)) > .98,
				"Shield stops facing away during a block")
			for name in ["Trousers", "Boot L", "Boot R"]:
				check(not actor.meshy.catalog.actor.find_child(name, true, false).visible, "Old clothing overlaps " + name)
			for name in ["trousers", "boot_l", "boot_r"]:
				var part: MeshInstance3D = actor.meshy.catalog.actor.find_child(name, true, false)
				check(part != null and part.visible and part.skin != null, "Meshy clothing unavailable " + name)
			var buckler := {"main_hand": {"visual": {"shape": "dagger", "color": "#aaa099",
				"accent": "#b69d57", "level": 2, "scale": 1.0}},
				"off_hand": {"visual": {"shape": "round_shield", "color": "#aaa099",
				"accent": "#b69d57", "level": 2, "scale": .77}}}
			actor.configure(profile, {"main_hand": "dagger", "off_hand": "buckler"}, buckler, false, appearance)
			check(is_equal_approx(actor.generated.main_hand.scale.y, 1.18), "Dagger uses the long weapon scale")
			var small: Node3D = actor.generated.off_hand
			check(is_equal_approx(small.scale.y, .77 * 1.65), "Buckler did not get larger")
			var small_plate := small.get_child(0) as Node3D
			check(is_equal_approx(small_plate.position.z * small.scale.z, plate.position.z * shield.scale.z),
				"Small shield loses knuckle clearance when scaled")
			var newer := {"main_hand": "hunting_bow", "off_hand": "pot_lid"}
			preview.apply_look({"gender": profile, "appearance": appearance, "equipment": newer, "angle": 1.2})
			check(is_equal_approx(preview.target_angle, 1.2), "Preview did not accept rotation")
			check(actor.generated.main_hand.get_parent() == actor.meshy.hand_sockets.L, "Bow not in left hand")
			check(actor.generated.off_hand.get_parent() == actor.outfit, "Bow and shield overlap")
			for weapon in ["mage_staff", "healer_staff", "longsword"]:
				actor.configure(profile, {"main_hand": weapon, "off_hand": null}, {}, false, appearance)
				var prop: Node3D = actor.generated.main_hand
				check(prop.get_parent() == actor.meshy.hand_sockets.R, "World weapon misses right wrist " + weapon)
				check(is_equal_approx(prop.scale.y, 1.06 if weapon == "longsword" else 1.0),
					"World weapon exceeds the fitted asset scale " + weapon)
			if right_grip >= 0 and left_grip >= 0:
				check(skin.get_blend_shape_value(right_grip) == 1 and skin.get_blend_shape_value(left_grip) == 0,
					"Single weapon closes the wrong hand")
			visuals.main_hand.visual.shape = "hammer"
			actor.configure(profile, {"main_hand": "war_hammer.3.0", "off_hand": null}, visuals, false, appearance)
			check(is_equal_approx(actor.generated.main_hand.scale.y, 1.0), "War hammer is oversized")
			visuals.main_hand.visual.shape = "double_axe"
			actor.configure(profile, {"main_hand": "great_axe.3.0", "off_hand": "pot_lid"}, visuals, false, appearance)
			actor.animate(.15, .15, 2.0, "idle", 1.0)
			actor._process(0)
			var axe: Node3D = actor.generated.main_hand
			var second_hand: Node3D = actor.meshy.hand_sockets.L
			var from_grip := second_hand.global_position - axe.global_position
			check(actor.generated.off_hand.get_parent() == actor.outfit, "Two-handed axe leaves a shield in the hand")
			check(from_grip.slide(axe.global_basis.y.normalized()).length() < .002, "Axe misses the second hand")
			preview.free()
	print("Equipment grip and idle checks: ", faults, " failures")
	quit(faults)
