class_name Extras
## Everything that is added to the game gets a line here and a switch on the pause screen ("Extras").
##
## The rule (owner, 23 December 2026): new work is added, nothing that is there is taken away. With every switch off the
## game is exactly what it was before the extra existed: the same pictures, sounds and rules. So whatever belongs to an
## extra asks `Extras.on(&"its_id")` first, and leaves the other path alone. Repairs of plain faults are not extras.
##
## The choice is taken once per start (`choose`), so a run never changes under the player's hands.
## `-- --extras=night,other` (or `all`, or `none`) chooses from the command line, for pictures and tests.
##
## An extra that changes how the game's own things behave brings classes that extend them, and `stand_in` puts them in
## their place for this start (`brings` is the script that does it; it is not even loaded while the switch is off).
## The class it extends stays word for word as it was. Two extras that extend the same class: the second extends the first's.

const LIST: Array[Dictionary] = [
	{"id": &"night", "name": "Night", "tells": "Two in the morning, rain, and only your torch", "at_first": false},
	{"id": &"hands", "name": "Free hands", "tells": "Lift, stack and wedge things: a chair under a handle keeps a door shut", "at_first": false,
		"brings": "res://src/free_hands/free_hands.gd"},
	{"id": &"strain", "name": "Doors that give", "tells": "With free hands: you hear how long a blocked door will hold, and feel each blow. No block holds for ever", "at_first": true,
		"with": &"hands", "brings": "res://src/free_hands/door_strain.gd"},
	{"id": &"visits", "name": "Later visits", "tells": "After your first time inside, the keys and some things are not where they were", "at_first": false},
	{"id": &"heavens", "name": "Real sun and moon", "tells": "The day goes by: evening, dark, moonlight, morning", "at_first": false},
	{"id": &"travels", "name": "Light that travels", "tells": "What the torch hits gives its own colour back, and that light goes on, round corners and through open doors", "at_first": false},
	{"id": &"water", "name": "Standing water", "tells": "Deep puddles that mirror the house and the torch, and give your steps away", "at_first": false},
	{"id": &"fallen", "name": "Fallen plaster", "tells": "What fifty years dropped on the floors, and it crunches", "at_first": false},
	{"id": &"tracks", "name": "Tracks and smell", "tells": "Every floor remembers feet, yours and its. You read them with your eyes, it reads the same ones with its nose, and water washes them off", "at_first": true},
	{"id": &"sign", "name": "Sign on the canopy", "tells": "The clinic's name in iron letters over the door, one of them loose", "at_first": false},
	{"id": &"smooth", "name": "Smooth by itself", "tells": "On a phone: the picture gets as fine as this phone can keep up, and changes only where you cannot see it", "at_first": true},
	{"id": &"caught", "name": "In its hand", "tells": "When it gets you the picture stays: it goes through what you carry, and one hand is still yours", "at_first": true},
	{"id": &"lives", "name": "Who lived here", "tells": "Every new run somebody else had the flat upstairs: their name at the bell, their things as they left them", "at_first": true},
	{"id": &"alive", "name": "Life that goes on", "tells": "Whatever lives on this block goes on living while you are away, and changes. What hunts you is one of them", "at_first": true},
	{"id": &"lodger", "name": "Somebody else lives here", "tells": "Something big has its own day in this house: it sleeps, drinks, wanders. It does not want you. It cannot bear light that burns for nothing", "at_first": true},
]

static var forced := ""                 # tests: as if this had been asked for with --extras=
static var _on: Dictionary = {}         # what this start was begun with
static var _instead: Dictionary = {}    # one of the game's classes -> the one that stands in for it


static func on(id: StringName) -> bool:
	return _on.get(id, false)


## The class to make a `plain` of: itself, unless an extra that is on brought one of its own.
static func kind(plain: GDScript) -> GDScript:
	return _instead.get(plain, plain)


static func stand_in(plain: GDScript, own: GDScript) -> void:
	_instead[plain] = own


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
	_instead.clear()
	var asked := forced
	for arg in OS.get_cmdline_user_args():
		if forced == "" and arg.begins_with("--extras="):
			asked = arg.trim_prefix("--extras=")
	for extra in LIST:
		var yes := wanted(extra.id)
		if asked != "":
			yes = asked == "all" or (asked != "none" and asked.split(",").has(String(extra.id)))
		yes = yes and _on.get(extra.get("with", &""), true)      # some mean nothing without another, further up
		_on[extra.id] = yes
		if yes and extra.has("brings"):
			(load(extra.brings) as GDScript).call(&"plug_in")
