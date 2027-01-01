extends Node3D
## Building #1: the first playable. Builds the world, wires the pieces together
## and owns the two endings of a run: thrown out, or out alive.

const OUTSIDE_AMBIENT := 0.9
const INSIDE_AMBIENT := 0.045
const STREET_FOG := Color(0.835, 0.838, 0.809)    # the mist, and the sky where the two meet (street_light.gdshaderinc has it too)
const STREET_FOG_DENSITY := 0.0035               # thin in the yard itself: its depth comes in sheets (dress_street.gd)
const STREET_FOG_ON_SKY := 0.35
const WAKE_SPOT := Vector3(4.5, 0.05, 16.3)

var building: Building
var player: Player
var hunter: Hunter
var lodger: CharacterBody3D               # the extra `lodger`: somebody else who lives here (src/hunter/lodger.gd)
var director: Director
var hud: Hud
var overlays: Overlays
var saver: SaveGame
## Where this run is kept. Set it before the scene starts, or leave it empty.
var save_path := ""

var _env: Environment
var _sun: DirectionalLight3D
var _fill: DirectionalLight3D
var _lens_material: ShaderMaterial
var real_light: RealLight        # the extra "heavens"; null without it
var _room_tone: AudioStreamPlayer
var _outside_amb: AudioStreamPlayer
var _inside_mix := 0.0          # 0 on the street, 1 once the building has closed around you
var _been_inside := false
var _loudest_kind: StringName = &""
var _loudest := 0.0
var _hint_time := 0.0
var _hint_shown := false
var _caught_at := Vector3.INF     # while it has you: where it got you


func _ready() -> void:
	get_tree().paused = false
	Game.reset_run()
	Extras.choose()
	if Extras.on(&"heavens"):
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("--cover="):      # so much cloud and no other, for pictures: 0 clear .. 1 closed
				Heavens.forced = arg.get_slice("=", 1).to_float()
		Heavens.begin(_hour())
	else:
		Heavens.on = false
	Night.choose()
	var skip_intro := OS.get_cmdline_user_args().has("--skip-intro")
	# Only the game itself keeps runs. Tests and screenshots build this scene
	# too, inside their own, and must never touch a player's.
	if save_path == "" and get_tree().current_scene == self and not skip_intro:
		save_path = SaveGame.PATH
	saver = Extras.kind(SaveGame).new(self, save_path)
	_build_environment()

	building = Extras.kind(Building).new()
	building.name = "Building"
	building.seeds = saver.seeds(building.seeds)
	Items.own.clear()      # whoever lived there in the last game took their papers along
	if Extras.on(&"lives"):
		building.seeds["lives"] = (load("res://src/world/lives.gd") as GDScript).call(&"begin", saver.kept, save_path != "")
	add_child(building)
	building.assemble()
	if Extras.on(&"visits"):
		(load("res://src/visits/visits.gd") as GDScript).call(&"begin", self)
	add_child(saver)
	saver.know(building)
	Game.building = building
	Game.graph = building.graph

	player = Extras.kind(Player).new()
	player.name = "Player"
	add_child(player)
	player.place(building.spawn_pos, building.spawn_yaw)
	Game.player = player
	if Extras.on(&"travels") and TorchAir.start(self, player, building) != null:
		player._bounce.visible = false

	hunter = Extras.kind(Nurse if _monster() == "nurse" else Hunter).new()
	hunter.name = "Hunter"
	add_child(hunter)
	hunter.global_position = building.nest_pos
	hunter.rotation.y = 2.2
	Game.hunter = hunter
	if Extras.on(&"lodger"):
		lodger = (load("res://src/hunter/lodger.gd") as GDScript).new()
		lodger.name = "Lodger"
		add_child(lodger)
		lodger.call(&"at_home")

	director = Director.new()
	director.name = "Director"
	add_child(director)
	Game.director = director

	# The camera itself: dark corners and grain, under the interface.
	var lens := CanvasLayer.new()
	lens.name = "Lens"
	lens.layer = 0
	add_child(lens)
	var film := ColorRect.new()
	film.set_anchors_preset(Control.PRESET_FULL_RECT)
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var film_mat := ShaderMaterial.new()
	film_mat.shader = preload("res://src/shaders/lens.gdshader")
	if not Night.is_day():
		# True colours, and in the dark the floor of a small sensor: its noise, not mist. Measured on the owner's night pictures.
		film_mat.set_shader_parameter(&"balance", Vector3(1.0, 0.985, 1.03))
		film_mat.set_shader_parameter(&"air", Vector3(0.0115, 0.0125, 0.0120))
		film_mat.set_shader_parameter(&"shadow_tint", Vector3(0.985, 1.0, 1.01))
		film_mat.set_shader_parameter(&"light_tint", Vector3(1.01, 1.0, 0.985))
	film.material = film_mat
	_lens_material = film_mat
	if Heavens.on:
		real_light = RealLight.new(self)
		add_child(real_light)
	lens.add_child(film)

	var ui := CanvasLayer.new()
	ui.name = "UI"
	add_child(ui)
	hud = Extras.kind(Hud).new()
	hud.name = "Hud"
	hud.player = player
	ui.add_child(hud)
	overlays = Overlays.new()
	overlays.name = "Overlays"
	overlays.hud = hud
	ui.add_child(overlays)
	ui.add_child(Readout.new(hud))

	if Extras.on(&"caught"):
		add_child(Caught.new(self))
	if Extras.on(&"alive"):
		(load("res://src/life/neighbours.gd") as GDScript).call(&"begin", self)

	_outside_amb = _ambience(&"outside_loop", &"Outside", -4.0)
	_room_tone = _ambience(&"room_tone_loop", &"Body", -60.0)

	Game.caught.connect(_on_caught)
	Game.settings_changed.connect(_apply_settings)
	NoiseBus.noise_emitted.connect(_on_noise)
	overlays.intro_finished.connect(_on_intro_finished)
	overlays.restart_requested.connect(_restart)
	overlays.continue_requested.connect(_on_continue)
	overlays.resume_requested.connect(func() -> void: saver.restore(saver.kept))
	_apply_settings()
	Smooth.begin(self)
	_update_mix(1.0)

	if not saver.kept.is_empty():
		overlays.play_intro(true)
	elif skip_intro:
		overlays.fade_to(0.0, 0.1)
		_on_intro_finished()
	else:
		overlays.play_intro()


