extends Node3D

enum Lighting { SURFACE, INTERIOR, DUNGEON }

const CombatFx = preload("res://combat_fx.gd")
const SpellVisuals = preload("res://spell_visuals.gd")
const CatalogHero = preload("res://assets/catalog_hero.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")
const EquipmentVisual = preload("res://equipment_visuals.gd")
const HeroPreview = preload("res://hero_preview.gd")
const HeroCreator = preload("res://hero_creator.gd")
const HeroEquipment = preload("res://hero_equipment.gd")
const PartyPreview = preload("res://party_preview.gd")
const HeroFitting = preload("res://hero_fitting.gd")
const EquipmentFit = preload("res://equipment_fit.gd")
const EncounterModel = preload("res://encounter_model.gd")
const PlaceDetails = preload("res://place_details.gd")
const GuildCardTable = preload("res://guild_card_table.gd")
const Town = preload("res://town.gd")
const WalkRoute = preload("res://walk_route.gd")
const StreetLife = preload("res://street_life.gd")
const SurfaceMaterials = preload("res://surface_materials.gd")
const WetCellar = preload("res://wet_cellar.gd")
const PossessionVisuals = preload("res://possession_visuals.gd")
const ArenaScene = preload("res://arena_scene.gd")
const Landmarks = preload("res://landmark_ensemble.gd")
const FestivalScene = preload("res://festival_scene.gd")
const Terrain = preload("res://terrain_view.gd")
const SignVisuals = preload("res://sign_visuals.gd")
const ActorPerformance = preload("res://actor_performance.gd")
const SurfaceAtmosphere = preload("res://surface_atmosphere.gd")
const SurfaceWeatherProps = preload("res://surface_weather_props.gd")
const AnimationSet = preload("res://assets/animation_set.gd")
const AnimationBenchmark = preload("res://animation_benchmark.gd")
const NpcProps = preload("res://assets/npc_props.gd")
const CLASS_ICONS = preload("res://assets/class_icons.png")
const WebGearStream = preload("res://web_gear_stream.gd")
const PROJECTILES := {
	"arrow": preload("res://assets/gear/arrow.glb"),
	"bolt": preload("res://assets/gear/bolt.glb"),
	"sling_stone": preload("res://assets/gear/sling_stone.glb"),
}
const CLASS_ICON_SIZE := 32
const ACTOR_NAME_PRIORITY := 10
const ACTOR_NAME_HEIGHT := 2.43
const NPC_DOOR_PLANE := -0.63
const SHOPKEEPERS := {"tavern": "innkeeper", "smithy": "blacksmith"}
const FIGHT_PLACES := {
	"field": ["training"], "forest": ["forest", "boar", "fungus"], "antechamber": ["dungeon", "crawler"],
	"creek": ["rat"], "quarry": ["fungus"],
	"boss_room": ["boss"], "pantry": ["rat", "crawler", "mimic"], "records_vault": ["crawler", "sporeling", "mimic"],
	"cistern": ["bat", "crawler", "mimic"], "pump_room": ["rat", "bat"], "reliquary": ["seal_guard"],
	"archive": ["sporeling", "dungeon"], "maintenance": ["crawler"], "exit_passage": ["bat"],
	"warden_room": ["warden"], "overseer_room": ["overseer"],
}
const PACK_OFFSETS := [Vector3(1.48, 0, -0.62), Vector3(-1.63, 0, -1.54), Vector3(1.63, 0, 1.58), Vector3(-1.54, 0, 1.48)]
const CHEST_OFFSET := Vector3(1.20, 0, 0.70)
const RARE_ENEMIES := {
	"boss": {"color": Color("#ffd18a"), "scale": 1.48},
	"warden": {"color": Color("#e5b2ff"), "scale": 1.38},
	"overseer": {"color": Color("#ffd18a"), "scale": 1.44},
	"seal_guard": {"color": Color("#e5b2ff"), "scale": 1.33},
	"bastion_captain": {"color": Color("#e8c183"), "scale": 1.23},
	"furnace_keeper": {"color": Color("#ff9976"), "scale": 1.31},
	"fortress_castellan": {"color": Color("#d4b4ff"), "scale": 1.15},
}
const InteriorLighting := preload("res://interior_lighting.gd")
const GUILD_SHELL = preload("res://assets/environment/guild-hall.glb")
const GUILD_ROOF = preload("res://assets/environment/guild-hall-roof.glb")
const GUILD_ROOMS := {
	"guild_reception": preload("res://assets/guild_archive.glb"),
	"guild_training": preload("res://assets/guild_guard.glb"),
	"guild_office": preload("res://assets/guild_office.glb"),
}
const GUILD_POSTS := {
	"guild_reception": Vector3(0.37, 0, -2.22),
	"guild_training": Vector3(1.33, 0, -0.47),
	"guild_office": Vector3(1.80, 0, -1.60),
	"guild_kennel": Vector3(0.91, 0, -0.83),
}
const TABLE_SERVICE := {
	"tavern_server": [Vector3(0.56, 0, -2.78), Vector3(1.07, 0, -2.54), Vector3(0.33, 0, -2.05),
		Vector3(0.99, 0, -1.05), Vector3(0.15, 0, -1.48), Vector3(0.27, 0, -2.39)],
	"guild_server": [Vector3(56.47, 0, 17.87), Vector3(57.16, 0, 18.93), Vector3(57.01, 0, 17.89),
		Vector3(60.22, 0, 17.92), Vector3(60.71, 0, 20.09), Vector3(60.22, 0, 17.92)],
}
const SURFACE_POSTS := ["ferry", "quarry_office", "west_post", "charcoal_camp", "forest_camp", "east_post",
	"sea_pier", "trade_port"]
const PORT_STATIONS := {"harbor_master": Vector3(0.8, 0, 0.6), "dockworker": Vector3(-1.05, 0.016, 0.75)}
const MARKET_POSTS := {"auctioneer": Vector3(-4.65, 0.44, 5.0), "arrow_merchant": Vector3(-5.68, 0, 3.0),
	"herbalist": Vector3(-3.68, 0, 1.75), "fishmonger": Vector3(2.83, 0, 1.03), "potter": Vector3(5.59, 0, 2.19)}
const TICKS_PER_SECOND := 4.0
const LIGHT_TRANSITION_TICKS := 20.0 * TICKS_PER_SECOND
const CAMERA_OFFSET := Vector3(0.8, 14.8, 12.4)
const SELECTION_RADIUS := 0.49
const TOWN_FOCUS := Vector3(0.0, 0.35, -2.45)
const SQUARE_FRAMING_RADIUS := 8.5
const COMBAT_TRANSITION_LIMIT := 2.5

var stage := Node3D.new()
var avatar := HeroAvatar.new()
var places := PlaceDetails.new()
var sun := DirectionalLight3D.new()
var environment := Environment.new()
var atmosphere := SurfaceAtmosphere.new()
var camera := Camera3D.new()
var points := {}
var town_points := {}
var town: Node3D
var terrain: Node3D
var weather_props: Node3D
var street_life := StreetLife.new()
var npc_locations := {}
var npc_routines := {}
var npc_walks := {}
var npc_room_walks := {}
var npc_seats := {}
var tavern_seats := {}
var tavern_sessions := {}
var last_tavern_stools := {}
var resident_ids := {}
var npc_prop_keys := {}
var civilian_attacks := {}
var background_opponents := {}
var pursuit := {}
var surface_built := false
var guild: Node3D
var guild_roof: Node3D
var guild_lights: Node3D
var guild_details: Node3D
var place_labels := {}
var selection: MeshInstance3D
var guild_radius := 0.0
var dungeon_details: Node3D
var guild_partition_top: Node3D
var dungeon_rooms := {}
var chest_posts := {}
var adventurer_walkers := {}
var party_trail := WalkRoute.new()
var party_downstairs := false
var guild_open := false
var solo_outings := {}
var resting := false
var sleeping_on_bed := false
var rest_mattress := Vector3.ZERO
var tavern_beds: Array[Vector3] = []
var hospital_beds: Array[Vector3] = []
var first_person := false
var eye_yaw := 0.0
var previous_first_person := false
var dining := false
var dining_pose := false
var hero_table_walk := {}
var hero_table_activity := "idle"
var drinking := false
var dining_since := 0.0
var guild_tablemate := ""
var guild_card_seats := {}
var guild_card_tables := {}
var dungeon_floor: Node3D
var floor_signature := ""
var dungeon_open := false
var dungeon_biome := ""
var daylight_ticks := 1800.0
var day_cycle_ticks := 2400.0
var dawn_hour := 5.0
var debug_hour := -1.0
var debug_pose := ""
var phase_offset := 0.0
var surface_weather: Dictionary = {}
var less_motion := false
var lighting_mode := -1
var surface_floor: MeshInstance3D
var wet_cellar: Node3D
var impulse_visuals := PossessionVisuals.new()
var last_impulse_event := 0
var rage_until := 0.0
var public_arena: Node3D
var landmarks: Node3D
var festivals: Node3D
var honor_label: Label3D
var match_arena: Node3D
var in_arena_match := false
var arena_id := ""
var arena_searching := false
var arena_search_position := Vector3.ZERO
var arena_search_effect: Node3D
var last_arena_event := 0
var arena_outcome := ""
var english_ui := false
var arena_outcome_until := 0.0
var arena_end_label := Label3D.new()
var deferred_arena := {}
var arena_visual_hold := 0.0
var praying := false
var prayer_weight := 0.0
var outdoor_mobs := {}
var chests := {}
var chest_visit := {}
var combat_departures: Array[Dictionary] = []
var map_signature := ""
var last_payload := ""
var web_assets: Node
var scene_started := false
var visual_asset_destination := ""
var combat_actor: Node3D
var combat_label := Label3D.new()
var underground_mobs := {}
var dungeon_actors := Node3D.new()
var idle_clock := 0.0
var npcs := {}
var last_round_event := 0
var last_talk_event := 0
var performance := ActorPerformance.new()
var live_combat: Variant
var encounters: Array = []
var enemy_names := {}
var room_encounters: Array = []
var adventurers := {}
var companion_pets := {}
var party_members := {}
var guild_waiting := {}
var deferred_combat: Dictionary = {}
var combat_visual_hold := 0.0
var hero_look := {}
var round_shot := {}
var victory_clip := &""
var victory_seconds := 0.0
var last_sign_event := 0
var last_find_event := 0
var sign_light := OmniLight3D.new()
var prayer_light := OmniLight3D.new()

var has_position := false
var location := ""
var travel: Dictionary = {}
var pending_travel: Dictionary = {}
var hero_route := WalkRoute.new()
var hero_standing: Variant = null
var visual_distance := 0.0
var paused := false
var snapshot_tick := 0.0
var snapshot_age := 0.0
var render_tick := 0.0
var hero_intoxication := 0.0
var ground_position := Vector3.ZERO
var camera_focus := TOWN_FOCUS
var camera_scale := 1.0
var camera_offset := CAMERA_OFFSET
var animation_benchmark_mode := ""


func _ready() -> void:
	_set_animation_mode()
	if OS.has_feature("web"):
		EquipmentVisual.set_less_motion(bool(JavaScriptBridge.eval("window.parent.heroRemoteLightGraphics")))
		if FileAccess.file_exists("res://web-gear.json"):
			var gear := WebGearStream.new()
			add_child(gear)
			EquipmentVisual.request_web_asset = gear.request_asset
			EquipmentVisual.is_web_asset = gear.has_asset
			gear.pack_loaded.connect(func() -> void:
				EquipmentVisual.gear_revision += 1
				last_payload = "")
		EquipmentFit.load_saved()
		match JavaScriptBridge.eval("location.search"):
			"?creator":
				set_process(false)
				add_child(HeroCreator.new())
				return
			"?equipment":
				set_process(false)
				add_child(HeroEquipment.new())
				return
			"?honor":
				set_process(false)
				add_child(HeroEquipment.new("heroRemoteHonor"))
				return
			"?party":
				set_process(false)
				add_child(PartyPreview.new())
				return
			"?fitting":
				set_process(false)
				add_child(HeroFitting.new())
				return
		if FileAccess.file_exists("res://web-world.json"):
			web_assets = WebGearStream.new("packs/", "web-world.json")
			add_child(web_assets)
			web_assets.pack_loaded.connect(func() -> void: last_payload = "")
		var hour: Variant = JavaScriptBridge.eval("""
			new URLSearchParams(location.search).get('time') ??
			new URLSearchParams(window.parent.location.search).get('time')
		""")
		if hour is String and hour.is_valid_float():
			var value := float(hour)
			if value >= 0.0 and value < 24.0:
				debug_hour = value
		var pose: Variant = JavaScriptBridge.eval("""
			new URLSearchParams(location.search).get('pose') ??
			new URLSearchParams(window.parent.location.search).get('pose')
		""")
		if pose is String:
			debug_pose = pose
	add_child(stage)
	add_child(places)
	add_child(dungeon_actors)
	add_child(street_life)
	add_child(impulse_visuals)
	add_child(arena_end_label)
	arena_end_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	arena_end_label.modulate = Color("#ffe2a3")
	arena_end_label.font_size = 42
	arena_end_label.pixel_size = .007
	arena_end_label.outline_size = 6
	arena_end_label.hide()
	add_child(camera)
	camera.fov = 46.0
	camera.far = 130.0

	var lighting := WorldEnvironment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	lighting.environment = environment
	add_child(lighting)
	atmosphere.attach(self, environment)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 35.0
	sun.directional_shadow_blend_splits = true
	sun.shadow_blur = 1.2
	sun.shadow_normal_bias = 2.0
	sun.shadow_bias = 0.05
	add_child(sun)
	_update_camera(0.0, true)
	surface_floor = mesh_instance(self, Terrain.ground_base([]), Vector3.ZERO, Color.WHITE)
	Terrain.cover_ground(surface_floor)
	surface_floor.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	add_child(avatar)
	avatar.equipment_set_completed.connect(func() -> void: _announce_combat_sound("victory"))
	add_child(combat_label)
	_style_actor_name(combat_label)
	combat_label.font_size = 32
	combat_label.pixel_size = 0.008
	combat_label.outline_size = 8
	combat_label.hide()
	add_child(performance)
	performance.impact.connect(_announce_impact)
	performance.sound_cue.connect(_announce_combat_sound)
	var ring := TorusMesh.new()
	ring.inner_radius = SELECTION_RADIUS - 0.02
	ring.outer_radius = SELECTION_RADIUS + 0.02
	ring.rings = 32
	ring.ring_segments = 8
	selection = mesh_instance(avatar, ring, Vector3.UP * 0.037, Color("#ffe1a1"))
	selection.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	selection.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sign_light.omni_range = 5.0
	sign_light.light_energy = 0.0
	avatar.add_child(sign_light)
	sign_light.position = Vector3(0, 1.2, 0)
	prayer_light.omni_range = 2.7
	prayer_light.light_color = Color("#94d5e7")
	prayer_light.light_energy = 0.0
	avatar.add_child(prayer_light)
	prayer_light.position = Vector3(0, 1.05, 0)
	if not animation_benchmark_mode.is_empty():
		_start_animation_benchmark()
		return
	if OS.has_feature("web"):
		add_child(HeroPreview.new(_make_actor))

	else:
		var args := OS.get_cmdline_user_args()
		if not args.is_empty() and not args[0].begins_with("--"):
			var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
			if data is Dictionary:
				apply_snapshot(data)


func _set_animation_mode() -> void:
	var mode: Variant = "mixamo"
	if OS.has_feature("web"):
		mode = JavaScriptBridge.eval("""
			new URLSearchParams(location.search).get('animation') ??
			window.parent.heroRemoteAnimation ?? 'mixamo'
		""")
	else:
		var flags := OS.get_cmdline_user_args()
		for index in range(flags.size()):
			if flags[index].begins_with("--animation="):
				mode = flags[index].get_slice("=", 1)
			elif flags[index] == "--animation" and index + 1 < flags.size():
				mode = flags[index + 1]
	if mode in ["bench", "bench-legacy"]:
		animation_benchmark_mode = mode
		mode = "mixamo" if mode == "bench" else "legacy"
	HeroAvatar.ANIMATION = mode if mode in ["legacy", "mixamo"] else "legacy"


