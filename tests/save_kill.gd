extends Node
## Plays the real game for a while and then kills its own process, as a phone
## does, often in the middle of writing. Run it over and over: each start checks
## what the last one lost.
##
##   for i in $(seq 21); do godot --headless --fixed-fps 60 res://tests/save_kill.tscn -- --skip-intro; done
##
## Prints one line per start. It keeps its own folder and never opens a player's run.

const DIR := "user://test_kill"
const SPOTS: Array[Vector3] = [Vector3(4.5, 0.05, 11.0), Vector3(3.0, 0.05, 6.3), Vector3(3.0, 0.05, 2.5), Vector3(9.0, 0.05, 2.3), Vector3(6.4, 3.25, 6.4)]


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(DIR)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	main.save_path = DIR + "/run.save"
	main.process_mode = Node.PROCESS_MODE_PAUSABLE
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(main)
	get_tree().root.size = Vector2i(1280, 720)
	var saver: SaveGame = main.saver
	var log_path := DIR + "/clock"
	if FileAccess.file_exists(log_path):
		var was := FileAccess.get_file_as_string(log_path).to_float()
		var clock: float = saver.kept.game.clock if not saver.kept.is_empty() else -1.0
		print("KILL lost %.2f s of play (killed at %.1f, back at %.1f)  %s  files %s" % [was - clock, was, clock,
			"ok" if clock >= 0.0 and was - clock < 20.0 else "FAIL", DirAccess.get_files_at(DIR)])
	if not saver.kept.is_empty():
		(main.overlays._continue as Button).pressed.emit()
		main.overlays.close_pause()
	for i in randi_range(60, 26 * 60):
		if i % 500 == 0:
			Game.player.place(SPOTS.pick_random(), randf() * TAU)
		await get_tree().physics_frame
	var file := FileAccess.open(log_path, FileAccess.WRITE)
	file.store_string(str(Game.now()))
	file.close()
	if randf() < 0.7:
		saver.save()                              # and stopped somewhere inside this
		OS.delay_usec(randi_range(0, 6000))
	OS.kill(OS.get_process_id())
