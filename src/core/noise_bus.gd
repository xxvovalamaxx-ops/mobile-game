extends Node
## Every sound that matters to gameplay goes through here (autoload "NoiseBus").
##
## Loudness is an abstract 0-100 scale. Reference points:
##   crouch step 6 · slow step 12 · walk 20 · run 38 · glass underfoot +16
##   slow door 0 · fast door 55 · fridge yanked 70 · bottle smash 85
## A listener hears `loudness - loss`, where loss comes from RoomGraph
## (distance, closed doors, walls and floors).

signal noise_emitted(event: Dictionary)

## Recent loudness made by the player, for the HUD bar. Decays over time.
var player_level := 0.0
var last_player_noise_time := -100.0


func _process(delta: float) -> void:
	player_level = maxf(0.0, player_level - delta * 45.0)


func emit_noise(pos: Vector3, loudness: float, kind: StringName, source: Node = null, by_player: bool = false) -> void:
	if loudness <= 0.5:
		return
	var event := {
		"pos": pos,
		"loudness": loudness,
		"kind": kind,
		"source": source,
		"by_player": by_player,
		"time": Game.now(),
	}
	if by_player:
		player_level = maxf(player_level, loudness)
		last_player_noise_time = event.time
		if Game.playing():
			Game.loudest = maxf(Game.loudest, loudness)
	noise_emitted.emit(event)


## What a listener at `listener_pos` makes of an event.
## Returns { level, via } where `via` is the last doorway the sound came through.
func perceive(event: Dictionary, listener_pos: Vector3) -> Dictionary:
	if Game.graph == null:
		var d: float = event.pos.distance_to(listener_pos)
		return {"level": event.loudness - RoomGraph.distance_loss(d), "via": event.pos}
	var s := Game.graph.sound_loss(event.pos, listener_pos)
	return {"level": event.loudness - s.loss, "via": s.via}
