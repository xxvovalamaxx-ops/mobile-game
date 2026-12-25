extends RefCounted
## Checks for src/core/extras.gd. Called by run_tests.gd (`t`).


func run(t: Node) -> void:
	print("\n== extras: added, never instead")
	var kept := Game.extras.duplicate()
	var seen := {}
	var plain := true
	for extra: Dictionary in Extras.LIST:
		seen[extra.id] = true
		plain = plain and String(extra.name) != "" and String(extra.tells) != ""
	t.check(seen.size() == Extras.LIST.size() and plain, "every extra has its own id, a name and a line that says what it is", str(seen.keys()))
	t.check((Extras.on(&"night") or Extras.on(&"heavens")) != Night.is_day(), "the night is one of them")
	t.check(not Extras.on(&"no_such_thing") and not Extras.wanted(&"no_such_thing"), "what is not on the list is off")
	var stray: Array[String] = []
	for extra: Dictionary in Extras.LIST:
		if extra.has("brings") and ResourceLoader.has_cached(extra.brings) != Extras.on(extra.id):
			stray.append(String(extra.id))
	t.check(stray.is_empty(), "what an extra brings is loaded with its switch on, and not even looked at with it off", str(stray))
	var was := Extras.on(&"night")
	Game.extras["night"] = not was
	t.check(Extras.wanted(&"night") != was and Extras.on(&"night") == was, "a switch waits for the next start and changes nothing under your hands")
	Game.extras = kept
	var over: Overlays = t.main.overlays
	over._extras.visible = true
	over.open_pause()
	t.check(over._pause.visible and not over._extras.visible, "Escape or the phone's back button leads from the extras to the pause screen")
	over.close_pause()