func _apply_settings() -> void:
	if not Smooth.steers:      # on a phone the game finds the sharpness itself (src/core/smooth.gd)
		get_viewport().scaling_3d_scale = clampf(Game.render_scale, 0.5, 1.0)
	_env.tonemap_exposure = clampf(Game.brightness, 0.6, 2.0) * 1.35


func _ambience(clip: StringName, bus: StringName, db: float) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = Sfx.stream(clip)
	p.bus = bus
	p.volume_db = db
	add_child(p)
	if p.stream != null:
		p.play()
	return p


## Which of the two lives here: the child, unless this run was begun with the nurse.
func _monster() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--monster="):
			return arg.get_slice("=", 1)
	return SaveFile.field(saver.kept, "monster", "child")


## Where the clock of the real sky starts: `-- --hour=17.2`, the run there is to go back to, two at night with the extra "night", or by itself.
func _hour() -> float:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--hour="):
			return arg.get_slice("=", 1).to_float()
	return 2.0 if Extras.on(&"night") else -1.0


# ------------------------------------------------------------ look of the world

func _build_environment() -> void:
	_env = Environment.new()
	var sky_mat := ProceduralSkyMaterial.new()
	# Overcast, and thinnest where the sun stands: no disc, only a glow.
	sky_mat.sky_top_color = Night.mist(Color(0.80, 0.815, 0.80))
	sky_mat.sky_horizon_color = Night.mist(STREET_FOG)
	sky_mat.ground_horizon_color = Night.mist(STREET_FOG)
	sky_mat.ground_bottom_color = Night.tinted(Color(0.1, 0.13, 0.09))
	sky_mat.sun_angle_max = 46.0
	sky_mat.sun_curve = 0.09
	sky_mat.sky_curve = 0.3
	var sky := Sky.new()
	sky.sky_material = sky_mat
	_env.sky = sky
	_env.background_mode = Environment.BG_SKY
	# Flat colour ambient that we dim by hand at the threshold. No sky light
	# leaking into sealed rooms, no reflection probes to pay for.
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.62, 0.72, 0.68)
	_env.ambient_light_energy = OUTSIDE_AMBIENT
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_env.tonemap_mode = Environment.TONE_MAPPER_AGX
	_env.fog_enabled = true
	_env.fog_light_color = STREET_FOG
	_env.fog_density = STREET_FOG_DENSITY
	_env.fog_sky_affect = STREET_FOG_ON_SKY
	_env.fog_sun_scatter = 0.0
	# Bloom around anything brighter than the room: the gaps in the boards,
	# the torch on wet tile.
	_env.glow_enabled = true
	_env.glow_intensity = 0.55
	_env.glow_strength = 0.95
	_env.glow_bloom = 0.02
	_env.glow_hdr_threshold = 1.1
	_env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	_env.adjustment_enabled = true
	_env.adjustment_contrast = 1.12 if Night.is_day() else 1.03
	_env.adjustment_saturation = 1.0
	var we := WorldEnvironment.new()
	we.environment = _env
	add_child(we)

	# The sun and its fill only touch the street side (render layer 2), so no
	# daylight ever leaks through a wall. Inside, the only shadow is your torch.
	_sun = DirectionalLight3D.new()
	# Low, through the trees behind you: it rakes the front of the clinic in patches.
	_sun.basis = Basis.looking_at(-DressStreet.TO_SUN)
	_sun.light_color = Color(1.0, 0.95, 0.84)
	_sun.light_energy = 0.4 * Night.sky().x        # it only just gets through the cloud: no shadow, the models carry their own shade
	_sun.light_cull_mask = 2
	_sun.shadow_enabled = false
	add_child(_sun)
	_fill = DirectionalLight3D.new()
	# The sky itself, from overhead and a little to the right.
	_fill.basis = Basis.looking_at(Vector3(-0.35, -0.85, -0.4))
	_fill.light_color = Color(0.62, 0.76, 0.72)
	_fill.light_energy = 0.5 * Night.sky().y
	_fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	_fill.light_cull_mask = 2
	_fill.shadow_enabled = false
	add_child(_fill)


