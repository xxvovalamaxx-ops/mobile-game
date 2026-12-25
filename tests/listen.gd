extends Node
## The sound engine as a wav you can listen to (and measure). Plays a short tour
## in real time with no screen attached: steps in three rooms, a thud with walls
## in the way, and a hum that comes closer and stops.
##
##   godot --headless res://tests/listen.tscn -- --skip-intro --out=C:/some/tour.wav
##
## With --bare the ambience is muted, for measuring tails.

var _start := 0
var _rec := AudioEffectRecord.new()


func _ready() -> void:
	var out := "user://tour.wav"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	if OS.get_cmdline_user_args().has("--bare"):
		for bus in ["Body", "Outside", "Dread"]:
			AudioServer.set_bus_mute(AudioServer.get_bus_index(bus), true)
	await _wait(1.0)
	Game.hunter.set_physics_process(false)
	AudioServer.add_bus_effect(0, _rec)
	_rec.set_recording_active(true)
	_start = Time.get_ticks_msec()
	var p := Game.player
	var b := Game.building
	b.doors[&"kitchen"].force_closed()

	for spot: Array in [["lobby", Vector3(4.5, 0.05, 11.0)], ["corridor", Vector3(8.0, 0.05, 6.8)], ["store", Vector3(13.0, 0.05, 3.0)]]:
		p.place(spot[1], 0.0)
		await _wait(2.2)
		_say("steps, " + spot[0])
		for i in 5:
			Sfx.play(&"step_tile", -6.0)
			await _wait(0.5)

	p.place(Vector3(10.5, 0.05, 6.8), 0.0)
	await _wait(2.0)
	_say("thud in the same corridor, 3 m")
	Sfx.play_at(&"thud", Vector3(13.5, 1.0, 6.8))
	await _wait(1.6)
	_say("thud behind the shut kitchen door, 3 m")
	Sfx.play_at(&"thud", Vector3(11.5, 1.0, 9.6))
	await _wait(1.6)
	_say("step overhead")
	for i in 3:
		Sfx.play_at(&"hunter_step", Vector3(10.0 + i * 0.7, Building.UP + 0.1, 6.8), -3.0)
		await _wait(0.7)
	_say("settling, far off")
	Sfx.play_at(&"settle", Vector3(2.0, Building.UP + 2.6, 6.8), -6.0, 0.9, 7.0)
	await _wait(5.0)

	p.place(Vector3(4.5, 0.05, 11.0), 0.0)
	var mouth := Node3D.new()
	b.add_child(mouth)
	mouth.global_position = Vector3(13.0, 1.5, 6.8)
	var hum := Sfx.make_loop(mouth, &"hum_loop", 4.5)
	hum.play(0.2)
	var base := -50.0
	_say("a hum comes down the corridor and into the lobby")
	var began := Time.get_ticks_msec()
	while Time.get_ticks_msec() - began < 9000:
		var t := (Time.get_ticks_msec() - began) / 9000.0
		var at := Vector3(13.0, 1.5, 6.8).lerp(Vector3(3.5, 1.5, 6.8), minf(t * 1.4, 1.0))
		if t > 0.72:
			at = Vector3(3.5, 1.5, 6.8).lerp(Vector3(3.6, 1.5, 9.0), (t - 0.72) / 0.28)
		mouth.global_position = at
		base = move_toward(base, -6.0, 0.6)
		hum.volume_db = base + float(Sfx.occlusion(at).db)   # what hunter.gd does
		Game.tension = t * 0.6
		await get_tree().process_frame
	_say("it stops")
	while hum.volume_db > -79.0:
		hum.volume_db -= 9.0
		await get_tree().process_frame
	await _wait(3.0)
	_say("one step in the silence")
	Sfx.play(&"step_tile", -12.0)
	await _wait(3.0)
	_say("shriek")
	Sfx.play_at(&"shriek", mouth.global_position, -2.0, 1.0, 6.0)
	Game.tension = 1.0
	await _wait(4.0)
	_say("end")
	_rec.set_recording_active(false)
	_rec.get_recording().save_to_wav(out)
	print("saved ", out)
	get_tree().quit()


func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _say(what: String) -> void:
	print("%6.2f  %s" % [(Time.get_ticks_msec() - _start) / 1000.0, what])