func _start_animation_benchmark() -> void:
	set_process(false)
	AnimationBenchmark.configure_render_target(get_window())
	var fixture := AnimationBenchmark.fixture()
	if fixture.is_empty():
		push_error("Missing animation benchmark fixture.")
		if OS.get_cmdline_user_args().has("--animation-bench-quit"):
			get_tree().quit(1)
		return
	surface_weather = fixture.weather
	rebuild_map(fixture.known_map, {}, int(surface_weather.placement_seed))
	street_life.hide()
	location = "square"
	ground_position = points[location]
	render_tick = 700.0
	_update_lighting(false)
	var focus := ground_position + Vector3.UP * 0.45
	camera.position = focus + CAMERA_OFFSET * 0.91
	camera.look_at(focus)
	var benchmark := AnimationBenchmark.new()
	add_child(benchmark)
	benchmark.setup(animation_benchmark_mode, fixture.actors, ground_position, avatar)


func mesh_instance(parent: Node, shape: Mesh, where: Vector3, color: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	node.mesh = shape
	node.material_override = material
	parent.add_child(node)
	node.position = where
	return node


func rebuild_map(map_data: Dictionary, street_looks: Dictionary = {}, placement_seed: int = 0) -> void:
	for child in stage.get_children():
		stage.remove_child(child)
		child.queue_free()
	points.clear()
	town_points.clear()
	dungeon_rooms.clear()
	chest_posts.clear()
	dungeon_floor = null
	floor_signature = ""
	place_labels.clear()
	chests.clear()
	guild_details = Node3D.new()
	stage.add_child(guild_details)
	honor_label = null
	dungeon_details = Node3D.new()
	stage.add_child(dungeon_details)
	public_arena = null
	match_arena = null
	var layout: Dictionary = map_data.get("terrain", {})
	var buildings: Dictionary = layout.get("town_buildings", {})
	var tavern_layout: Dictionary = layout.get("tavern_layout", {})
	tavern_beds.clear()
	hospital_beds.clear()
	for bed: Array in tavern_layout.get("beds", []):
		if bed.size() == 3:
			tavern_beds.append(Vector3(bed[0], bed[1], bed[2]))
	var legacy: Array = tavern_layout.get("bed_surface", [])
	if tavern_beds.is_empty() and legacy.size() == 3:
		tavern_beds.append(Vector3(legacy[0], legacy[1], legacy[2]))
	for bed: Array in layout.get("hospital_beds", []):
		if bed.size() == 3:
			hospital_beds.append(Vector3(bed[0], bed[1], bed[2]))
	var biome: String = map_data.get("dungeon", {}).get("biome", "")
	wet_cellar = null
	if biome == "cellar":
		wet_cellar = WetCellar.new()
		dungeon_details.add_child(wet_cellar)
		wet_cellar.water_cue.connect(_announce_combat_sound)
	var town_labels := {}
	for node in map_data.get("nodes", []):
		var center := Vector3(node.x, 0.0, node.y)
		var arrival: Array = node.get("arrival", [node.x, node.y])
		points[node.id] = Vector3(arrival[0], float(node.get("height", 0)), arrival[1])
		if node.id == "crossroads":
			continue
		if node.id == "arena":
			public_arena = ArenaScene.new()
			stage.add_child(public_arena)
			public_arena.position = center
			public_arena.build()
			continue
		if node.zone == "town" or buildings.has(node.id):
			town_points[node.id] = center
			town_labels[node.id] = node.label
			continue
		var guild_room: bool = node.zone == "guild" and node.id != "guild_gate"
		var dungeon_room: bool = node.zone == "dungeon" and node.id != "dungeon_entry"
		var interior := guild_room or dungeon_room
		var parent: Node3D = guild_details if guild_room else dungeon_details if dungeon_room else stage
		if guild_room and GUILD_ROOMS.has(node.id):
			var scene: PackedScene = GUILD_ROOMS[node.id]
			var model: Node3D = scene.instantiate()
			parent.add_child(model)
			model.position = center
			SurfaceMaterials.apply(model, "guild")
		if node.id == "guild_board":
			places.build_guild(guild_details, center, map_data.get("terrain", {}).get("guild_furnishings", []))
		elif node.id == "guild_kennel":
			places.build_kennel(guild_details, center)
		elif node.id == "guild_office":
			honor_label = FestivalScene.build_honor(guild_details, center + Vector3(.65, 1.46, -1.71))
		if dungeon_room:
			dungeon_rooms[node.id] = true
			var fixtures: Array = node.get("fixtures", [])
			places.build_dungeon_room(dungeon_details, node.id, fixtures, biome, node.get("supply", false))
			if wet_cellar != null and node.id.begins_with("cellar_"):
				wet_cellar.add_room(node.id, center, placement_seed, node.get("water_tiles", []))
			if not fixtures.is_empty():
				chest_posts[node.id] = Vector3(fixtures[0][0], 0, fixtures[0][1])
		var label := Label3D.new()
		label.text = node.label
		label.font_size = 40
		label.pixel_size = 0.010 if interior else 0.012
		if node.id == "guild_gate":
			label.no_depth_test = true
		elif node.id == "dungeon_entry":
			places.build_dungeon_entrance(parent, center)
		elif node.id == "old_cellar":
			places.build_cellar_entrance(parent, center)
		elif node.id == "cellar_steps":
			places.build_cellar_steps(parent, center)
		elif node.get("entrance", false):
			places.build_fortress_gate(parent, center, node.get("locked", true))
		elif node.id == "dungeon_landing" or node.get("portal", false):
			places.build_portal(parent, center)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		parent.add_child(label)
		place_labels[node.id] = label
		label.position = center + Vector3(0, 4.5 if node.get("entrance", false) else
			3.04 if node.id == "dungeon_entry" else 1.98, 0)
		if node.id == "old_cellar":
			label.position = center + Vector3(0, 1.26, -2.86)
			label.pixel_size = 0.009
		elif node.id == "sea_pier":
			label.position = center + Vector3(3.4, 1.25, 0.35)
		elif node.id == "trade_port":
			label.position = center + Vector3(-0.25, 4.35, 3.35)
	InteriorLighting.include(guild_details)
	if not surface_built and map_data.has("terrain"):
		terrain = Terrain.new()
		surface_floor.mesh = Terrain.ground_base(map_data.terrain.get("cellar_opening", []))
		add_child(terrain)
		terrain.build(map_data.terrain)
		town = Town.new()
		add_child(town)
		town.web_assets = web_assets
		town.surface_seed = placement_seed
		town.build(town_points, map_data.terrain, town_labels)
		weather_props = SurfaceWeatherProps.new()
		add_child(weather_props)
		weather_props.build(map_data.terrain, town, placement_seed)
		street_life.build(map_data.terrain.get("street_loops", {}), street_looks)
		landmarks = Landmarks.new()
		add_child(landmarks)
		landmarks.fx = performance.fx
		landmarks.stage_sound = _announce_combat_sound
		landmarks.build(points, map_data.terrain)
		festivals = FestivalScene.new()
		add_child(festivals)
		if map_data.terrain.has("guild") and points.has("guild_gate"):
			_build_guild(map_data.terrain.guild, map_data.terrain.get("guild_partitions", []))
		surface_built = true


func _build_guild(spec: Array, partitions: Array) -> void:
	guild = GUILD_SHELL.instantiate()
	add_child(guild)
	guild.position = Vector3(spec[0], 0.0, spec[1])
	SurfaceMaterials.apply(guild, "guild")
	guild_partition_top = places.build_guild_partitions(guild, partitions)
	InteriorLighting.include(guild)
	guild_radius = spec[2]
	guild_roof = GUILD_ROOF.instantiate()
	guild.add_child(guild_roof)
	SurfaceMaterials.apply(guild_roof, "guild")
	guild_lights = Node3D.new()
	guild.add_child(guild_lights)
	places.build_guild_lighting(guild_lights)
	InteriorLighting.include(guild_lights)
	guild_lights.hide()


func _new_actor(kind: String) -> Node3D:
	var model := _make_actor(kind)
	if model != null:
		add_child(model)
	return model


func _make_actor(kind: String) -> Node3D:
	if not EncounterModel.MODELS.has(kind):
		return null
	var model := EncounterModel.new(kind)
	model.rotation.y = -0.16
	if RARE_ENEMIES.has(kind):
		model.rarity_scale = float(RARE_ENEMIES[kind].scale)
		model.scale *= model.rarity_scale
	return model


func _stream_encounter(kind: String, site: String, actor: Node3D, urgent := false) -> void:
	if web_assets == null or not EncounterModel.MODELS.has(kind):
		return
	var relevant := urgent or site == location or site == visual_asset_destination
	if is_instance_valid(actor):
		actor.show_stand_in(relevant)
	if not relevant:
		return
	if not is_instance_valid(actor) or not actor.mount_model():
		web_assets.request_asset(EncounterModel.MODELS[kind], urgent or site == location)


func position_mobs(entries: Array, combat: Variant) -> void:
	for mob in outdoor_mobs.values():
		mob.hide()
	var occupied := {}
	for entry in entries:
		var key := _mob_key(entry.kind, entry.location, 0)
		if not outdoor_mobs.has(key):
			outdoor_mobs[key] = _new_actor(entry.kind)
		var mob: Node3D = outdoor_mobs[key]
		_stream_encounter(entry.kind, entry.location, mob)
		if not performance.round_active() or performance.opponent != mob:
			mob.position = Vector3(entry.position[0], 0.0, entry.position[1])
		mob.set_enemy_size(entry)
		mob.show()
	for entry in room_encounters:
		if points.has(entry.location):
			var members: Array = entry.get("members", [])
			var stats: Array = entry.get("stats", [])
			for index in range(members.size()):
				var kind: String = members[index]
				var slot := int(entry.get("first_slot", 0)) + index
				occupied[_mob_key(kind, entry.location, slot)] = true
				var mob := _place_room_mob(kind, entry.location, slot)
				_stream_encounter(kind, entry.location, mob)
				if index < stats.size():
					mob.set_enemy_size(stats[index])

	for key in underground_mobs:
		underground_mobs[key].visible = occupied.has(key)
	if is_instance_valid(combat_actor):
		var previous_plate := combat_actor.get_node_or_null("RareNameplate") as Label3D
		if previous_plate != null:
			previous_plate.visible = not first_person
	combat_actor = null
	combat_label.hide()
	if combat == null:
		return
	var kind: String = str(combat.enemy_id).get_slice("-", 0)
	if not EncounterModel.MODELS.has(kind):
		return
	_stream_encounter(kind, location, null, true)
	if not dungeon_rooms.has(location):
		var key := _mob_key(kind, location, 0)
		combat_actor = outdoor_mobs.get(key)
		var position_hint: Variant = combat.get("details", {}).get("enemy_position")
		if combat_actor == null and combat.has("details"):
			combat_actor = _new_actor(kind)
			outdoor_mobs[key] = combat_actor
			combat_actor.position = (Vector3(position_hint[0], 0, position_hint[1]) if position_hint is Array
				else points[location] + PACK_OFFSETS[0])
		if combat_actor != null:
			combat_actor.mount_model()
			combat_actor.show()
			combat_actor.set_enemy_size(live_combat if live_combat is Dictionary else {})
			_set_combat_label(kind, combat)
		return
	var slot: Variant = combat.get("slot")
	if kind == "mimic":
		slot = -1
	combat_actor = _place_room_mob(kind, location, 0 if slot == null else int(slot))
	combat_actor.mount_model()
	combat_actor.set_enemy_size(live_combat if live_combat is Dictionary else {})
	_set_combat_label(kind, combat)


func _style_actor_name(label: Label3D) -> void:
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.render_priority = ACTOR_NAME_PRIORITY
	label.outline_render_priority = ACTOR_NAME_PRIORITY - 1


func _add_actor_overlay(actor: Node3D, overlay: Node3D) -> void:
	actor.add_child(overlay)
	overlay.add_to_group("actor_overlays")
	overlay.visible = not first_person


func _set_first_person(enabled: bool) -> void:
	if first_person == enabled:
		return
	first_person = enabled
	if lighting_mode == Lighting.DUNGEON:
		atmosphere.show_dungeon_fog(environment, first_person)
	for overlay: Node3D in get_tree().get_nodes_in_group("actor_overlays"):
		overlay.visible = not enabled
	for mob: Node3D in underground_mobs.values():
		var plate := mob.get_node_or_null("RareNameplate") as Label3D
		if plate != null:
			plate.visible = not enabled and mob != combat_actor
	combat_label.visible = not enabled and is_instance_valid(combat_actor)
	performance.set_overlays_visible(not enabled)


func _set_combat_label(kind: String, combat: Dictionary) -> void:
	var label: String = enemy_names.get(kind, "Opponent" if english_ui else "Противник")
	var stats: Dictionary = combat
	if (not stats.has("enemy_hp") and live_combat is Dictionary
			and live_combat.get("enemy_id") == combat.get("enemy_id")
			and live_combat.get("slot") == combat.get("slot")):
		stats = live_combat
	if stats.has("enemy_hp") and stats.has("enemy_max_hp"):
		label += " · " + str(int(stats.enemy_hp)) + " / " + str(int(stats.enemy_max_hp))
	var rare_plate := combat_actor.get_node_or_null("RareNameplate") as Label3D
	combat_label.modulate = Color.WHITE if rare_plate == null else rare_plate.modulate
	if rare_plate != null:
		rare_plate.hide()
	match str(stats.get("rank", "")):
		"elite": combat_label.modulate = Color("#f3b591")
		"rare": combat_label.modulate = Color("#a6d6f6")
		"epic": combat_label.modulate = Color("#e5bcff")
		"legendary": combat_label.modulate = Color("#ffdb8c")
		"boss": combat_label.modulate = Color("#ffbd71")
	combat_label.text = label
	_position_combat_label()
	combat_label.visible = not first_person


func _position_combat_label() -> void:
	var rare_plate := combat_actor.get_node_or_null("RareNameplate") as Label3D
	combat_label.position = rare_plate.global_position if rare_plate != null \
		else combat_actor.global_position + Vector3.UP * 2.38 * combat_actor.scale.y


func _mob_key(kind: String, room: String, slot: int) -> String:
	return "%s:%s:%d" % [room, kind, slot]


func _place_room_mob(kind: String, room: String, slot := 0) -> Node3D:
	var key := _mob_key(kind, room, slot)
	if not underground_mobs.has(key):
		var model := _new_actor(kind)
		model.reparent(dungeon_actors)
		if RARE_ENEMIES.has(kind):
			var rarity: Dictionary = RARE_ENEMIES[kind]
			var nameplate := Label3D.new()
			nameplate.name = "RareNameplate"
			var mark := "✹" if kind in ["boss", "overseer"] else "✦"
			nameplate.text = "%s %s" % [mark, enemy_names.get(kind, "")]
			nameplate.modulate = rarity.color
			nameplate.outline_modulate = Color("#331e26")
			_style_actor_name(nameplate)
			nameplate.pixel_size = 0.009
			nameplate.font_size = 40
			nameplate.position.y = 2.52
			nameplate.visible = not first_person
			model.add_child(nameplate)
		underground_mobs[key] = model
	var mob: Node3D = underground_mobs[key]
	if not performance.round_active() or performance.opponent != mob:
		mob.position = _room_mob_post(room, slot)
		var offset: Vector3 = mob.position - points[room]
		mob.rotation.y = atan2(-offset.x, -offset.z)
	mob.show()
	return mob


func _room_mob_post(room: String, slot: int) -> Vector3:
	if slot == -1:
		return chest_posts.get(room, points[room] + CHEST_OFFSET)
	return points[room] + PACK_OFFSETS[clampi(slot, 0, PACK_OFFSETS.size() - 1)]


func position_chests(entries: Array) -> void:
	var visible_rooms := {}
	for chest in entries:
		var room: String = chest.location
		if not points.has(room):
			continue
		visible_rooms[room] = true
		if not chests.has(room):
			var model := EncounterModel.new("chest")
			dungeon_details.add_child(model)
			model.position = _room_mob_post(room, -1)
			model.rotation.y = atan2(-CHEST_OFFSET.x, -CHEST_OFFSET.z)
			chests[room] = model
		if chest.open:
			chests[room].open_chest()
	for room in chests.keys():
		if not visible_rooms.has(room):
			chests[room].queue_free()
			chests.erase(room)


func _show_interrupted_enemy(model: Node3D) -> void:
	if not model is EncounterModel or model.exit_duration("interrupted") <= 0.0:
		return
	var departing: Node3D = model.departure_copy()
	model.get_parent().add_child(departing)
	var direction := ground_position.direction_to(model.position)
	combat_departures.append({"model": departing, "age": 0.0, "direction": direction})


func _update_combat_departures(delta: float) -> void:
	for index in range(combat_departures.size() - 1, -1, -1):
		var row: Dictionary = combat_departures[index]
		row.age += delta
		if row.model.animate_exit("interrupted", row.age, row.direction):
			row.model.queue_free()
			combat_departures.remove_at(index)


func position_npcs(entries: Array) -> void:
	civilian_attacks.clear()
	var occupied := {}
	for slot: int in tavern_seats.values():
		occupied[slot] = true
	var retained := {}
	for npc: Dictionary in entries:
		if npc.location != "tavern" or npc.get("routine") != "tavern" or npc.get("transition"):
			continue
		var slot: int = npc_seats.get(npc.id, {}).get("slot", -1)
		if slot >= 0 and not occupied.has(slot):
			retained[npc.id] = slot
			occupied[slot] = true
	npc_seats.clear()
	var tavern_guest := 0
	for npc in entries:
		var look: Dictionary = npc.get("look", {})
		var id: String = npc.id
		var routine: String = npc.get("routine", "")
		npc_routines[id] = routine
		var transition: Variant = npc.get("transition")
		if look.is_empty():
			continue
		if npcs.has(id):
			npcs[id].set_level(float(npc.get("level", look.get("level", 1))))
		if transition is Dictionary:
			var moving := _npc_avatar(npc, look)
			npc_room_walks.erase(id)
			var previous: Dictionary = npc_walks.get(id, {})
			if previous.is_empty() or previous.leg.start_tick != transition.start_tick:
				var route := WalkRoute.new()
				if transition.has("path"):
					route.set_path(transition.path, transition.get("heights", []))
				else:
					route.add(Vector3(transition.origin[0], 0, transition.origin[1]))
					route.add(Vector3(transition.target[0], 0, transition.target[1]))
				npc_walks[id] = {"leg": transition, "route": route}
				moving.position = route.at(route.length * float(transition.progress))
				moving.clear_anchor()
				moving.set_seated(false)
				moving.set_activity("walk", {"actor_id": id, "role": "npc"})
				moving.visible = _adventurer_visible(moving.position, true, NPC_DOOR_PLANE)
			npc_locations.erase(id)
			if npc_prop_keys.erase(id):
				moving.clear_props()
			continue
		if routine == "sleep":
			npc_locations.erase(id)
			npc_room_walks.erase(id)
			var inbound: Dictionary = npc_walks.get(id, {})
			if not inbound.is_empty() and inbound.leg.get("to") == npc.location \
					and _leg_fraction(inbound.leg, render_tick + phase_offset) < 1.0:
				inbound["hide_on_arrival"] = true
				continue
			npc_walks.erase(id)
			if npcs.has(id):
				var sleeper: HeroAvatar = npcs[id]
				if npc_prop_keys.erase(id):
					sleeper.clear_props()
				sleeper.clear_anchor()
				sleeper.set_seated(false)
				sleeper.hide()
			continue
		var arriving := npc_walks.erase(id)
		if npc.location == null:
			npc_locations.erase(npc.id)
			if npcs.has(npc.id):
				npcs[npc.id].hide()
				if npc_prop_keys.erase(npc.id):
					npcs[npc.id].clear_props()
			continue
		if TABLE_SERVICE.has(id) and routine in ["", "work"]:
			if not npcs.has(npc.id):
				var server := HeroAvatar.new()
				server.full_catalog = web_assets == null
				add_child(server)
				var in_tavern: bool = npc.id == "tavern_server"
				server.prepare_table_service(look, Color("#dfc6a1") if in_tavern else Color("#ad8c5d"))
				server.set_level(float(npc.get("level", look.get("level", 1))))
				InteriorLighting.include(server)
				var nameplate := Label3D.new()
				nameplate.text = npc.label
				_style_actor_name(nameplate)
				nameplate.font_size = 40
				nameplate.pixel_size = 0.0055
				nameplate.position.y = ACTOR_NAME_HEIGHT
				_add_actor_overlay(server, nameplate)
				npcs[npc.id] = server
			npc_locations[npc.id] = npc.location
			npcs[npc.id].set_activity(npc.get("activity", "serve"),
				{"actor_id": npc.id, "role": "npc", "indoors": true})
			continue
		if not points.has(npc.location):
			continue
		var actor := _npc_avatar(npc, look)
		var previous := actor.position
		npc_locations[id] = npc.location
		var injury: Dictionary = npc.get("injury", {})
		var seated: bool = routine in ["meal", "tavern"] and town != null and town.rooms.has(npc.location)
		actor.clear_anchor()
		actor.set_seated(seated)
		actor.set_activity(npc.get("activity", "idle"), {
			"actor_id": id, "role": "npc", "indoors": town != null and town.rooms.has(npc.location), "seated": seated,
			"injured": not injury.is_empty(), "tick": snapshot_tick,
		})
		if not injury.is_empty() and snapshot_tick < float(injury.flee):
			civilian_attacks[npc.id] = injury
		if npc.location == "market" and MARKET_POSTS.has(id) and routine in ["", "work"]:
			actor.position = MARKET_POSTS[id]
			actor.visible = not dungeon_open
		elif npc.get("standing_position") is Array:
			var standing: Array = npc.standing_position
			actor.position = Vector3(standing[0], 0, standing[1])
			actor.visible = _adventurer_visible(actor.position, true, NPC_DOOR_PLANE)
		elif GUILD_POSTS.has(npc.location):
			npcs[npc.id].position = points[npc.location] + GUILD_POSTS[npc.location]
			npcs[npc.id].visible = guild_open
		elif town != null and town.rooms.has(npc.location):
			actor.position = town.npc_position(npc.location, id)
			actor.visible = town.room_is_open(npc.location)
			if npc.location == "tavern" and routine == "tavern":
				var slot: int = retained.get(id, -1)
				if slot < 0:
					while occupied.has(tavern_guest):
						tavern_guest += 1
					slot = tavern_guest
					occupied[slot] = true
				var station: Dictionary = town.tavern_guest(slot)
				station["slot"] = slot
				actor.position = station.position
				actor.set_seated(station.seated)
				npc_seats[id] = station
		elif npc.location in SURFACE_POSTS or not routine.is_empty():
			var anchor: Array = npc.get("position", [])
			actor.position = Vector3(anchor[0], 0, anchor[1]) if anchor.size() >= 2 else points[npc.location]
			actor.position += PORT_STATIONS.get(id, Vector3(0.95, 0, 0.52)) if routine in ["", "work"] else Vector3.ZERO
			actor.visible = not dungeon_open
		else:
			actor.hide()
		_update_npc_props(actor, id, npc.location, npc.get("activity", "idle"))
		if arriving and town != null and town.rooms.has(npc.location):
			var exit := WalkRoute.new()
			for step: Vector3 in town.room_path(npc.location, previous, actor.position):
				exit.add(step)
			if exit.length > 0.20:
				npc_room_walks[id] = {"route": exit, "distance": 0.0}
		if npc_room_walks.has(id):
			actor.position = previous
			actor.set_seated(false)
			actor.set_activity("walk", {"actor_id": id, "role": "npc"})


func _npc_avatar(npc: Dictionary, look: Dictionary) -> HeroAvatar:
	var id: String = npc.id
	if npcs.has(id):
		return npcs[id]
	var actor := HeroAvatar.new()
	actor.full_catalog = web_assets == null
	add_child(actor)
	if TABLE_SERVICE.has(id):
		actor.prepare_table_service(look, Color("#dfc6a1") if id == "tavern_server" else Color("#ad8c5d"))
	else:
		actor.configure(look.gender, look.equipment, look.equipment_details, false, look.appearance)
	actor.set_level(float(npc.get("level", look.get("level", 1))))
	InteriorLighting.include(actor)
	actor.rotation.y = 0.36 if id == "guard" else -0.16
	var shopkeeper := id in SHOPKEEPERS.values()
	if TABLE_SERVICE.has(id) or PORT_STATIONS.has(id) or shopkeeper:
		var nameplate := Label3D.new()
		nameplate.text = npc.get("speaker_name", npc.get("label", "")) if shopkeeper else npc.get("label", "")
		_style_actor_name(nameplate)
		nameplate.font_size = 40
		nameplate.pixel_size = 0.0055
		nameplate.position.y = 1.95 if shopkeeper else ACTOR_NAME_HEIGHT
		_add_actor_overlay(actor, nameplate)
	npcs[id] = actor
	return actor


func _update_npc_props(actor: HeroAvatar, id: String, site: String, activity: String) -> void:
	if not actor.uses_mixamo():
		return
	var station: Dictionary = AnimationSet.STATIONS.get(id, AnimationSet.DEFAULT_STATION)
	actor.position += Vector3(station.offset)
	actor.rotation.y = float(station.yaw)
	var key := [site, activity]
	if npc_prop_keys.get(id) == key:
		return
	npc_prop_keys[id] = key
	actor.clear_props()
	var pose: Dictionary = AnimationSet.NPC.get(activity, {})
	var held: Dictionary = pose.get("actor_props", {}).get(id, pose.get("held", {}))
	for side: String in held:
		NpcProps.hold(actor, held[side], side)
	var outside := site in SURFACE_POSTS
	if pose.has("outdoor_station_prop") and outside:
		NpcProps.place(actor, pose.outdoor_station_prop, actor.to_global(Vector3(0, 0, 0.55)), actor.rotation.y)
	if pose.has("placed"):
		NpcProps.place(actor, pose.placed, actor.to_global(Vector3(0, 0.88, 0.48)), actor.rotation.y)
	if pose.has("linked") and station.rope_anchor is Vector3:
		var anchor := actor.to_global(station.rope_anchor)
		NpcProps.place(actor, pose.station_prop, Vector3(anchor.x, actor.global_position.y, anchor.z))
		NpcProps.link(actor, pose.linked, anchor)


func _update_table_service(delta: float) -> void:
	for id in TABLE_SERVICE:
		var server: Node3D = npcs.get(id)
		if server == null or not server.visible or npc_routines.get(id, "") not in ["", "work"]:
			continue
		var route: Array = TABLE_SERVICE[id]
		var clock := render_tick / TICKS_PER_SECOND / 3.0
		if server is HeroAvatar and server.uses_mixamo():
			var progress := fposmod(clock, route.size() + 2.0)
			server.set_activity("serve", {"actor_id": id, "role": "npc", "indoors": true, "service_stop": progress < 2.0})
			clock = maxf(0.0, progress - 2.0)
		var index := posmod(floori(clock), route.size())
		var next_index := (index + 1) % route.size()
		var from: Vector3 = route[index]
		var to: Vector3 = route[next_index]
		if id == "tavern_server":
			from = town.tavern_seat([from.x, from.z])
			to = town.tavern_seat([to.x, to.z])
		var next := from.lerp(to, smoothstep(0.12, 0.87, fposmod(clock, 1.0)))
		var stride := server.position.distance_to(next)
		server.position = next
		var facing := to - from
		server.rotation.y = lerp_angle(server.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 8.0))
		if stride > 5.0:
			stride = 0.0
		server.animate(delta, stride, stride / maxf(delta, 0.001), "idle", 1.0)
		server.carry_tray()