## The building closes around you: light, fog and the sound of the street all
## fall away over the first few steps past the door.
func _update_mix(delta: float) -> void:
	var p := player.global_position
	var target := 0.0
	if building.graph.is_inside(p):
		target = clampf((14.3 - p.z) / 1.6, 0.0, 1.0)
	_inside_mix = move_toward(_inside_mix, target, delta * 0.8)
	var m := smoothstep(0.0, 1.0, _inside_mix)
	var door := building.entry_door.open_fraction() if building.entry_door != null else 0.0
	if Heavens.on:      # real_light.gd sets the air and the lamps
		Sfx.set_outside_mix(m, door)
		_room_tone.volume_db = lerpf(-60.0, -15.0, m)
		return
	var left := Night.sky().y
	_env.ambient_light_energy = lerpf(OUTSIDE_AMBIENT, INSIDE_AMBIENT, m) * left
	# At night the damp air shows only in the beam: what lies beyond it is black, not grey.
	_env.fog_light_color = Night.mist(STREET_FOG).lerp(Color(0.024, 0.034, 0.035) * (1.0 if Night.is_day() else 0.03), m)
	_env.fog_density = lerpf(STREET_FOG_DENSITY, 0.05 if Night.is_day() else 0.03, m)
	_env.fog_sky_affect = lerpf(STREET_FOG_ON_SKY, 0.0, m)
	# The street is only drawn (and shadowed) while it can be seen.
	var street_visible := m < 0.98 or door > 0.01
	_sun.visible = street_visible
	_fill.visible = street_visible
	Sfx.set_outside_mix(m, door)
	_room_tone.volume_db = lerpf(-60.0, -15.0, m)


# ------------------------------------------------------------ run flow

func _on_intro_finished() -> void:
	Game.state = Game.State.PLAYING
	player.input_locked = false


func _process(delta: float) -> void:
	_update_mix(delta)
	if not Game.playing():
		return
	var p := player.global_position
	var inside := building.graph.is_inside(p)
	if inside:
		_been_inside = true
	elif _been_inside and p.z > building.exit_line_z:
		_been_inside = false
		if _loot().size() > 0:
			_escape()
	# One nudge, once, if they stand at the door for a long while without trying it.
	if not _hint_shown and not _been_inside:
		_hint_time += delta
		if building.entry_door.open_fraction() > 0.05:
			_hint_shown = true
		elif _hint_time > 22.0:
			_hint_shown = true
			Game.say("Touch the door. Push." if Game.touch_ui else "Hold the mouse on the door. Push.")


func _on_noise(ev: Dictionary) -> void:
	if ev.by_player and Game.playing() and ev.loudness > _loudest:
		_loudest = ev.loudness
		_loudest_kind = ev.kind


func _loot() -> Array[StringName]:
	var out: Array[StringName] = []
	for id in player.inventory:
		if int(Items.def(id).get("value", 0)) > 0 and not Items.has_tag(id, &"pocket"):
			out.append(id)
	return out


func _loudest_label() -> String:
	match _loudest_kind:
		&"smash":
			return "breaking glass"
		&"pop":
			return "the fridge door"
		&"slam", &"shut":
			return "a door, shut hard"
		&"creak":
			return "a hinge, pulled too fast"
		&"impact":
			return "something thrown"
		&"rattle":
			return "a locked handle"
		&"step":
			return "running" if _loudest > 30.0 else "your own footsteps"
		&"breath":
			return "your own breathing"
	return "almost nothing" if _loudest < 8.0 else "a small sound"


