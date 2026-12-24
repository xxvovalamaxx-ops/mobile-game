class_name FreeSave
extends SaveGame
## A run also keeps the small things somebody has touched (still.gd): where each is now, or nothing for
## one that is broken. A door that is held shut is kept with what holds it (free_loose.gd).


func capture() -> Dictionary:
	var d := super()
	var touched := {}
	for s: Still in (_building as FreeBuilding).stills.values():
		for id: String in s.touched:
			var l: Variant = s.touched[id]
			touched[id] = (l as FreeLoose).to_save() if _there(l) else {}
	d["touched"] = touched
	return d


func restore(data: Dictionary) -> void:
	var touched: Dictionary = SaveFile.field(data, "touched", {})
	super(data)
	for id: Variant in touched:
		for s: Still in (_building as FreeBuilding).stills.values():
			var l := s.take_id(id) if id is String else null
			if l == null:
				continue
			var d: Dictionary = SaveFile.field(touched, id, {})
			if d.is_empty():
				l.queue_free()
			else:
				l.from_save(d)