func _set_adventurers(members: Array, waiting: Array) -> void:
	var present := {}
	for member: Dictionary in waiting:
		present[member.id] = true
	for id: String in adventurers.keys():
		if not id.begins_with("traveler-") or present.has(id):
			continue
		adventurers[id].queue_free()
		adventurers.erase(id)
		adventurer_walkers.erase(id)
	var previous := party_members
	var previous_outings := solo_outings
	party_members = {}
	guild_waiting.clear()
	solo_outings = {}
	for member in members:
		party_members[member.id] = true
	for member in waiting:
		if member.get("outing") is Dictionary:
			solo_outings[member.id] = member.outing
		else:
			guild_waiting[member.id] = true
	for member in members + waiting:
		var id: String = member.id
		if not adventurers.has(id):
			var model := HeroAvatar.new()
			model.full_catalog = web_assets == null
			add_child(model)
			var name_anchor := Node3D.new()
			_add_actor_overlay(model, name_anchor)
			var nameplate := Label3D.new()
			nameplate.text = member.name
			nameplate.modulate = Color.from_string(str(member.get("class_color")), Color.WHITE)
			_style_actor_name(nameplate)
			nameplate.pixel_size = 0.009
			nameplate.font_size = 32
			name_anchor.position.y = ACTOR_NAME_HEIGHT
			name_anchor.add_child(nameplate)
			if member.get("class_icon") != null:
				var icon := Sprite3D.new()
				icon.texture = CLASS_ICONS
				icon.region_enabled = true
				icon.region_rect = Rect2(int(member.class_icon) * CLASS_ICON_SIZE, 0, CLASS_ICON_SIZE, CLASS_ICON_SIZE)
				icon.modulate = nameplate.modulate
				icon.billboard = nameplate.billboard
				icon.no_depth_test = nameplate.no_depth_test
				icon.render_priority = nameplate.render_priority
				icon.pixel_size = nameplate.pixel_size
				icon.position = nameplate.position
				var font: Font = ThemeDB.get_default_theme().default_font
				var text_width := font.get_string_size(nameplate.text, HORIZONTAL_ALIGNMENT_LEFT, -1, nameplate.font_size).x
				nameplate.offset.x = CLASS_ICON_SIZE / 2.0
				icon.offset.x = -text_width / 2.0
				name_anchor.add_child(icon)
			adventurers[id] = model
			var guild_route := WalkRoute.new()
			guild_route.set_path(member.get("guild_path", []))
			adventurer_walkers[id] = {"guild": guild_route, "guild_distance": 0.0,
				"name_anchor": name_anchor,
				"trail_distance": 0.0, "solo_route": WalkRoute.new(), "solo_distance": 0.0,
				"solo_leg": {}, "solo_tick": -1.0, "last_end": -1, "initialized": false,
				"joining": false, "leaving": false, "table_walk": {}}
			model.hide()
		var model: Node3D = adventurers[id]
		var outing: Dictionary = solo_outings.get(id, {})
		var walk: Dictionary = adventurer_walkers[id]
		walk.member = member
		walk.in_bed = walk.get("in_bed", false) and not outing.get("travel") and (
			outing.get("rest_bed") != null or outing.get("hospital_bed") != null)
		_present_adventurer(model, member, walk.in_bed, walk.table_walk.get("seated", false))
		if member.get("pet") is String and not companion_pets.has(id):
			var pet := _new_actor(member.pet)
			pet.scale *= 0.68
			companion_pets[id] = pet
		if party_members.has(id) and not previous.has(id):
			walk.joining = walk.initialized and location == "guild_board"
			var last_visit: Dictionary = previous_outings.get(id, {})
			walk.join_from_stand = (last_visit.get("location") == "guild_board"
				and last_visit.get("standing_position") is Array and walk.solo_leg.is_empty())
			walk.trail_distance = party_trail.length
			if not walk.joining:
				model.position = party_trail.at(party_trail.length)
			walk.initialized = true
			walk.solo_leg = {}
			walk.solo_tick = -1.0
		elif previous.has(id) and not party_members.has(id):
			walk.leaving = not walk.joining and not party_trail.points.is_empty()
			walk.leave_distance = party_trail.length
			if travel.get("destination") == location and not travel.get("portal", false):
				walk.leave_distance += maxf(0.0, hero_route.length - visual_distance)
			walk.joining = false
			walk.last_end = -1
		elif not walk.initialized and guild_waiting.has(id):
			model.position = walk.guild.at(0.0)
			walk.initialized = true


func _present_adventurer(model: HeroAvatar, member: Dictionary, in_bed: bool, at_table := false) -> void:
	model.configure(member.get("gender", "male"), member.get("equipment", {}), member.get("equipment_details", {}),
		in_bed, member.get("appearance", {}), float(member.get("level", 1)))
	var activity: String = member.get("activity", "idle")
	if in_bed:
		activity = "sleep"
	elif activity == "sleep" or (not at_table and activity in ["sit", "drink", "cards", "social"]):
		activity = "walk"
	model.set_activity(activity, {
		"actor_id": member.id, "role": "party", "class_id": member.get("class_id", ""),
		"seated": at_table, "tick": snapshot_tick,
	})
	InteriorLighting.include(model)