func _escape() -> void:
	Game.state = Game.State.ESCAPED
	player.input_locked = true
	player.release_grab()
	var summary := {
		"time": Game.time_inside,
		"loudest_label": _loudest_label(),
		"catches": Game.catches,
		"items": _loot(),
		"notes": Game.notes_read.size(),
	}
	saver.save()
	Game.escaped.emit(summary)
	overlays.show_summary(summary)


func _on_continue() -> void:
	Game.state = Game.State.PLAYING
	player.input_locked = false


func _restart() -> void:
	saver.forget()
	get_tree().paused = false
	get_tree().reload_current_scene()


## It does not kill. It puts you out, shuts the door, and keeps what you carried.
func _on_caught(count: int) -> void:
	if Game.state != Game.State.PLAYING:
		return
	Game.state = Game.State.CAUGHT
	Game.catches = count
	_caught_at = player.global_position
	saver.save()      # closing the game is no way out of this
	player.input_locked = true
	player.release_grab()
	if Caught.now != null and Caught.now.take(count):
		return      # from here on it is caught.gd's, which ends it with _put_out or lets you go
	player.shake(1.0)
	Sfx.play(&"caught", 0.0)
	Game.vibrate(450, 1.0)
	overlays.fade_to(1.0, 0.22)
	await get_tree().create_timer(1.9, false).timeout
	var had_pack := _put_out(count)
	Sfx.play(&"thud", -4.0, 0.7)
	await get_tree().create_timer(1.3, false).timeout
	overlays.fade_to(0.0, 2.6)
	Game.state = Game.State.PLAYING
	player.input_locked = false
	if had_pack:
		Game.say("It kept your pack.")
	elif count >= 3:
		Game.say("It knows you now.")


## Outside, without the pack. True if there was one to lose.
func _put_out(count: int) -> bool:
	var had_pack := player.has_pack
	var lost := player.take_pack()
	if had_pack:
		var pack := Pickup.create_pack(lost)
		building.add_child(pack)
		pack.global_position = building.pack_spot(count, _caught_at + Vector3(0.0, 0.02, 0.0))
	building.entry_door.force_closed()
	player.place(WAKE_SPOT, 0.0)
	if player.flashlight_on:
		player._set_flashlight(false, true)
	hunter.after_catch()
	director.on_caught()
	_been_inside = false
	_inside_mix = 0.0
	_caught_at = Vector3.INF
	return had_pack


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func to_save() -> Dictionary:
	var d := {
		"been_inside": _been_inside, "inside_mix": _inside_mix, "loudest": _loudest, "loudest_kind": _loudest_kind,
		"hint_time": _hint_time, "hint_shown": _hint_shown, "over": Game.state == Game.State.ESCAPED,
	}
	if _caught_at.is_finite():
		d["caught_at"] = _caught_at
	if Heavens.on:
		d["hour"] = Heavens.hour + 24.0 * Heavens.day
	if Caught.now != null:
		d["caught"] = Caught.now.to_save()
	if lodger != null:
		d["lodger"] = lodger.call(&"to_save")
	return d


## The last step of taking a run up again: the world is back, and stands still
## until you say so.
func from_save(d: Dictionary) -> void:
	_been_inside = SaveFile.field(d, "been_inside", false)
	_inside_mix = SaveFile.field(d, "inside_mix", 0.0)
	_loudest = SaveFile.field(d, "loudest", 0.0)
	_loudest_kind = SaveFile.field(d, "loudest_kind", &"")
	_hint_time = SaveFile.field(d, "hint_time", 0.0)
	_hint_shown = SaveFile.field(d, "hint_shown", false)
	_caught_at = SaveFile.field(d, "caught_at", Vector3.INF)
	if real_light != null and d.has("hour"):
		var at: float = SaveFile.field(d, "hour", 15.5)
		Heavens.day = int(at / 24.0)
		real_light.set_hour(fposmod(at, 24.0))
	if Caught.now != null:
		Caught.now.from_save(SaveFile.field(d, "caught", {}))
	if lodger != null:
		lodger.call(&"from_save", SaveFile.field(d, "lodger", {}))
	Game.state = Game.State.PLAYING
	player.input_locked = false
	if _caught_at.is_finite():
		_put_out(Game.catches)
	_update_mix(0.0)
	if SaveFile.field(d, "over", false):
		_escape()
	else:
		overlays.open_pause()
	overlays.fade_to(0.0, 1.2)
