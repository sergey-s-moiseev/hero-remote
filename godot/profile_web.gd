extends Node

const HeroEquipment := preload("res://hero_equipment.gd")
const PartyPreview := preload("res://party_preview.gd")
const EquipmentVisual := preload("res://equipment_visuals.gd")
const WebGearStream := preload("res://web_gear_stream.gd")


func _ready() -> void:
	if OS.has_feature("web") and FileAccess.file_exists("res://web-gear.json"):
		var gear := WebGearStream.new("../gear/")
		add_child(gear)
		EquipmentVisual.request_web_asset = gear.request_asset
		EquipmentVisual.is_web_asset = gear.has_asset
		gear.pack_loaded.connect(func() -> void: EquipmentVisual.gear_revision += 1)
	if OS.has_feature("web") and JavaScriptBridge.eval("location.search") == "?party":
		add_child(PartyPreview.new())
	else:
		add_child(HeroEquipment.new())
