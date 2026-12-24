class_name Visits
extends Node
## The extra "Later visits": the first time inside is always the same building, for its opening is
## directed. Once somebody has been in there for a while, every new run finds a few things changed
## (changes.gd). A run taken up again keeps the visit it was.
##
## It keeps one word between runs, in a file of its own: whether the first visit has been.

const FILE := "user://visits.cfg"
const SEEN_AFTER := 20.0        # s inside before a first visit counts as one

static var forced := -1         # tests: which visit the next run is


## Called by main.gd once the building stands and before the saver looks at it.
static func begin(main: Node) -> void:
	var building: Building = main.building
	var saver: SaveGame = main.saver
	var visit := 0
	if saver.kept.is_empty():
		visit = _next()
	else:
		visit = int(building.seeds.get("visit", 0))      # one from before there were visits was a first
	building.seeds["visit"] = visit                      # kept with the run, like the other seeds
	if visit != 0:
		Changes.apply(building, Changes.plan(building, visit))
	elif forced < 0 and main.save_path != "":
		main.add_child(Visits.new())


## 0 is the first visit. Tests and pictures always get that one, or the one they ask for (`-- --run-seed=N`).
static func _next() -> int:
	if forced >= 0:
		return forced
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--run-seed="):
			return int(a.get_slice("=", 1))
	return randi_range(1, 0x7fffffff) if seen() and not OS.get_cmdline_user_args().has("--skip-intro") else 0


static func seen() -> bool:
	var cfg := ConfigFile.new()
	return cfg.load(FILE) == OK and bool(cfg.get_value("visits", "first_is_over", false))


## Looks in now and then during a first visit, and is gone as soon as it counts.
func _ready() -> void:
	name = "Visits"
	var every := Timer.new()
	every.wait_time = 5.0
	every.timeout.connect(_look)
	add_child(every)
	every.start()


func _look() -> void:
	if Game.time_inside < SEEN_AFTER:
		return
	var cfg := ConfigFile.new()
	cfg.set_value("visits", "first_is_over", true)
	cfg.save(FILE)
	queue_free()
