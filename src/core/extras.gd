class_name Extras
## Everything that is added to the game gets a line here and a switch on the pause screen ("Extras").
##
## The rule (owner, 23 December 2026): new work is added, nothing that is there is taken away. With every switch off the
## game is exactly what it was before the extra existed: the same pictures, sounds and rules. So whatever belongs to an
## extra asks `Extras.on(&"its_id")` first, and leaves the other path alone. Repairs of plain faults are not extras.
##
## The choice is taken once per start (`choose`), so a run never changes under the player's hands.
## `-- --extras=night,other` (or `all`, or `none`) chooses from the command line, for pictures and tests.

const LIST: Array[Dictionary] = [
	{"id": &"night", "name": "Night", "tells": "Two in the morning, rain, and only your torch", "at_first": false},
	{"id": &"heavens", "name": "Real sun and moon", "tells": "The day goes by: evening, dark, moonlight, morning", "at_first": false},
	{"id": &"water", "name": "Standing water", "tells": "Deep puddles that mirror the house and the torch, and give your steps away", "at_first": false},
	{"id": &"fallen", "name": "Fallen plaster", "tells": "What fifty years dropped on the floors, and it crunches", "at_first": false},
	{"id": &"sign", "name": "Sign on the canopy", "tells": "The clinic's name in iron letters over the door, one of them loose", "at_first": false},
]

static var _on: Dictionary = {}         # what this start was begun with


static func on(id: StringName) -> bool:
	return _on.get(id, false)


## What the player has set for the next start.
static func wanted(id: StringName) -> bool:
	for extra in LIST:
		if extra.id == id:
			return Game.extras.get(String(id), extra.at_first)
	return false


static func want(id: StringName, yes: bool) -> void:
	Game.extras[String(id)] = yes
	Game.save_settings()


## Once per start, before anything is built.
static func choose() -> void:
	_on.clear()
	var asked := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--extras="):
			asked = arg.trim_prefix("--extras=")
	for extra in LIST:
		var yes := wanted(extra.id)
		if asked != "":
			yes = asked == "all" or (asked != "none" and asked.split(",").has(String(extra.id)))
		_on[extra.id] = yes