func _seat_tavern_adventurers(activity: Variant) -> void:
	var requests := {}
	if dining and location == "tavern":
		requests["hero"] = {"actors": ["hero"] + party_members.keys(),
			"started": int(dining_since), "partner": activity.get("speaker_id", "")}
	for id: String in solo_outings:
		var outing: Dictionary = solo_outings[id]
		var pastime: Variant = outing.get("pastime")
		if (not party_members.has(id) and outing.location == "tavern" and not outing.get("travel")
				and not outing.get("fighting", false) and outing.get("position") is Array
				and pastime is Dictionary and pastime.get("target") == "tavern"
				and int(pastime.get("until", 0)) > int(outing.tick)):
			requests[id] = {"actors": [id], "started": int(pastime.get("started", 0)),
				"partner": pastime.get("speaker_id", "")}
	var occupied := {}
	var previous := tavern_seats
	tavern_seats = {}
	for id: String in requests:
		if requests[id] == tavern_sessions.get(id) and previous.has(id):
			for actor: String in requests[id].actors:
				var slot: int = previous[actor]
				tavern_seats[actor] = slot
				occupied[slot] = true
	for id: String in requests:
		if tavern_seats.has(id):
			continue
		var request: Dictionary = requests[id]
		var actors: Array = request.actors
		var slots := Town.tavern_table_slots(actors.size(), occupied, hash([id, request.started]),
			last_tavern_stools.get(id, -1), tavern_seats.get(request.partner, -1))
		for index in slots.size():
			tavern_seats[actors[index]] = slots[index]
			occupied[slots[index]] = true
		if not slots.is_empty():
			last_tavern_stools[id] = slots[0]
	tavern_sessions = requests


func _update_adventurers(delta: float) -> void:
	var index := 0
	var reserved_guild_table := _hero_guild_table() if dining and location == "guild_board" else -1
	var blocked_tables: Array[int] = []
	for data: Dictionary in guild_card_tables.values():
		blocked_tables.append(data.table)
		var table_view: Node3D = data.model
		table_view.show_time((render_tick - data.started) / TICKS_PER_SECOND)
	if reserved_guild_table >= 0 and reserved_guild_table not in blocked_tables:
		blocked_tables.append(reserved_guild_table)
	var guild_chat_seats := _guild_chat_seating(blocked_tables, reserved_guild_table)
	var first_trail_distance := party_trail.length
	for id in adventurers:
		var model: HeroAvatar = adventurers[id]
		var walk: Dictionary = adventurer_walkers[id]
		var pet: Node3D = companion_pets.get(id)
		var previous := model.position
		var support: String = performance.assistance.get(id, "") if performance.round_active() else ""
		var action := "idle"
		var elapsed := 1.0
		var on_trail := false
		var seat := Vector3.INF
		var table := Vector3.ZERO
		var sip := false
		var table_age := 0.0
		var at_guild := false
		var bed := Vector3.ZERO
		var bedroom := ""
		if walk.leaving:
			var next_distance := minf(walk.leave_distance, party_trail.length)
			walk.trail_distance = move_toward(walk.trail_distance, next_distance, 4.6 * delta)
			model.position = party_trail.at(walk.trail_distance)
			walk.leaving = walk.trail_distance < walk.leave_distance
			on_trail = true
		elif party_members.has(id):
			index += 1
			if walk.joining:
				first_trail_distance = minf(first_trail_distance, walk.trail_distance)
				if walk.join_from_stand:
					var board: Vector3 = walk.guild.at(walk.guild.length)
					model.position = model.position.move_toward(board, 3.5 * delta)
					walk.joining = not model.position.is_equal_approx(board)
				else:
					_walk_guild(model, walk, walk.guild.length, delta)
					walk.joining = walk.guild_distance < walk.guild.length
				model.visible = guild_open
			else:
				var waiting_at_transition: bool = party_downstairs or travel.get("portal", false)
				var target := party_trail.length if waiting_at_transition and index == 1 else 					maxf(party_trail.distances[0], party_trail.length - (index - int(waiting_at_transition)) * 0.86)
				walk.trail_distance = move_toward(walk.trail_distance, maxf(walk.trail_distance, target), 5.8 * delta)
				if walk.table_walk.is_empty():
					model.position = party_trail.at(walk.trail_distance)
				on_trail = true
			if live_combat is Dictionary and is_instance_valid(combat_actor) and not walk.joining:
				var rear: Array = live_combat.get("rear_line", [])
				if rear.has(id) or rear.has("hero"):
					var origin: Vector3 = points[location]
					var forward := origin.direction_to(combat_actor.position)
					var across := forward.cross(Vector3.UP)
					var lane := float((index + 1) / 2) * (1.0 if index % 2 else -1.0)
					var offset := -.9 if rear.has(id) else .65
					var compact := .55 if dungeon_open else 1.0
					var station := origin + (forward * offset + across * lane * .65) * compact
					model.position = previous.move_toward(station, 3.0 * delta)
			match support:
				"assist_shoot", "assist_hunt":
					action = "shoot"
				"assist_spell", "assist_heal":
					action = "magic"
				"assist_attack":
					action = "attack"
				"assist_guard":
					action = "defend"
			if not support.is_empty():
				action = performance.round_action(id, action)
				elapsed = performance.round_age
		elif solo_outings.has(id):
			var joining_view: bool = walk.solo_tick < 0.0
			_update_solo_walk(model, walk, solo_outings[id], delta)
			var outing: Dictionary = solo_outings[id]
			if not outing.get("travel") and walk.solo_leg.is_empty():
				if outing.location == "tavern_upper":
					bedroom = "tavern"
					bed = _bed_position(tavern_beds, outing.get("rest_bed"))
				elif outing.location == "hospital":
					bedroom = "hospital"
					bed = _bed_position(hospital_beds, outing.get("hospital_bed"))
				if bed != Vector3.ZERO and town != null:
					var anchor: Node3D = town.rooms[bedroom].anchor
					var bedside := anchor.to_global(Vector3(bed.x, bed.y - .693,
						bed.z + 1.18 if bedroom == "tavern" else bed.z))
					if joining_view or walk.in_bed:
						model.position = bedside
					else:
						model.position = model.position.move_toward(bedside, 2.25 * delta)
					if not model.position.is_equal_approx(bedside):
						bed = Vector3.ZERO
					elif not walk.in_bed:
						walk.in_bed = true
						_present_adventurer(model, walk.member, true)
					model.visible = _adventurer_visible(model.position, true)
			at_guild = (model.visible and outing.location == "guild_board" and walk.solo_tick >= 0.0
				and walk.solo_leg.is_empty() and not outing.get("travel") and not outing.get("fighting", false))
			if outing.get("fighting", false) and model.visible:
				action = "attack"
				elapsed = fposmod(idle_clock / 1.5, 1.0)
				var opponent: Variant = outing.get("opponent")
				var foe: Node3D
				if opponent is String:
					foe = _background_opponent(opponent, outing.location, model, elapsed)
					if foe != null:
						var facing := foe.position - model.position
						model.rotation.y = atan2(facing.x, facing.z)
				var cast: Dictionary = outing.get("cast", {})
				if not cast.is_empty() and cast.seq != walk.get("cast_seq", -1):
					walk.cast_seq = cast.seq
					walk.cast_age = 0.0
					walk.cast_style = SpellVisuals.profile(cast.id)
				var cast_style: Array = walk.get("cast_style", [])
				var cast_age: float = walk.get("cast_age", 1.0)
				if not cast_style.is_empty() and cast_age < .8:
					action = SpellVisuals.animation_action(cast_style)
					elapsed = cast_age
					walk.cast_age = cast_age + delta
					if foe != null or cast_style[1] != "projectile":
						var target := foe.global_position if foe != null else model.global_position
						var release: float = SpellVisuals.RELEASE_SECONDS.get(cast_style[0], .24)
						performance.present_book_cast(model, model, target, cast_style, cast_age, cast_age + delta, release, false)

			var pastime: Variant = outing.get("pastime")
			if (model.visible and walk.solo_leg.is_empty() and not outing.get("travel")
					and pastime is Dictionary and pastime.get("target") == outing.location
					and int(pastime.get("until", 0)) > int(outing.tick)):
				table_age = (walk.solo_tick - float(pastime.get("started", outing.tick))) / TICKS_PER_SECOND
				if tavern_seats.has(id) and town != null:
					var station: Dictionary = town.tavern_guest(tavern_seats[id])
					seat = station.position
					table = station.facing
					sip = pastime.get("action") == "tavern_drink"
		elif not walk.solo_leg.is_empty():
			_finish_outing_walk(model, walk, delta)
		else:
			model.visible = guild_open
			_walk_guild(model, walk, 0.0, delta)
			at_guild = guild_open and walk.guild_distance <= 0.001
		var card_seat: Dictionary = guild_card_seats.get(id, {}) if at_guild else {}
		if not card_seat.is_empty():
			table = PlaceDetails.TABLES[card_seat.table]
			seat = PlaceDetails.guild_seat(card_seat.table, card_seat.seat)
			table_age = (render_tick - card_seat.host_started) / TICKS_PER_SECOND
		elif at_guild and reserved_guild_table >= 0 and id == guild_tablemate:
			table = PlaceDetails.TABLES[reserved_guild_table]
			seat = PlaceDetails.guild_seat(reserved_guild_table, 1)
			table_age = (render_tick - dining_since) / TICKS_PER_SECOND + 1.4
		elif at_guild and guild_chat_seats.has(id):
			var assignment: Dictionary = guild_chat_seats[id]
			table = PlaceDetails.TABLES[assignment.table]
			seat = PlaceDetails.guild_seat(assignment.table, assignment.seat)
			table_age = assignment.age
		if at_guild and seat != Vector3.INF:
			table.x = seat.x
		if on_trail:
			first_trail_distance = minf(first_trail_distance, walk.trail_distance)
			model.visible = _adventurer_visible(model.position, false)
			if (_can_approach_table() and location == "tavern" and party_members.has(id)
					and tavern_seats.has(id)):
				var station: Dictionary = town.tavern_guest(tavern_seats[id])
				seat = station.position
				table = station.facing
				table_age = (render_tick - dining_since) / TICKS_PER_SECOND + index * 0.6
		var was_seated: bool = walk.table_walk.get("seated", false)
		if seat == Vector3.INF:
			if not walk.table_walk.is_empty() and on_trail:
				var catch_up := party_trail.at(walk.trail_distance)
				model.position = model.position.move_toward(catch_up, 3.4 * delta)
				if model.position.is_equal_approx(catch_up):
					walk.table_walk.clear()
				else:
					walk.table_walk["seated"] = false
			else:
				walk.table_walk.clear()
		elif not _walk_to_table(model, walk.table_walk, seat, "guild_board" if at_guild else "tavern", delta):
			seat = Vector3.INF
		var seated_now := seat != Vector3.INF
		if was_seated != seated_now:
			_present_adventurer(model, walk.member, walk.in_bed, seated_now)
		model.set_seated(seated_now)
		var name_anchor: Node3D = walk.name_anchor
		name_anchor.position = Vector3.UP * ACTOR_NAME_HEIGHT
		var motion := model.position - previous
		var step := motion.length() if motion.length() < 1.0 else 0.0
		if model.visible:
			var facing := motion if step > 0.0001 else Vector3.ZERO
			if combat_actor != null and party_members.has(id) and facing.is_zero_approx():
				facing = (avatar.position if support == "assist_heal" else combat_actor.position) - model.position
			elif at_guild and facing.is_zero_approx():
				facing = points.guild_board + Vector3(0, 0, -1.25) - model.position
			if Vector2(facing.x, facing.z).length_squared() > 0.00001:
				model.rotation.y = lerp_angle(model.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 12.0))
			model.animate(delta, step, step / maxf(delta, 0.001), action, elapsed)
			if bed != Vector3.ZERO:
				_place_sleeping_guest(model, bed, bedroom)
				name_anchor.position = Vector3.UP * (1.12 / model.scale.y)
			elif seat != Vector3.INF:
				var across := table - seat
				model.rotation.y = atan2(across.x, across.z)
				if card_seat.is_empty():
					model.sit_at_table(table_age, seat - model.position, sip)
				else:
					model.card_game_pose(table_age, seat - model.position, card_seat.seat)
				name_anchor.position = model.to_local(seat) + Vector3.UP * (ACTOR_NAME_HEIGHT - 0.31)
			else:
				model.clear_anchor()
			model.sway_intoxicated(float(walk.member.get("intoxication", 0)), idle_clock + index * 1.3, delta,
				bed == Vector3.ZERO and seat == Vector3.INF and not less_motion)
			if solo_outings.get(id, {}).get("praying", false):
				model.prayer_pose(1.0, idle_clock)
		if pet != null:
			pet.visible = model.visible and on_trail and party_members.has(id)
			if pet.visible:
				var pet_at := maxf(party_trail.distances[0], walk.trail_distance - 0.74)
				pet.position = party_trail.at(pet_at)
				pet.rotation.y = model.rotation.y
				var lunge := 0.0
				if support == "assist_hunt" and combat_actor != null:
					lunge = sin(clampf(performance.round_age / 0.64, 0, 1) * PI)
					var prey := combat_actor.position - pet.position
					pet.rotation.y = atan2(prey.x, prey.z)
				pet.animate_pet(delta, step, step / maxf(delta, 0.001), lunge)
			elif guild_waiting.has(id) and location == "guild_kennel" and guild_open:
				pet.show()
				pet.position = points.guild_kennel + Vector3(-0.59, 0, -0.43)
				pet.rotation.y = -0.72
				pet.animate_pet(delta, 0.0, 0.0, 0.0)
	party_trail.discard_before(first_trail_distance - 2.6)


func _guild_chat_seating(blocked_tables: Array[int], reserved_guild_table: int) -> Dictionary:
	var seats := {}
	for id: String in solo_outings:
		var outing: Dictionary = solo_outings[id]
		var activity: Variant = outing.get("pastime")
		if (outing.location != "guild_board" or outing.get("travel") or activity is not Dictionary
				or activity.get("action") != "guild_chat" or int(activity.until) <= int(outing.tick)):
			continue
		var partner: String = activity.get("speaker_id", "")
		if seats.has(id) or seats.has(partner) or (reserved_guild_table >= 0 and guild_tablemate in [id, partner]):
			continue
		var assignment := PlaceDetails.guild_guest_slot(0, blocked_tables)
		if assignment.x < 0:
			break
		blocked_tables.append(assignment.x)
		var age := (float(outing.tick) - float(activity.started)) / TICKS_PER_SECOND
		seats[id] = {"table": assignment.x, "seat": 0, "age": age}
		if adventurers.has(partner) and not party_members.has(partner):
			seats[partner] = {"table": assignment.x, "seat": 1, "age": age + 1.4}
	return seats


func _background_opponent(kind: String, site: String, target: Node3D, phase: float) -> Node3D:
	var foe: Node3D = outdoor_mobs.get(_mob_key(kind, site, 0))
	if foe == null or not foe.visible or foe == combat_actor:
		return null
	var facing := target.position - foe.position
	foe.rotation.y = atan2(facing.x, facing.z)
	background_opponents[foe] = sin(clampf(phase, 0.0, 1.0) * PI)
	return foe


func _update_pursuit(chase: Dictionary, delta: float, other_foes: Array[Node3D]) -> Node3D:
	if chase.is_empty() or render_tick < float(chase.start):
		return null
	var foe: Node3D = outdoor_mobs.get(_mob_key(chase.enemy, chase.site, 0))
	if foe == null or not foe.visible or foe == combat_actor or foe in other_foes:
		return null
	var start := Vector3(chase["from"][0], 0.0, chase["from"][1])
	var target := Vector3(chase.to[0], 0.0, chase.to[1])
	var duration := maxf(1.0, float(chase.until) - float(chase.start))
	var phase := clampf((render_tick - float(chase.start)) / duration, 0.0, 1.0)
	var fleeing: bool = chase.get("fleeing", false)
	var progress := smoothstep(0.0, 1.0, phase)
	if fleeing:
		# Follow the exposed route outward, then return to the den at the safe boundary.
		var max_distance := duration / TICKS_PER_SECOND * 2.15
		progress = sin(PI * phase) * minf(1.0, max_distance / maxf(0.001, start.distance_to(target)))
	var next := start.lerp(target, progress)
	var moved := foe.position.distance_to(next)
	var direction := target - start
	if direction.length_squared() > 0.001:
		foe.rotation.y = atan2(direction.x, direction.z)
	foe.position = next
	if phase < 1.0:
		foe.animate_round(delta, phase, moved, sin(phase * PI) * 0.75)
	else:
		foe.reset_round()
	return foe


