extends Node

const HeroEquipment := preload("res://hero_equipment.gd")
const PartyPreview := preload("res://party_preview.gd")


func _ready() -> void:
	if OS.has_feature("web") and JavaScriptBridge.eval("location.search") == "?party":
		add_child(PartyPreview.new())
	else:
		add_child(HeroEquipment.new())