func _adventurer_visible(at: Vector3, independent: bool, room_front := -0.40) -> bool:
	if dungeon_open:
		return not independent
	if guild != null and at.distance_to(guild.position) < guild_radius:
		return guild_open
	if town != null:
		var room: String = town.interior_at(at, room_front)
		if room == "tavern" and at.y >= Town.TAVERN_UPPER - .38:
			return town.tavern_upstairs.visible
		return room.is_empty() or town.room_is_open(room)
	return true


func _walk_guild(model: Node3D, walk: Dictionary, goal: float, delta: float) -> void:
	walk.guild_distance = move_toward(walk.guild_distance, goal, 3.5 * delta)
	model.position = walk.guild.at(walk.guild_distance)


func _finish_outing_walk(model: Node3D, walk: Dictionary, delta: float) -> void:
	var route: WalkRoute = walk.solo_route
	walk.solo_distance = _advance_walk(walk.solo_distance, route.length, route.length, walk.solo_leg, delta)
	model.position = route.at(walk.solo_distance)
	model.visible = _adventurer_visible(model.position, true)
	if walk.solo_distance >= route.length:
		walk.guild_distance = walk.guild.length
		walk.solo_leg = {}
		walk.solo_tick = -1.0


func _update_solo_walk(model: Node3D, walk: Dictionary, outing: Dictionary, delta: float) -> void:
	var point: Variant = outing.get("position")
	if not point is Array:
		model.hide()
		walk.solo_tick = -1.0
		walk.solo_leg = {}
		return
	var next: Dictionary = outing.travel if outing.get("travel") is Dictionary else {}
	var standing: Variant = outing.get("standing_position")
	var floor_y := Town.TAVERN_UPPER if outing.location == "tavern_upper" else 0.0
	if outing.get("arena_searching", false):
		if walk.solo_tick < 0.0:
			model.position = Vector3(point[0], 0, point[1])
		walk.solo_tick = float(outing.tick)
		walk.last_end = int(outing.tick)
		walk.initialized = true
		walk.solo_leg = {}
		model.visible = _adventurer_visible(model.position, true)
		return
	if walk.solo_tick < 0.0:
		var arrival := Vector3(point[0], floor_y, point[1])
		if walk.initialized and outing.location == "guild_board" and walk.guild_distance < walk.guild.length:
			_walk_guild(model, walk, walk.guild.length, delta)
			model.visible = guild_open
			return
		if standing is Array:
			if not walk.initialized or not model.position.is_equal_approx(arrival):
				model.position = Vector3(standing[0], 0, standing[1])
		else:
			model.position = arrival
		walk.solo_tick = float(outing.tick)
		walk.initialized = true
		walk.last_end = int(outing.tick)
		if not next.is_empty():
			walk.last_end = int(next.start_tick)
	else:
		walk.solo_tick = minf(walk.solo_tick + delta * TICKS_PER_SECOND, float(outing.tick) + 1.0)
	if walk.solo_leg.is_empty():
		var available: Array = outing.get("completed", []).duplicate()
		if not next.is_empty():
			available.append(next)
		for leg in available:
			if int(leg.end_tick) > walk.last_end:
				walk.solo_leg = leg
				walk.solo_distance = 0.0
				_load_walk_route(walk.solo_route, leg)
				break
	if not walk.solo_leg.is_empty():
		walk.erase("synced_stop")
		var leg: Dictionary = walk.solo_leg
		var route: WalkRoute = walk.solo_route
		var goal := _leg_fraction(leg, walk.solo_tick) * route.length
		walk.solo_distance = _advance_walk(walk.solo_distance, goal, route.length, leg, delta)
		model.position = route.at(walk.solo_distance)
		if walk.solo_distance >= route.length:
			walk.last_end = int(leg.end_tick)
			walk.solo_leg = {}
	elif standing is Array and walk.table_walk.is_empty():
		var at := Vector3(standing[0], floor_y, standing[1])
		model.position = model.position.move_toward(at, 3.0 * delta)
	elif next.is_empty() and walk.table_walk.is_empty() and not walk.in_bed:
		var at := Vector3(point[0], floor_y, point[1])
		var at_guild: bool = (outing.location == "guild_board" and guild != null
			and model.position.distance_to(guild.position) < guild_radius)
		# If the server no longer has the missed legs, resume from its stationary position.
		if not model.position.is_equal_approx(at) and not at_guild and walk.get("synced_stop") != outing.location:
			walk.solo_tick = float(outing.tick)
			walk.last_end = int(outing.tick)
			model.position = at
			walk.synced_stop = outing.location
	if outing.location == "guild_board" and next.is_empty() and walk.solo_leg.is_empty():
		walk.guild_distance = walk.guild.length
	model.visible = _adventurer_visible(model.position, true)


func _announce_impact() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.parent.postMessage('hero-remote-impact', window.location.origin)")


func _announce_combat_sound(cue: String) -> void:
	if OS.has_feature("web"):
		var data := JSON.stringify({"type": "hero-remote-combat-sound", "cue": cue})
		JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % data)


func _capture_postcard(sequence: int) -> void:
	await RenderingServer.frame_post_draw
	if not first_person:
		return
	var picture := get_viewport().get_texture().get_image()
	if picture == null or picture.is_empty():
		return
	picture.resize(320, 180, Image.INTERPOLATE_LANCZOS)
	var encoded := Marshalls.raw_to_base64(picture.save_jpg_to_buffer(0.67))
	var data := JSON.stringify({"type": "hero-remote-postcard", "seq": sequence,
		"image": "data:image/jpeg;base64," + encoded})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % data)


func _arena_portal(at: Vector3, arrival: bool, duration := 4.0) -> Node3D:
	var effect := Node3D.new()
	add_child(effect)
	effect.position = at
	_announce_combat_sound("portal")
	effect.create_tween().tween_callback(effect.queue_free).set_delay(.95 if arrival else duration)
	if less_motion:
		return effect
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.37, 0.85, .79, .51)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var torus := TorusMesh.new()
	torus.inner_radius = .39
	torus.outer_radius = .45
	torus.rings = 36
	torus.ring_segments = 5
	for index in range(1 if arrival else 3):
		var ring := MeshInstance3D.new()
		ring.mesh = torus
		ring.material_override = material
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ring.position.y = .083
		effect.add_child(ring)
		ring.scale = Vector3.ONE * (3.4 if arrival else .12)
		var time := ring.create_tween()
		var pace := 1.0 if arrival else duration / 4.0
		time.tween_property(ring, "scale", Vector3.ONE * (.12 if arrival else 3.4), .88 * pace).set_delay(index * 1.05 * pace)
		time.tween_callback(ring.queue_free)
	var count := 16
	var mote := BoxMesh.new()
	mote.size = Vector3(.048, .08, .048)
	var particles := MultiMesh.new()
	particles.transform_format = MultiMesh.TRANSFORM_3D
	particles.mesh = mote
	particles.instance_count = count
	for index in range(count):
		var angle := TAU * index / count
		var position := Vector3(cos(angle) * .69, .08 + .03 * index, sin(angle) * .69)
		particles.set_instance_transform(index, Transform3D(Basis(Vector3.UP, angle), position))
	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = particles
	sparks.material_override = material
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	effect.add_child(sparks)
	var spark_motion := sparks.create_tween().set_parallel()
	var spark_duration := .93 if arrival else duration
	spark_motion.tween_property(sparks, "position:y", .91, spark_duration)
	spark_motion.tween_property(sparks, "rotation:y", TAU * .60, spark_duration)
	performance.fx.magic.pulse(to_global(at) + Vector3.UP * .07, "arcane", 2.65, .94, true, .64, Color("#91f4dc"))
	performance.fx.magic.pulse(to_global(at) + Vector3.UP * .90, "light", .88, .60, false, .48, Color("#9fe6d4"))
	return effect


func _apply_arena(facts: Variant, events: Array, transfer_tick: float, visual_origin: Variant) -> void:
	var next: Dictionary = facts if facts is Dictionary else {}
	var fighting: bool = String(next.get("phase", "")) in ["fight", "fighting"]
	var at_arena := not next.is_empty() and bool(next.get("arrived", location == "arena"))
	var searching := not next.is_empty() and not at_arena
	var next_id := str(next.get("id", ""))
	if searching and next_id != arena_id:
		var origin: Variant = next.get("origin")
		arena_search_position = visual_origin if visual_origin is Vector3 else _arena_origin(origin)
		avatar.position = arena_search_position
		ground_position = arena_search_position
		avatar.clear_anchor()
		avatar.present(Vector3.ZERO, 0.0)
		avatar.clear_presentation_clip()
		var duration := clampf((transfer_tick - snapshot_tick) / TICKS_PER_SECOND, 0.05, 4.0)
		arena_search_effect = _arena_portal(arena_search_position, false, duration)
		if not less_motion:
			avatar.play_presentation_clip(&"cast")
	elif arena_searching and not searching:
		if is_instance_valid(arena_search_effect):
			arena_search_effect.queue_free()
		arena_search_effect = null
		avatar.clear_presentation_clip()
	arena_searching = searching
	arena_id = next_id
	var entering := at_arena and not in_arena_match
	if at_arena:
		if not is_instance_valid(match_arena):
			match_arena = ArenaScene.new()
			stage.add_child(match_arena)
			match_arena.position = points.arena
			match_arena.build()
			_arena_portal(points.arena - Vector3.RIGHT * ArenaScene.FIGHTER_OFFSET, true)
		if fighting:
			if not is_instance_valid(match_arena.competitor):
				_arena_portal(points.arena + Vector3.RIGHT * ArenaScene.FIGHTER_OFFSET, true)
			match_arena.set_match(next)
		if entering:
			avatar.position = points.arena - Vector3.RIGHT * ArenaScene.FIGHTER_OFFSET
			ground_position = avatar.position
			avatar.rotation.y = PI * .5
		if is_instance_valid(public_arena):
			public_arena.hide()
	elif is_instance_valid(match_arena):
		performance.interrupt_round()
		if is_instance_valid(match_arena.competitor):
			match_arena.competitor.queue_free()
		match_arena.queue_free()
		match_arena = null
		if is_instance_valid(public_arena):
			public_arena.show()
		_arena_portal(avatar.position, true)
	in_arena_match = at_arena
	if entering:
		_update_camera(0.0, true)
	for event: Dictionary in events:
		if not event.kind.begins_with("arena_") or int(event.seq) <= last_arena_event:
			continue
		last_arena_event = int(event.seq)
		if int(event.tick) < int(snapshot_tick) - 8:
			continue
		if event.kind == "arena_round" and is_instance_valid(match_arena) and is_instance_valid(match_arena.competitor):
			var details: Dictionary = event.details
			if details.has("choices") and details.has("damage"):
				performance.play_round(details, match_arena.competitor, "arena-opponent", avatar.ranged_weapon, {})
				match_arena.applaud(int(event.seq))
		elif event.kind == "arena_finished":
			arena_outcome = _arena_result(event.details.get("outcome", ""))
			arena_outcome_until = snapshot_tick + 12


func _arena_result(outcome: String) -> String:
	match outcome:
		"victory", "win":
			return "Arena victory" if english_ui else "Победа на арене"
		"defeat", "loss":
			return "Arena defeat" if english_ui else "Поражение на арене"
		"draw":
			return "Arena draw" if english_ui else "Ничья на арене"
	return "Duel complete" if english_ui else "Поединок завершён"


func _arena_origin(origin: Variant) -> Vector3:
	if origin is Dictionary:
		var leg: Variant = origin.get("travel")
		if leg is Dictionary and points.has(leg.get("origin", "")):
			var route := WalkRoute.new()
			_load_walk_route(route, leg)
			if not route.points.is_empty():
				return route.at(route.length * _leg_fraction(leg, float(origin.tick)))
		var visit: Variant = origin.get("chest_visit")
		if visit is Dictionary:
			return _chest_position_at(visit, float(origin.tick))
	return points[location]


func _update_npcs(delta: float) -> void:
	for id in npcs:
		var actor: HeroAvatar = npcs[id]
		var walk: Dictionary = npc_walks.get(id, {})
		var step := 0.0
		if not walk.is_empty():
			var route: WalkRoute = walk.route
			var fraction := _leg_fraction(walk.leg, render_tick + phase_offset)
			var next := route.at(route.length * fraction)
			var motion := next - actor.position
			step = motion.length()
			if step > 0.001:
				actor.rotation.y = lerp_angle(actor.rotation.y, atan2(motion.x, motion.z), 1.0 - exp(-delta * 12.0))
			actor.position = next
			if fraction >= 1.0 and walk.get("hide_on_arrival", false):
				actor.hide()
				npc_walks.erase(id)
				continue
			actor.visible = _adventurer_visible(next, true, NPC_DOOR_PLANE)
		elif npc_room_walks.has(id):
			var progress: Dictionary = npc_room_walks[id]
			var path: WalkRoute = progress.route
			step = minf(2.4 * delta, path.length - float(progress.distance))
			progress.distance += step
			var next := path.at(progress.distance)
			var motion := next - actor.position
			if motion.length_squared() > .0001:
				actor.rotation.y = lerp_angle(actor.rotation.y, atan2(motion.x, motion.z), 1.0 - exp(-delta * 12.0))
			actor.position = next
			actor.set_seated(false)
			actor.set_activity("walk", {"actor_id": id, "role": "npc"})
			if progress.distance >= path.length:
				npc_room_walks.erase(id)
		if not actor.visible or (TABLE_SERVICE.has(id) and npc_routines.get(id, "") in ["", "work"]):
			continue
		actor.rotation.z = 0.0 if actor.uses_mixamo() else sin(idle_clock * 1.7 + actor.position.x) * 0.021
		actor.animate(delta, step, step / maxf(delta, 0.001), "idle", 1.0)
		if npc_seats.has(id) and not npc_room_walks.has(id):
			var seat: Dictionary = npc_seats[id]
			var direction: Vector3 = seat.facing - actor.position
			actor.rotation.y = atan2(direction.x, direction.z)
			if seat.seated:
				actor.sit_at_table(idle_clock, Vector3.ZERO, true)
		if resident_ids.has(id) and npc_routines.get(id) != "sleep" and not dungeon_open and actor.position.distance_squared_to(ground_position) < 4.0:
			var line := street_life.greeting(id, render_tick)
			if not line.is_empty() and OS.has_feature("web"):
				var data := JSON.stringify({"type": "hero-remote-resident-greeting", "line": line})
				JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % data)


func _incoming_round(snapshot: Dictionary, at: String) -> Dictionary:
	var result := {}
	var kinds: Array = FIGHT_PLACES.get(at, []).duplicate()
	for entry in snapshot.get("encounters", []) + snapshot.get("corpses", []):
		if entry.location == at:
			kinds.append(entry.kind)
	for event in snapshot.get("events", []):
		if event.kind != "round_resolved" or int(event.seq) <= last_round_event:
			continue
		if float(event.tick) < float(snapshot.get("tick", 0)) - 12:
			continue
		var details: Dictionary = event.details
		var enemy_id: String = details.get("enemy_id", "")
		if details.has("location"):
			if details.location != at:
				continue
		elif enemy_id.is_empty():
			for actor_id: String in details.choices:
				if actor_id.get_slice("-", 0) in kinds:
					enemy_id = actor_id
					break
		elif enemy_id.get_slice("-", 0) not in kinds:
			continue
		if not enemy_id.is_empty():
			last_round_event = int(event.seq)
			result = {"details": details, "enemy_id": enemy_id, "slot": details.get("room_slot")}
	if not result.is_empty() and result.details.get("enemy_defeated", false):
		for event in snapshot.get("events", []):
			if event.kind == "victory_act" and event.details.encounter_id == result.details.encounter_id:
				result["victory_clip"] = event.details.clip
	return result


func apply_snapshot(snapshot: Dictionary) -> void:
	english_ui = snapshot.get("language", "ru") == "en"
	if not deferred_combat.is_empty():
		deferred_combat = snapshot
		return
	if not deferred_arena.is_empty():
		deferred_arena = snapshot
		return
	if (in_arena_match and snapshot.get("arena") == null and is_instance_valid(match_arena)
			and is_instance_valid(match_arena.competitor)):
		for event: Dictionary in snapshot.get("events", []):
			if (event.kind == "arena_round" and int(event.seq) > last_arena_event
					and int(event.tick) >= int(snapshot.get("tick", 0)) - 8):
				performance.play_round(event.details, match_arena.competitor, "arena-opponent", avatar.ranged_weapon, {})
				match_arena.applaud(int(event.seq))
				last_arena_event = int(event.seq)
				arena_outcome = _arena_result("")
				arena_outcome_until = render_tick + 5.0
				deferred_arena = snapshot
				arena_visual_hold = 1.2
				return
	var graph: Dictionary = snapshot.get("known_map", {})
	var signature := JSON.stringify(graph.get("nodes", []))
	if signature != map_signature:
		rebuild_map(graph, snapshot.get("street_looks", {}), int(snapshot.get("weather", {}).get("placement_seed", 0)))
		map_signature = signature
	var dungeon: Dictionary = graph.get("dungeon", {})
	dungeon_biome = dungeon.get("biome", "")
	var next_floor := JSON.stringify(dungeon)
	if next_floor != floor_signature:
		if is_instance_valid(dungeon_floor):
			dungeon_details.remove_child(dungeon_floor)
			dungeon_floor.queue_free()
		dungeon_floor = Node3D.new()
		dungeon_details.add_child(dungeon_floor)
		places.build_dungeon_floor(dungeon_floor, dungeon.get("tiles", []), dungeon.get("openings", []),
			dungeon.get("biome", ""), graph.get("nodes", []))
		floor_signature = next_floor
	var next_location: String = snapshot.get("location", "")
	var arena_match: Variant = snapshot.get("arena")
	if arena_match is Dictionary and arena_match.get("phase", "") in ["fight", "fighting"] and points.has("arena"):
		next_location = "arena"
	if not points.has(next_location):
		return
	var visual_arena_origin: Variant = null
	if arena_match is Dictionary and not bool(arena_match.get("arrived", next_location == "arena")) \
			and has_position and location == next_location:
		visual_arena_origin = _hero_table_seat() if dining else avatar.position
	var possession: Variant = snapshot.get("possession")
	_set_first_person(not arena_match is Dictionary and possession is Dictionary and possession.get("yours", false))
	if (not arena_match is Dictionary and has_position and not paused and not snapshot.get("paused", false)
			and location != next_location and points.has(location)):
		var leaving := _incoming_round(snapshot, location)
		if not leaving.is_empty():
			position_mobs(encounters, leaving)
			if combat_actor != null:
				_play_combat_round(leaving)
				deferred_combat = snapshot
				combat_visual_hold = COMBAT_TRANSITION_LIMIT
				return
	var recent := {} if arena_match is Dictionary else _incoming_round(snapshot, next_location)
	if location != next_location:
		performance.stop_talk()
	rest_mattress = Vector3.ZERO
	var tick := int(snapshot.get("tick", 0))
	if next_location == "tavern_upper" and int(snapshot.get("rest_until", 0)) > tick:
		rest_mattress = _bed_position(tavern_beds, snapshot.get("rest_bed", mini(3, tavern_beds.size() - 1)))
	elif next_location == "hospital":
		rest_mattress = _bed_position(hospital_beds, snapshot.get("hospital_bed"))
	resting = rest_mattress != Vector3.ZERO
	if not resting:
		sleeping_on_bed = false
	less_motion = bool(snapshot.get("less_motion", false))
	sun.shadow_enabled = not less_motion
	EquipmentVisual.set_less_motion(less_motion)
	hero_look = {"gender": snapshot.get("gender", "male"), "equipment": snapshot.get("equipment", {}),
		"details": snapshot.get("equipment_details", {}), "appearance": snapshot.get("appearance", {}),
		"level": float(snapshot.get("hero", {}).get("level", 1))}
	_show_hero_equipment()
	var activity: Variant = snapshot.get("pastime")
	dining = activity is Dictionary and activity.get("action") in ["tavern_drink", "tavern_meal", "guild_chat", "tavern_chat", "guild_cards"] \
		and next_location in ["tavern", "guild_board"] \
		and not snapshot.get("travel") \
		and activity.get("target") == next_location and int(activity.get("until", 0)) > int(snapshot.get("tick", 0))
	drinking = dining and activity.get("action") == "tavern_drink"
	dining_since = float(activity.get("started", snapshot.get("tick", 0))) if dining else 0.0
	guild_tablemate = str(activity.get("speaker_id", "")) if dining else ""
	if not dining:
		dining_pose = false
		hero_table_walk.clear()
	avatar.set_seated(dining_pose)
	var next_travel: Variant = snapshot.get("travel")
	if next_travel is not Dictionary or not points.has(next_travel.origin) or (
			not next_travel.get("portal", false) and next_travel.get("path", []).is_empty()):
		next_travel = {}
	elif (hero_standing is Array and next_travel.origin == location and not dining and not resting
			and next_travel.get("heights", []).is_empty() and not next_travel.get("portal", false)):
		next_travel = next_travel.duplicate()
		next_travel["standing_start"] = hero_standing
	hero_standing = snapshot.get("standing_position")
	var next_visit: Variant = snapshot.get("chest_visit")
	chest_visit = next_visit if next_visit is Dictionary else {}
	var was_paused := paused
	paused = snapshot.get("paused", false)
	daylight_ticks = float(snapshot.get("daylight_ticks", daylight_ticks))
	day_cycle_ticks = float(snapshot.get("day_cycle_ticks", day_cycle_ticks))
	dawn_hour = float(snapshot.get("dawn_hour", dawn_hour))
	phase_offset = float(snapshot.get("phase_tick", snapshot.get("tick", 0))) - float(snapshot.get("tick", 0))
	surface_weather = snapshot.get("weather", {}).duplicate()
	var surface_clock: Dictionary = snapshot.get("surface_clock", {})
	if surface_clock.has("weather"):
		surface_weather["kind"] = surface_clock.weather
		if surface_clock.has("weather_since_tick"):
			surface_weather["since_tick"] = surface_clock.weather_since_tick
	performance.less_motion = less_motion
	performance.fx.reduced = less_motion
	performance.blood = bool(snapshot.get("combat_blood", true))
	var effects: Array = snapshot.get("status_effects", [])
	hero_intoxication = float(snapshot.get("intoxication", 0))
	performance.fx.show_statuses(selection, effects)
	avatar.set_soaked(effects.any(func(effect: Dictionary) -> bool: return effect.id == "soaked"))
	var rage: Variant = snapshot.get("rage")
	rage_until = float(rage.get("until_tick", 0.0)) if rage is Dictionary else 0.0
	praying = snapshot.get("praying", false)
	snapshot_tick = float(snapshot.get("tick", 0))
	snapshot_age = 0.0
	var zone_changed: bool = dungeon_rooms.has(location) != dungeon_rooms.has(next_location)
	var used_portal: bool = travel.get("portal", false) and travel.get("destination") == next_location
	var discontinuity: bool = zone_changed or used_portal or (
		location != next_location and (travel.is_empty() or travel.destination != next_location)
		and (pending_travel.is_empty() or pending_travel.destination != next_location)
	)
	location = next_location
	visual_asset_destination = str(next_travel.get("destination", ""))
	if town != null and web_assets != null:
		town.prefetch_room(location, true)
		town.prefetch_room(visual_asset_destination)
	if not has_position or discontinuity or was_paused or paused:
		var same_leg: bool = not travel.is_empty() and not next_travel.is_empty() and (
			travel.start_tick == next_travel.start_tick and travel.origin == next_travel.origin)
		var before := visual_distance
		pending_travel = {}
		_set_travel(next_travel)
		render_tick = snapshot_tick
		visual_distance = _route_fraction() * hero_route.length
		if discontinuity or hero_table_walk.is_empty():
			avatar.position = _route_position(visual_distance) if chest_visit.is_empty() else _chest_position(snapshot_tick)
		ground_position = avatar.position
		if not has_position or discontinuity:
			_reset_party_trail()
		elif same_leg and "tavern_upper" not in [travel.origin, travel.destination]:
			party_trail.append_walk(hero_route, before, visual_distance)
		var snap_camera := not has_position or discontinuity
		has_position = true
		_update_camera(0.0, snap_camera)
	elif not next_travel.is_empty() and next_travel.start_tick != travel.get("start_tick", -1):
		if travel.get("destination") == next_travel.origin and visual_distance < hero_route.length - 0.001:
			pending_travel = next_travel
		else:
			pending_travel = {}
			_set_travel(next_travel)
	elif next_travel.is_empty() and (travel.get("destination") != location or not chest_visit.is_empty()):
		pending_travel = {}
		_set_travel({})

	enemy_names = snapshot.get("enemy_names", {})
	var chase: Variant = snapshot.get("pursuit")
	pursuit = chase if chase is Dictionary else {}
	encounters = snapshot.get("encounters", [])
	room_encounters = snapshot.get("room_encounters", [])
	if combat_actor != null and live_combat != null and snapshot.get("combat") == null and recent.is_empty():
		_show_interrupted_enemy(combat_actor)
		performance.interrupt_round()
	live_combat = snapshot.get("combat")
	var visible_combat: Variant = live_combat
	if not recent.is_empty():
		visible_combat = recent
	elif performance.round_active():
		visible_combat = {"enemy_id": performance.opponent_id, "slot": performance.opponent_slot}
	position_mobs(encounters, visible_combat)
	position_chests(snapshot.get("chests", []))
	var hero_activity: String = snapshot.get("activity", "idle")
	if dining:
		hero_table_activity = hero_activity
		if not dining_pose:
			hero_activity = "walk"
	if resting:
		hero_activity = "sleep" if sleeping_on_bed else "walk"
	avatar.set_activity(hero_activity, {
		"actor_id": "hero", "role": "hero", "indoors": dungeon_rooms.has(location) or location == "guild_board"
			or location == "tavern_upper" or (town != null and town.rooms.has(location)),
		"seated": dining_pose, "injured": int(snapshot.get("hero", {}).get("hp", 100)) <
			float(snapshot.get("hero", {}).get("max_hp", 100)) * 0.5,
		"chest_phase": chest_visit.get("phase", ""), "tick": snapshot_tick,
		"night": not dungeon_rooms.has(location) and fposmod(snapshot_tick + phase_offset, day_cycle_ticks) >= daylight_ticks,
	})
	if resting:
		var enter_while_paused := paused and not sleeping_on_bed
		if _pose_bed_rest() and enter_while_paused:
			avatar.animate(.35, 0.0, 0.0, "idle", 1.0)
	var extras: Array = snapshot.get("extras", [])
	resident_ids.clear()
	for resident: Dictionary in extras:
		resident_ids[resident.id] = true
	street_life.set_facts(snapshot.has("extras"), float(surface_clock.get("hour", 12.0)),
		str(surface_clock.get("weather", surface_weather.get("kind", "clear"))))
	if landmarks != null:
		var auction: Variant = snapshot.get("market_auction")
		landmarks.update_market(auction if auction is Dictionary else {})
		landmarks.update_beacon(bool(snapshot.get("beacon_lit", false)))
	if festivals != null:
		festivals.update(snapshot.get("festival"), points)
	if is_instance_valid(honor_label):
		honor_label.text = FestivalScene.honor_text(snapshot.get("honor", {}))
	_set_adventurers(snapshot.get("party", []), snapshot.get("guild_adventurers", []) + snapshot.get("shared_actors", []))
	_seat_tavern_adventurers(activity)
	position_npcs(snapshot.get("npcs", []) + extras)
	_set_guild_cards(activity if dining else null)
	places.update_board(snapshot.get("quest"), snapshot.get("guild_adventurers", []))
	_apply_arena(arena_match, snapshot.get("events", []), float(snapshot.get("arena_transfer_tick") if arena_match is Dictionary else 0),
		visual_arena_origin)
	if combat_actor != null and not recent.is_empty():
		_play_combat_round(recent)
	var conversation: Variant = snapshot.get("conversation")
	var talk_event := int(conversation.seq) if conversation is Dictionary else 0
	var speaker: Node3D
	if talk_event > 0:
		var id: String = conversation.npc
		speaker = avatar if id == "hero" else adventurers.get(id)
		if npc_locations.get(id) == location:
			speaker = npcs.get(id)
	if talk_event != last_talk_event:
		last_talk_event = talk_event
		performance.stop_talk()
		if speaker != null:
			performance.play_talk(speaker)
	for event in snapshot.get("events", []):
		if event.kind == "possession_impulse" and int(event.seq) > last_impulse_event:
			last_impulse_event = int(event.seq)
			if int(event.tick) >= int(snapshot_tick) - 8 and event.details.has("activity"):
				impulse_visuals.play(event.details, float(event.tick), avatar, less_motion)
				if not less_motion and event.details.get("impulse") == "unwind":
					for observer: Dictionary in event.details.get("nearby", []):
						var bystander: HeroAvatar = npcs.get(observer.id)
						if is_instance_valid(bystander) and bystander.visible:
							bystander.play_presentation_clip(&"laugh" if posmod(hash(observer.id), 2) else &"wave")
				if event.details.has("postcard") and first_person and OS.has_feature("web"):
					_capture_postcard(int(event.seq))
		if event.kind == "loot" and int(event.seq) > last_find_event and event.details.get("showcase", false):
			last_find_event = int(event.seq)
			if not less_motion and round_shot.is_empty() and int(event.tick) >= int(snapshot_tick) - 8:
				avatar.present_find(event.details.get("card", {}))
		if event.kind == "sign" and int(event.seq) > last_sign_event:
			last_sign_event = int(event.seq)
			if int(event.tick) >= int(snapshot_tick) - 8:
				var effect := str(event.details.effect)
				var good: bool = event.details.kind_of_sign == "positive"
				var target := avatar.position
				if effect.begins_with("foe_") and combat_actor != null:
					target = combat_actor.position
				sign_light.light_color = SignVisuals.play(self, avatar.position, effect, int(event.seq), good, less_motion)
				sign_light.light_energy = 0.0 if less_motion else 1.65
				var world_target := to_global(target)
				match effect:
					"heal":
						performance.fx.magic.heal(world_target, "light", 1.18)
					"ward", "foe_barrier":
						performance.fx.magic.ward(world_target, "light" if good else "arcane", 1.12)
					_:
						performance.fx.magic.pulse(world_target + Vector3.UP * .9,
							"light" if good else "arcane", 1.24, .58, false, .66, sign_light.light_color)
				if not less_motion and round_shot.is_empty():
					avatar.play_presentation_clip(&"show" if good else &"startle")


func _show_hero_equipment() -> void:
	var equipment: Dictionary = hero_look.equipment
	var details: Dictionary = hero_look.details
	if not round_shot.is_empty():
		equipment = equipment.duplicate()
		equipment.main_hand = round_shot.weapon
		details = details.duplicate()
		details.main_hand = {"visual": round_shot.visual}
	if web_assets != null:
		avatar.full_catalog = not less_motion
		var model_path := CatalogHero.model_path(hero_look.gender, int(hero_look.appearance.get("torso", 0)))
		if scene_started and avatar.full_catalog and not ResourceLoader.exists(model_path):
			web_assets.request_asset(model_path)
	avatar.configure(hero_look.gender, equipment, details, sleeping_on_bed, hero_look.appearance, hero_look.level)
	InteriorLighting.include(avatar)


func _pose_bed_rest() -> bool:
	if not resting or town == null:
		return false
	# The world may enter the room before the client finishes walking to it.
	if not travel.is_empty() and visual_distance < hero_route.length - 0.02:
		return false
	if not sleeping_on_bed:
		sleeping_on_bed = true
		avatar.clear_presentation_clip()
		_show_hero_equipment()
		avatar.set_activity("sleep", {"actor_id": "hero", "role": "hero", "indoors": true})
	_place_sleeping_guest(avatar, rest_mattress, "hospital" if location == "hospital" else "tavern")
	return true


func _bed_position(beds: Array[Vector3], slot: Variant) -> Vector3:
	if slot == null or int(slot) < 0 or int(slot) >= beds.size():
		return Vector3.ZERO
	return beds[int(slot)]


func _place_sleeping_guest(guest: HeroAvatar, bed: Vector3, bedroom: String) -> void:
	var room: Node3D = town.rooms[bedroom].anchor
	var mattress := room.to_global(bed)
	guest.rotation.y = room.global_rotation.y
	if guest.uses_mixamo():
		guest.set_anchor(mattress - guest.global_position, .18)
	else:
		var heels := mattress + room.global_basis.z * .82 * guest.scale.z + Vector3.UP * .11
		guest.present(heels - guest.global_position, -PI / 2.0)


func _play_combat_round(recent: Dictionary) -> void:
	var details: Dictionary = recent.details
	if victory_seconds > 0.0:
		avatar.clear_presentation_clip()
	victory_seconds = 0.0
	victory_clip = StringName(recent.get("victory_clip", ""))
	var shot: Variant = details.get("shot")
	var previous_shot := not round_shot.is_empty()
	round_shot = shot if shot is Dictionary else {}
	if previous_shot or not round_shot.is_empty():
		_show_hero_equipment()
	var resolved: bool = details.get("escaped", []).is_empty()
	var ranged: bool = not round_shot.is_empty() if details.has("shot") else avatar.ranged_weapon and resolved
	performance.play_round(details, combat_actor, recent.enemy_id, ranged, adventurers)
	if not resolved:
		return
	var assists: Dictionary = details.get("assist_shots", {})
	for id in details.get("assistance", {}):
		if not adventurers.has(id):
			continue
		if assists.has(id):
			_show_projectile(adventurers[id].position + Vector3.UP * 1.05, combat_actor.position, assists[id].item)
		elif not details.has("assist_shots") and details.assistance[id] in ["assist_shoot", "assist_hunt"]:
			_show_projectile(adventurers[id].position + Vector3.UP * 1.05, combat_actor.position)
	if performance.hero_action == "shoot":
		var legacy := "sling_stone" if hero_look.details.get("main_hand", {}).get("shape") == "sling" else "arrow"
		_show_projectile(avatar.position + Vector3.UP * 1.05, combat_actor.position, round_shot.get("item", legacy))


func _show_projectile(origin: Vector3, target: Vector3, ammunition := "arrow") -> void:
	var end := target + Vector3.UP * 0.79
	if origin.distance_squared_to(end) < 0.01:
		return
	var scene: PackedScene = PROJECTILES.get(ammunition, PROJECTILES.arrow)
	var projectile := scene.instantiate() as Node3D
	add_child(projectile)
	projectile.position = origin
	var direction := end - origin
	var up := Vector3.UP if absf(direction.normalized().y) < .99 else Vector3.FORWARD
	projectile.look_at(end, up, true)
	projectile.hide()
	var flight := create_tween()
	flight.tween_interval(0.18)
	flight.tween_callback(projectile.show)
	flight.tween_property(projectile, "position", end, 0.17)
	flight.tween_callback(projectile.queue_free)


func _set_travel(leg: Dictionary) -> void:
	if leg.get("portal", false) and victory_seconds > 0.0:
		avatar.clear_presentation_clip()
		victory_seconds = 0.0
	travel = leg
	visual_distance = 0.0
	_load_walk_route(hero_route, travel)


func _load_walk_route(route: WalkRoute, leg: Dictionary) -> void:
	route.clear()
	if leg.is_empty():
		return
	if leg.get("portal", false):
		var start: Vector3 = points[leg.origin]
		route.add(start)
		if leg.origin == "old_cellar":
			route.add(start + Vector3(0, -0.08, -0.68))
			route.add(start + Vector3(0, -0.58, -1.48))
		elif leg.origin == "cellar_steps":
			route.add(start + Vector3(0, 0.14, 0.62))
			route.add(start + Vector3(0, 0.72, 1.56))
		else:
			var height := 0.27 if leg.origin == "dungeon_entry" else 0.30
			route.add(start + Vector3(0, height, -1.47))
	else:
		var path: Array = leg.path
		if leg.has("standing_start") or leg.has("standing_end"):
			path = path.duplicate()
			if leg.has("standing_start"):
				path.push_front(leg.standing_start)
			if leg.has("standing_end"):
				path.append(leg.standing_end)
		route.set_path(path, leg.get("heights", []))


func _travel_span(leg: Dictionary) -> float:
	return maxf(1.0, float(leg.end_tick) - float(leg.start_tick))


func _leg_fraction(leg: Dictionary, tick: float) -> float:
	return clampf((tick - float(leg.start_tick)) / _travel_span(leg), 0.0, 1.0)


func _route_fraction() -> float:
	return 0.0 if travel.is_empty() else _leg_fraction(travel, render_tick)


func _route_position(distance: float) -> Vector3:
	return _hero_stop() if hero_route.points.is_empty() else hero_route.at(distance)


func _hero_stop() -> Vector3:
	var arrival: Vector3 = points[location]
	if hero_standing is Array:
		return Vector3(hero_standing[0], arrival.y, hero_standing[1])
	return arrival


func _advance_walk(distance: float, goal: float, length: float, leg: Dictionary, delta: float) -> float:
	var speed_limit := length * TICKS_PER_SECOND / _travel_span(leg) * 1.3
	var approach := absf(goal - distance) * (1.0 - exp(-delta * 15.0))
	var next := move_toward(distance, goal, minf(approach, speed_limit * delta))
	return goal if absf(next - goal) < 0.001 else next


func _reset_party_trail() -> void:
	party_trail.clear()
	party_downstairs = location == "tavern_upper" or travel.get("destination") == "tavern_upper"
	party_trail.add(points.tavern if party_downstairs else ground_position)
	for id in adventurer_walkers:
		var walk: Dictionary = adventurer_walkers[id]
		walk.leaving = false
		if party_members.has(id):
			walk.trail_distance = 0.0
			walk.joining = false
			adventurers[id].position = party_trail.at(0.0)


func _update_camera(delta: float, snap: bool) -> void:
	var guild_distance := INF
	var guild_weight := 0.0
	var site_focus := Vector3.ZERO
	guild_open = false
	dungeon_open = dungeon_rooms.has(location)
	if dungeon_details != null:
		dungeon_details.visible = dungeon_open
	if surface_floor != null:
		surface_floor.visible = not dungeon_open
	if terrain != null:
		terrain.visible = not dungeon_open
	if landmarks != null:
		landmarks.visible = not dungeon_open
	if festivals != null:
		festivals.visible = not dungeon_open
	for mob in outdoor_mobs.values():
		if dungeon_open:
			mob.hide()
	if guild != null:
		guild_distance = ground_position.distance_to(guild.position)
		guild_open = guild_distance < guild_radius - 0.43
		guild_roof.visible = first_person or not guild_open
		guild_partition_top.visible = first_person and guild_open
		guild_lights.visible = guild_open
		guild_details.visible = guild_open
		guild_weight = 1.0 - smoothstep(guild_radius + 1.8, guild_radius + 8.5, guild_distance)
		site_focus = guild.position
	var edge: float = 0.0 if not has_position or town_points.has(location) else 1.0
	if not travel.is_empty():
		var from: float = 0.0 if town_points.has(travel.origin) else 1.0
		var to: float = 0.0 if town_points.has(travel.destination) else 1.0
		edge = lerpf(from, to, smoothstep(0.0, 1.0, _route_fraction()))
	var frame := get_viewport().get_visible_rect().size
	var aspect := frame.x / maxf(frame.y, 1.0)
	var square: Vector3 = points.get("square", Vector3.ZERO)
	var near_square := 1.0 - smoothstep(2.5, SQUARE_FRAMING_RADIUS, ground_position.distance_to(square))
	var square_weight := 0.42 * near_square if has_position else 1.0
	var town_focus := ground_position.lerp(TOWN_FOCUS, square_weight)
	var focus := town_focus.lerp(ground_position, edge)
	var distance_scale := 1.0
	var room := ""
	if town != null:
		room = town.show_room_at(ground_position, first_person)
		if not room.is_empty():
			focus = town.room_focus(room)
			if room == "tavern":
				focus.y += ground_position.y
				if not town.tavern_ground_visible:
					var upper_focus := ground_position
					if sleeping_on_bed:
						var anchor: Node3D = town.rooms.tavern.anchor
						upper_focus = anchor.to_global(rest_mattress)
					focus = focus.lerp(upper_focus + Vector3.UP * .2, .54)
			elif room == "hospital" and sleeping_on_bed:
				var anchor: Node3D = town.rooms.hospital.anchor
				focus = focus.lerp(anchor.to_global(rest_mattress) + Vector3.UP * .2, .54)
			distance_scale = 0.56 if room == "tavern" else 0.46
			if room == "tavern" and dining_pose and tavern_seats.has("hero"):
				var station: Dictionary = town.tavern_guest(tavern_seats.hero)
				focus = station.facing + Vector3.UP * 0.39
				distance_scale = 0.47
			elif not first_person and room == location and town.room_is_open(room) and SHOPKEEPERS.has(room):
				var id: String = SHOPKEEPERS[room]
				var vendor: Node3D = npcs.get(id)
				if is_instance_valid(vendor) and npc_locations.get(id) == room and (
						performance.talker == vendor or aspect < 0.85):
					focus = ground_position.lerp(vendor.position, 0.52) + Vector3.UP * 0.62
					distance_scale *= lerpf(1.18, 1.0, smoothstep(0.52, 1.10, aspect))
		for id in npc_locations:
			var post: String = npc_locations[id]
			if GUILD_POSTS.has(post) or post == "guild_board":
				npcs[id].visible = guild_open
			elif town.rooms.has(post) and post not in SURFACE_POSTS:
				npcs[id].visible = town.room_is_open(post)
			else:
				npcs[id].visible = not dungeon_open
	if guild_weight > 0.0:
		var framing := lerpf(1.34, 1.53, smoothstep(guild_radius - 1.0, guild_radius + 1.0, guild_distance))
		distance_scale = lerpf(1.0, maxf(framing, minf(1.68, 1.89 / maxf(aspect, 0.85))), guild_weight)
		focus = focus.lerp(site_focus + Vector3(0.0, 0.6, 0.0), guild_weight * 0.84)
	if location == "dungeon_entry":
		focus = ground_position + Vector3(0, 0.80, -2.01)
		distance_scale = 0.87
	elif location == "old_cellar":
		focus = ground_position + Vector3(0, 0.12, -1.12)
		distance_scale = 0.58
	if dungeon_open:
		focus = ground_position + Vector3.UP * 0.48
		distance_scale = minf(distance_scale, 0.64 if dungeon_biome == "cellar" else 0.88)
	elif guild_open and location == "guild_board":
		focus = ground_position.lerp(guild.position, 0.42) + Vector3(0, 0.48, 0.8)
		distance_scale = minf(distance_scale, 0.96)
		if dining_pose:
			focus = _hero_table_seat() + Vector3(0, 0.40, -0.55)
			distance_scale = minf(distance_scale, 0.68)
	_update_lighting(guild_open or not room.is_empty())
	dungeon_actors.visible = dungeon_open
	if combat_actor != null and combat_actor.position.distance_squared_to(ground_position) < 32.0:
		focus = ground_position.lerp(combat_actor.position, 0.48) + Vector3.UP * 0.32
		distance_scale = minf(distance_scale, 0.67)
	if has_position:
		selection.visible = not first_person and not performance.round_active() and not sleeping_on_bed and not dining
		if selection.visible:
			performance.fx.orbit_statuses(SELECTION_RADIUS, 0.0 if paused else delta, less_motion)
	for id in place_labels:
		var show_label := not first_person and not in_arena_match
		if id == "guild_gate":
			show_label = show_label and not guild_open
		elif id != "dungeon_entry":
			show_label = show_label and (combat_actor == null or id != location) and (id != "guild_board" or not guild_open)
		place_labels[id].visible = show_label
	var offset := CAMERA_OFFSET
	if location == "arena":
		focus = points.arena + Vector3.UP * 0.70
		offset = Vector3(0, 6.4, -7.4)
		distance_scale = maxf(1.0, 0.92 / maxf(aspect, 0.65))
	elif not guild_open and guild_weight > 0.0:
		offset = offset.lerp(Vector3(-10.8, 12.1, 11.1), guild_weight)
	var easing := 1.0 - exp(-delta * 3.5)
	camera_focus = focus if snap else camera_focus.lerp(focus, easing)
	camera_scale = distance_scale if snap else lerpf(camera_scale, distance_scale, easing)
	camera_offset = offset if snap else camera_offset.lerp(offset, easing)
	if avatar != null:
		avatar.visible = not first_person
	if first_person and avatar != null:
		_update_eye_camera(delta, snap or not previous_first_person)
	else:
		camera.fov = 46.0
		camera.position = camera_focus + camera_offset * camera_scale + camera.basis.x * performance.camera_kick()
		camera.look_at(camera_focus)
	previous_first_person = first_person


func _update_eye_camera(delta: float, snap: bool) -> void:
	eye_yaw = avatar.rotation.y if snap else lerp_angle(eye_yaw, avatar.rotation.y, 1.0 - exp(-delta * 8.0))
	var forward := Vector3(sin(eye_yaw), 0.0, cos(eye_yaw))
	var eye := avatar.global_position + Vector3.UP * 1.64 * avatar.scale.y
	if dining_pose:
		eye = _hero_table_seat() + Vector3.UP * (1.08 + 0.60 * (avatar.scale.y - 1.0))
	if town != null and not town.active_room.is_empty():
		var previous := eye - forward * 0.30
		if not snap and camera.position.distance_squared_to(eye) < 0.81:
			previous = camera.position
		eye = town.clip_eye(previous, eye)
	camera.fov = 68.0
	camera.position = eye
	camera.look_at(eye + forward - Vector3.UP * 0.10)


func _chest_fraction(tick: float) -> float:
	return clampf((tick - float(chest_visit.start_tick)) /
		maxf(1.0, float(chest_visit.end_tick) - float(chest_visit.start_tick)), 0.0, 1.0)


func _chest_position(tick: float) -> Vector3:
	return _chest_position_at(chest_visit, tick)


func _chest_position_at(visit: Dictionary, tick: float) -> Vector3:
	var center: Vector3 = points[location]
	var post := _room_mob_post(location, -1).move_toward(center, 0.78)
	match visit.phase:
		"approach":
			return center.lerp(post, smoothstep(0.0, 0.78, _leg_fraction(visit, tick)))
		"return":
			return post.lerp(center, smoothstep(0.0, 1.0, _leg_fraction(visit, tick)))
		_:
			return post


func _set_guild_cards(hero_activity: Variant) -> void:
	guild_card_seats.clear()
	_read_card_seat("hero", hero_activity, snapshot_tick)
	for id in solo_outings:
		var outing: Dictionary = solo_outings[id]
		if outing.location == "guild_board" and not outing.get("travel"):
			_read_card_seat(id, outing.get("pastime"), outing.tick)
	var remaining := {}
	for activity: Dictionary in guild_card_seats.values():
		var game: int = activity.game
		if remaining.has(game):
			continue
		if not guild_card_tables.has(game):
			var model := GuildCardTable.new()
			guild_details.add_child(model)
			var at: Vector3 = PlaceDetails.TABLES[activity.table]
			at.x += [0.28, -0.28, 0.52][int(activity.table)]
			at.y = 0.891 if int(activity.table) == 2 else 0.868
			model.position = at
			model.setup(activity.cards)
			guild_card_tables[game] = {"model": model, "table": int(activity.table),
				"started": float(activity.host_started)}
		remaining[game] = guild_card_tables[game]
	for game in guild_card_tables:
		if not remaining.has(game):
			guild_card_tables[game].model.queue_free()
	guild_card_tables = remaining


func _read_card_seat(actor: String, activity: Variant, tick: float) -> void:
	if (activity is Dictionary and activity.get("action") == "guild_cards"
			and float(activity.get("until", 0)) > tick):
		guild_card_seats[actor] = activity


func _hero_table_seat() -> Vector3:
	if location == "tavern":
		return town.tavern_guest(tavern_seats.hero).position if tavern_seats.has("hero") else avatar.position
	return PlaceDetails.guild_seat(_hero_guild_table(), int(guild_card_seats.get("hero", {}).get("seat", 0)))


func _hero_guild_table() -> int:
	if guild_card_seats.has("hero"):
		return int(guild_card_seats.hero.table)
	var preferred := int(guild_tablemate == "party_vara")
	var taken: Array[int] = []
	for data: Dictionary in guild_card_tables.values():
		taken.append(data.table)
	if preferred not in taken:
		return preferred
	for index in range(PlaceDetails.TABLES.size()):
		if index not in taken:
			return index
	return preferred


func _update_lighting(interior: bool) -> void:
	var next_mode := Lighting.DUNGEON if dungeon_open else Lighting.INTERIOR if interior else Lighting.SURFACE
	var phase_tick := render_tick + phase_offset
	var cycle_tick := fposmod(phase_tick, day_cycle_ticks)
	if debug_hour >= 0.0:
		cycle_tick = fposmod(debug_hour - dawn_hour, 24.0) * day_cycle_ticks / 24.0
	var strength := smoothstep(daylight_ticks, daylight_ticks + LIGHT_TRANSITION_TICKS, cycle_tick)
	if (debug_hour >= 0.0 or phase_tick >= day_cycle_ticks) and cycle_tick < LIGHT_TRANSITION_TICKS:
		strength = 1.0 - smoothstep(0.0, LIGHT_TRANSITION_TICKS, cycle_tick)
	if town != null:
		town.set_night_lighting(strength)
	if landmarks != null:
		landmarks.set_night(strength)
	if next_mode == Lighting.SURFACE:
		if lighting_mode != next_mode:
			atmosphere.restore_surface_fog(environment)
		sun.show()
		atmosphere.update_surface(environment, sun, phase_tick, cycle_tick, daylight_ticks, day_cycle_ticks,
			strength, surface_weather, less_motion)
		var seconds := phase_tick / TICKS_PER_SECOND
		if terrain != null:
			terrain.set_wetness(atmosphere.wetness)
			terrain.set_wind(atmosphere.wind, 0.35 if less_motion else 1.0)
		if town != null:
			town.set_surface_weather(atmosphere.wetness, atmosphere.wind, seconds)
		if weather_props != null:
			weather_props.show_weather(atmosphere.wetness, atmosphere.weather_view.y, seconds)
		lighting_mode = next_mode
		return
	if lighting_mode == next_mode:
		return
	lighting_mode = next_mode
	atmosphere.hide_surface(environment)
	if weather_props != null:
		weather_props.hide()
	if terrain != null:
		terrain.set_wind(0.0)
	if town != null:
		town.set_surface_weather(atmosphere.wetness, 0.0, 0.0)
	sun.hide()
	if next_mode == Lighting.DUNGEON:
		environment.background_color = Color("#1c232b")
		environment.ambient_light_color = Color("#b7c3ce")
		environment.ambient_light_energy = 0.55
		atmosphere.show_dungeon_fog(environment, first_person)
		return
	if next_mode == Lighting.INTERIOR:
		environment.background_color = Color("#303a32")
		environment.ambient_light_color = Color("#dbcec0")
		environment.ambient_light_energy = 0.54


func _can_approach_table() -> bool:
	return dining and (location != "tavern" or tavern_seats.has("hero")) and (
		travel.is_empty() or (travel.get("destination") == location and pending_travel.is_empty()
		and visual_distance >= hero_route.length - .001))


func _walk_to_table(model: HeroAvatar, state: Dictionary, seat: Vector3, room: String, delta: float) -> bool:
	if state.get("seat") != seat:
		var path := WalkRoute.new()
		if room == "tavern" and town != null:
			for step: Vector3 in town.room_path(room, model.position, seat):
				path.add(step)
		else:
			path.add(model.position)
			path.add(seat)
		state.merge({"seat": seat, "route": path, "distance": 0.0, "seated": false}, true)
	var path: WalkRoute = state.route
	state.distance = move_toward(state.distance, path.length, 2.45 * delta)
	model.position = path.at(state.distance)
	state.seated = state.distance >= path.length
	return state.seated


func _pose_at_table() -> void:
	var seat := _hero_table_seat()
	avatar.rotation.y = PI
	if location == "tavern" and tavern_seats.has("hero"):
		var toward_table: Vector3 = town.tavern_guest(tavern_seats.hero).facing - seat
		avatar.rotation.y = atan2(toward_table.x, toward_table.z)
	var offset := seat - avatar.position
	if guild_card_seats.has("hero"):
		var game: Dictionary = guild_card_seats.hero
		avatar.rotation.y = PI if int(game.seat) == 0 else 0.0
		avatar.card_game_pose((render_tick - float(game.host_started)) / TICKS_PER_SECOND, offset, game.seat)
	else:
		avatar.sit_at_table((render_tick - dining_since) / TICKS_PER_SECOND, offset, drinking)


func _announce_first_frame() -> void:
	var warmup: Node3D
	if not less_motion:
		warmup = CombatFx.new()
		add_child(warmup)
		var focus := camera.to_global(Vector3(0, 0, -3))
		warmup.magic.pulse(focus, "arcane", 0.3, 0.5, false, 0.7)
		warmup.magic.pulse(focus, "strike", 0.3, 0.5, false, 0.7)
	await RenderingServer.frame_post_draw
	if warmup != null:
		remove_child(warmup)
		warmup.queue_free()
	JavaScriptBridge.eval("window.parent.postMessage('hero-remote-scene-ready', window.location.origin)")
	if web_assets != null and not hero_look.is_empty():
		_show_hero_equipment()


func _process(delta: float) -> void:
	if OS.has_feature("web"):
		var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteSnapshot || ''")
		if raw is String and not raw.is_empty() and raw != last_payload:
			last_payload = raw
			var snapshot: Variant = JSON.parse_string(raw)
			if snapshot is Dictionary:
				apply_snapshot(snapshot)
	if not has_position:
		return
	if OS.has_feature("web") and not scene_started:
		scene_started = true
		_announce_first_frame()
	_resume_interrupted_combat(delta)
	_update_combat_departures(delta)
	if not deferred_arena.is_empty():
		arena_visual_hold -= delta
		if arena_visual_hold <= 0.0:
			var returned := deferred_arena
			deferred_arena = {}
			apply_snapshot(returned)
	sign_light.light_energy = move_toward(sign_light.light_energy, 0.0, delta * 12.0)
	if paused:
		_update_camera(delta, false)
		_update_table_service(delta)
		if dining_pose:
			_pose_at_table()
		_update_adventurers(0.0)
		return

	snapshot_age += delta
	var estimated_tick := snapshot_tick + snapshot_age * TICKS_PER_SECOND
	# Correct timing drift through playback speed so a late packet never
	# reverses a step or jumps the pose to another part of the cycle.
	var clock_error := estimated_tick - render_tick - delta * TICKS_PER_SECOND
	render_tick += delta * (TICKS_PER_SECOND + clampf(clock_error * 3.0, -1.0, 1.0))
	victory_seconds = maxf(0.0, victory_seconds - delta)
	var previous := avatar.position
	if arena_searching:
		avatar.position = arena_search_position
	elif not travel.is_empty():
		var before := visual_distance
		if victory_seconds <= 0.0:
			visual_distance = _advance_walk(visual_distance, _route_fraction() * hero_route.length,
				hero_route.length, travel, delta)
		avatar.position = _route_position(visual_distance)
		var private_stairs := "tavern_upper" in [travel.origin, travel.destination]
		party_downstairs = private_stairs
		if not private_stairs:
			party_trail.append_walk(hero_route, before, visual_distance)
		if visual_distance >= hero_route.length and not pending_travel.is_empty():
			_set_travel(pending_travel)
			pending_travel = {}
		elif visual_distance >= hero_route.length and travel.destination == location and hero_standing is Array:
			avatar.position = previous.move_toward(_hero_stop(), 3.0 * delta)
	elif not chest_visit.is_empty():
		avatar.position = _chest_position(render_tick)
	else:
		avatar.position = previous.move_toward(_hero_stop(), 3.0 * delta) if hero_standing is Array else points[location]
		if live_combat is Dictionary and is_instance_valid(combat_actor) and live_combat.get("rear_line", []).has("hero"):
			var origin := _hero_stop()
			var retreat := combat_actor.position.direction_to(origin)
			avatar.position = previous.move_toward(origin + retreat * (.40 if dungeon_open else .70), 3.0 * delta)
	if in_arena_match:
		avatar.position = points.arena - Vector3.RIGHT * ArenaScene.FIGHTER_OFFSET
	if _can_approach_table() and not in_arena_match:
		var was_seated := dining_pose
		dining_pose = _walk_to_table(avatar, hero_table_walk, _hero_table_seat(), location, delta)
		if dining_pose and not was_seated:
			avatar.set_activity(hero_table_activity, {"actor_id": "hero", "role": "hero",
				"indoors": true, "seated": true, "tick": snapshot_tick})
		avatar.set_seated(dining_pose)
	arena_end_label.visible = render_tick < arena_outcome_until
	if arena_end_label.visible:
		arena_end_label.text = arena_outcome
		arena_end_label.position = avatar.position + Vector3.UP * 2.58
	ground_position = avatar.position
	if travel.is_empty() and location != "tavern_upper":
		party_downstairs = false
		party_trail.add(ground_position)
	if combat_label.visible and is_instance_valid(combat_actor):
		_position_combat_label()
	var step := avatar.position - previous
	var speed := step.length() / maxf(delta, 0.0001)
	if wet_cellar != null and dungeon_open:
		wet_cellar.advance(location, idle_clock, speed, less_motion)
	if in_arena_match and is_instance_valid(match_arena) and is_instance_valid(match_arena.competitor):
		var facing: Vector3 = match_arena.competitor.position - avatar.position
		avatar.rotation.y = atan2(facing.x, facing.z)
		match_arena.competitor.rotation.y = atan2(-facing.x, -facing.z)
	elif speed > 0.08:
		var yaw := atan2(step.x, step.z)
		avatar.rotation.y = lerp_angle(avatar.rotation.y, yaw, 1.0 - exp(-delta * 12.0))
	elif combat_actor != null:
		var facing := combat_actor.position - avatar.position
		avatar.rotation.y = lerp_angle(avatar.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 12.0))
		var enemy_yaw := atan2(-facing.x, -facing.z)
		combat_actor.rotation.y = lerp_angle(combat_actor.rotation.y, enemy_yaw, 1.0 - exp(-delta * 8.0))
		if combat_actor is EncounterModel and live_combat is Dictionary and not performance.round_active():
			var began := float(live_combat.get("round_start_tick", render_tick))
			combat_actor.prepare_telegraph(String(live_combat.get("telegraph", "")), (render_tick - began) / 4.0)
	idle_clock += delta
	if landmarks != null and not dungeon_open:
		landmarks.advance(idle_clock)
	if impulse_visuals.update_effects(avatar, render_tick, idle_clock, rage_until, less_motion):
		_announce_combat_sound("rage")
	background_opponents.clear()
	street_life.advance(delta, ground_position, not dungeon_open)
	var pursuing: Array[Node3D] = []
	var pursuer := _update_pursuit(pursuit, delta, pursuing)
	if pursuer != null:
		pursuing.append(pursuer)
	for outing in solo_outings.values():
		if outing.get("pursuit") is Dictionary:
			pursuer = _update_pursuit(outing.pursuit, delta, pursuing)
			if pursuer != null:
				pursuing.append(pursuer)
	for mobs in [outdoor_mobs, underground_mobs]:
		for mob in mobs.values():
			if mob.visible and mob not in pursuing and (not performance.round_active() or performance.opponent != mob):
				mob.animate_pet(delta, 0.0, 0.0, 0.0)
	_update_camera(delta, false)
	_update_npcs(delta)
	_update_table_service(delta)
	if in_arena_match and is_instance_valid(match_arena):
		match_arena.advance(delta, idle_clock)
		var rival: HeroAvatar = match_arena.competitor
		if is_instance_valid(rival):
			var rival_action := performance.round_action(performance.opponent_id, performance.enemy_action) \
				if performance.round_active() else "idle"
			rival.animate(delta, 0.0, 0.0, rival_action, performance.round_age)
	var action := performance.round_action("hero", performance.hero_action) if performance.round_active() else "idle"
	var time := performance.round_age
	if chest_visit.get("phase") == "approach" and _chest_fraction(render_tick) >= 0.78:
		action = "distract"
		time = 0.30
	if not debug_pose.is_empty() and avatar.uses_mixamo():
		var pose_action := debug_pose if AnimationSet.ROUND_CLIPS.has(debug_pose) else "idle"
		var pose_activity := debug_pose if AnimationSet.HERO.has(debug_pose) else "idle"
		avatar.set_activity(pose_activity, {"actor_id": "hero", "role": "hero", "seated": debug_pose == "sit"})
		avatar.animate(delta, 0.0, 1.45 if debug_pose in ["walk", "run"] else 0.0, pose_action, fposmod(idle_clock, 2.0))
	else:
		avatar.animate(delta, step.length(), speed, action, time)
	if not _pose_bed_rest():
		avatar.clear_anchor()
		if dining_pose:
			_pose_at_table()
	avatar.sway_intoxicated(hero_intoxication, idle_clock, delta, not sleeping_on_bed and not dining_pose and not less_motion)
	avatar.animate_find(delta, performance.round_active() or sleeping_on_bed or less_motion)
	_update_adventurers(delta)
	var door_visitors: Array[Vector3] = [ground_position]
	for id in npc_walks:
		var visitor: Node3D = npcs.get(id)
		if is_instance_valid(visitor) and visitor.visible:
			door_visitors.append(visitor.global_position)
	for id in adventurers:
		var visitor: Node3D = adventurers[id]
		var outing: Dictionary = solo_outings.get(id, {})
		if visitor.visible and (party_members.has(id) or outing.get("travel") != null):
			door_visitors.append(visitor.global_position)
	places.advance_doors(door_visitors, delta)
	for id in civilian_attacks:
		var injury: Dictionary = civilian_attacks[id]
		var actor: Node3D = npcs[id]
		if not actor.visible or render_tick > float(injury.flee):
			continue
		var phase := clampf((render_tick - float(injury.attacked)) /
			(float(injury.flee) - float(injury.attacked)), 0.0, 1.0)
		var foe := _background_opponent(injury.enemy, injury.site, actor, phase)
		if foe != null:
			var facing := foe.position - actor.position
			actor.rotation.y = atan2(facing.x, facing.z)
		actor.animate(delta, 0.0, 0.0, "defend", phase)
	for foe: Node3D in background_opponents:
		foe.animate_round(delta, background_opponents[foe], 0.0, background_opponents[foe])
	if performance.talker != null and speed < 0.15:
		performance.animate_talk(delta, avatar)
	var kneeling: bool = praying and town != null and town.room_is_open("temple") and speed < 0.12
	prayer_weight = lerpf(prayer_weight, 1.0 if kneeling else 0.0, 1.0 - exp(-delta * 8.0))
	prayer_light.light_energy = 1.1 * prayer_weight
	if prayer_weight > 0.005:
		if kneeling:
			var altar: Vector3 = town.rooms.temple.anchor.to_global(Vector3(0, 0, -2.86))
			var facing := altar - avatar.position
			avatar.rotation.y = lerp_angle(avatar.rotation.y, atan2(facing.x, facing.z), 1.0 - exp(-delta * 10.0))
		if not avatar.uses_mixamo():
			avatar.prayer_pose(prayer_weight, idle_clock)
	if performance.round_active():
		performance.animate_round(delta, avatar)
		if not performance.round_active():
			if victory_clip != &"" and avatar.play_presentation_clip(victory_clip):
				victory_seconds = 2.0
			victory_clip = &""
			if not round_shot.is_empty():
				round_shot = {}
				_show_hero_equipment()
			if not deferred_combat.is_empty():
				var next := deferred_combat
				deferred_combat = {}
				apply_snapshot(next)
			else:
				position_mobs(encounters, live_combat)


func _resume_interrupted_combat(delta: float) -> void:
	if deferred_combat.is_empty():
		return
	combat_visual_hold -= delta
	if performance.round_active() and combat_visual_hold > 0.0:
		return
	var next := deferred_combat
	deferred_combat = {}
	performance.interrupt_round()
	round_shot = {}
	victory_clip = &""
	victory_seconds = 0.0
	apply_snapshot(next)
