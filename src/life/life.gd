class_name Life
extends RefCounted
## Everybody who lives on this block, as small records that go on living whether anybody looks or not.
##
## Nobody here is told what to do and there is no list of kinds. A record (Being) says where it sleeps, what it
## lives on, what it fears, what hurt it, how it is built, and how much of it is still a person. Places hold what
## there is to live on, and the doors between them. When two records meet, one of three things happens: the one
## goes out of the other's way, takes from it, or shares with it.
##
## What a body does, it becomes: arms that break doors get thicker, eyes that never see light close up. What is
## not used goes. A new one has something of both it came from, and starts from what they had become.
##
## It runs in steps. A step gives one in sixteen of them a turn, so it always costs next to nothing; sixteen steps
## are a round, eight rounds a day and a night. neighbours.gd runs one every few seconds while somebody plays, and
## the nights between two visits all at once. Nothing here knows about rooms, nodes or the player: tests run whole
## blocks with nobody there.

const SHARE := 16                # one in so many has its turn in a step
const ROUNDS := 8                # rounds in a day and a night
const NIGHT := SHARE * ROUNDS    # steps
const DAY: Array[float] = [0.6, 1.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0]
const MOST := 200                # no more than this, however well they live
const FULL := 2.0                # as much as one can have eaten
const FIRST := 30                # how many there are when a block begins
const HANDLES := 0.45            # more of a person left than this, and it knows how to open a door
const SHUT := 0.06               # an eye with less than this left has closed, and stays closed
const HISTORY := 4000            # what the diary has not written yet; older things are dropped

enum { GROWS, LEFT, SMALL, OTHERS }                 # what there is to live on: what grows, what was left behind, what scurries, each other
enum { NOTHING, HUNGER, ANOTHER, LIGHT, BANG }      # what hurt it last
enum { RUMMAGES, POUNCES, BREAKS, FIGHTS, RUNS, WALKS }     # what somebody could hear of it
enum { DIED, KILLED, BORN, TOOK, BEATEN_OFF, GAVE, MOVED, BROKE, BLOCKED, CHANGED, WOKE, STUNNED, FED_ON_YOU, FLED_YOU, LOST_YOU, LET_GO }

## The storeroom is not one of them: it is locked, and what is in there has been let alone.
## [what it is called, daylight that gets in, cover, how fast things grow, what falls down or washes in, what scurries, a bed, inside the house, a hollow nobody else gets into]
const PLACES: Array[Array] = [
	[&"ward", "the ward", 0.10, 0.9, 0.10, 0.010, 0.07, true, true, false],
	[&"upper_hall", "the upstairs hall", 0.45, 0.3, 0.14, 0.004, 0.04, false, true, false],
	[&"flat_hall", "the apartment's hall", 0.15, 0.6, 0.03, 0.006, 0.05, false, true, false],
	[&"flat_living", "the living room", 0.35, 0.7, 0.04, 0.020, 0.06, false, true, false],
	[&"flat_bed", "the bedroom", 0.30, 0.9, 0.03, 0.008, 0.06, true, true, false],
	[&"lobby", "the lobby", 0.55, 0.2, 0.20, 0.006, 0.04, false, true, false],
	[&"corridor", "the corridor", 0.20, 0.2, 0.16, 0.006, 0.07, false, true, false],
	[&"exam", "the doctor's room", 0.15, 0.6, 0.05, 0.008, 0.06, true, true, false],
	[&"kitchen", "the kitchen", 0.20, 0.5, 0.07, 0.045, 0.10, false, true, false],
	[&"stairs", "the stairs", 0.15, 0.3, 0.06, 0.004, 0.06, false, true, false],
	[&"roof", "under the roof", 0.12, 0.8, 0.05, 0.008, 0.16, false, true, true],
	[&"cellar", "the cellar", 0.00, 0.9, 0.12, 0.020, 0.16, false, true, true],
	[&"yard", "the yard", 1.00, 0.1, 0.30, 0.008, 0.06, false, false, false],
	[&"street", "the street", 1.00, 0.0, 0.18, 0.025, 0.05, false, false, false],
	[&"drain", "the drain", 0.00, 0.8, 0.08, 0.050, 0.18, false, false, false],
	[&"shop", "the shop", 0.40, 0.5, 0.05, 0.055, 0.08, false, false, false],
	[&"shop_back", "the room behind the shop", 0.05, 0.9, 0.03, 0.040, 0.10, true, false, false],
	[&"across", "the house opposite", 0.30, 0.6, 0.07, 0.025, 0.08, false, false, false],
	[&"across_up", "upstairs opposite", 0.30, 0.9, 0.05, 0.020, 0.07, true, false, false],
	[&"garage", "the garage", 0.10, 0.7, 0.05, 0.025, 0.12, false, false, false],
	[&"bus", "the bus", 0.60, 0.5, 0.10, 0.012, 0.05, false, false, false],
	[&"lot", "the waste ground", 1.00, 0.1, 0.34, 0.012, 0.10, false, false, false],
	[&"wash_house", "the wash house", 0.15, 0.7, 0.13, 0.010, 0.09, false, false, false],
]
## The ways between them, and how much the door in it takes (0: nothing in the way).
const WAYS: Array[Array] = [
	[&"ward", &"upper_hall", 0.0], [&"upper_hall", &"flat_hall", 0.0], [&"flat_hall", &"flat_living", 1.0], [&"flat_hall", &"flat_bed", 1.0],
	[&"upper_hall", &"stairs", 0.0], [&"upper_hall", &"roof", 0.0], [&"stairs", &"corridor", 0.0], [&"corridor", &"lobby", 0.0],
	[&"corridor", &"exam", 0.0], [&"corridor", &"kitchen", 1.0], [&"corridor", &"cellar", 0.0], [&"ward", &"roof", 0.0],
	[&"kitchen", &"cellar", 0.0], [&"lobby", &"yard", 1.2], [&"yard", &"street", 0.0], [&"yard", &"drain", 0.0], [&"yard", &"roof", 0.0],
	[&"street", &"drain", 0.0], [&"drain", &"cellar", 0.0], [&"street", &"shop", 0.8], [&"shop", &"shop_back", 1.4], [&"street", &"across", 1.0],
	[&"across", &"across_up", 0.0], [&"street", &"garage", 1.6], [&"street", &"bus", 0.0], [&"street", &"lot", 0.0], [&"lot", &"wash_house", 0.6],
	[&"lot", &"garage", 0.0], [&"wash_house", &"drain", 0.0], [&"across", &"lot", 0.0],
]


class Way extends RefCounted:
	var a := 0
	var b := 0
	var door := 0.0              # what it still takes to get through; 0 is open
	var was := 0.0               # and when it was whole
	var broken := 0              # how often it has been


class Place extends RefCounted:
	var id: StringName
	var named := ""
	var light := 0.0
	var cover := 0.0
	var bed := false
	var house := false           # inside the building the game is played in
	var hollow := false          # where nobody but them gets: under the roof, the cellar
	var loud := 0.0              # what has been going on there just now, 0 to 1
	var eaten := 0.0             # what has been found and eaten there since somebody last looked
	var grows := 0.0             # what there is of each now
	var left := 0.0
	var small := 0.0
	var grow_rate := 0.0
	var left_rate := 0.0
	var small_most := 0.0
	var ways: Array[Way] = []
	var who: Array[Being] = []


class Being extends RefCounted:
	## What is kept of it, by the names it has here (to_save, from_save).
	const KEPT: Array[StringName] = [&"id", &"line", &"called", &"age", &"at", &"home", &"food", &"flesh", &"rhythm", &"asleep", &"rest",
		&"arms", &"legs", &"jaw", &"hide", &"ears", &"eyes", &"nose", &"bulk", &"nerve", &"person", &"for_grows", &"for_left", &"for_small", &"for_others",
		&"ate_grows", &"ate_left", &"ate_small", &"ate_others", &"fear_light", &"fear_noise", &"fear_others", &"shuns", &"shuns_for", &"friend", &"foe",
		&"hurt_by", &"wounds", &"doors", &"dark", &"won", &"gave", &"young", &"said", &"kept_in"]

	var id := 0
	var line := 0                # whom it comes from
	var called := ""             # for the diary only: nobody in the game has a name
	var age := 0                 # turns
	var at := 0
	var home := 0                # where it sleeps
	var food := 1.0
	var flesh := 1.0             # 1 whole .. 0 dead
	var rhythm := 0.2            # 0 up at night .. 1 up by day
	var asleep := false
	var rest := 0                # turns before there can be another young one
	# How it is built, 0 to 1. Used, it grows; not used, it goes.
	var arms := 0.4
	var legs := 0.4
	var jaw := 0.3
	var hide := 0.2
	var ears := 0.4
	var eyes := 0.5
	var nose := 0.4
	var bulk := 0.4
	var nerve := 0.4
	var person := 0.5            # how much of it is still somebody: it knows handles, beds, and what sharing is
	# How well it lives on each thing, and how much of it it has had lately.
	var for_grows := 0.4
	var for_left := 0.4
	var for_small := 0.4
	var for_others := 0.2
	var ate_grows := 0.0
	var ate_left := 0.0
	var ate_small := 0.0
	var ate_others := 0.0
	var fear_light := 0.2
	var fear_noise := 0.2
	var fear_others := 0.2
	var shuns := -1              # a place it stays away from, and for how many turns yet
	var shuns_for := 0
	var friend := -1             # the one it has shared with, and the one it has most to fear from
	var foe := -1
	var hurt_by := NOTHING
	# What it has been through.
	var wounds := 0
	var doors := 0
	var dark := 0                # turns since it last saw light
	var won := 0
	var gave := 0
	var young := 0
	var said := 0                # which changes the diary has told already
	var kept_in := false         # the one the game has a body for: it stays in the house, and does not die (Hunter)
	var held := false            # its body is walking about right now: neighbours.gd says where it is, and it takes no turns
	var dead := false

	func might() -> float:
		return (0.3 + bulk + arms * 0.8 + jaw * 0.4 + nerve * 0.3) * (0.4 + 0.6 * flesh)


	## One turn: about three hours of its life.
	func turn(w: Life) -> void:
		var p := w.places[at]
		var rng := w.rng
		var lit := p.light * w.day
		age += 1
		if age % ROUNDS == 0:
			_nightly(w)
		asleep = food > 0.55 and (w.day > 0.5) != (rhythm > 0.5)
		# A body costs what it is made of, and half of that asleep.
		var cost := 0.014 + 0.026 * bulk + 0.007 * (arms + legs + hide) + 0.004 * (ears + eyes + nose)
		food -= cost * (0.5 if asleep else 1.0)
		if food <= 0.0:
			food = 0.0
			flesh -= 0.06
			hurt_by = HUNGER
			bulk *= 0.985
			if flesh <= 0.0:
				w.die(self, -1)
				return
		elif flesh < 1.0:
			flesh = minf(1.0, flesh + (0.05 if asleep else 0.015))
		if shuns_for > 0:
			shuns_for -= 1
			if shuns_for == 0:
				shuns = -1
		if rest > 0:
			rest -= 1
		if asleep:
			_sleep(w, p)
			return
		feel(lit)
		if flesh <= 0.0:
			w.die(self, -1)
			return
		if p.who.size() > 1 and rng.randf() < 0.55 and _meet(w, p):
			return
		if not _eat(w, p, lit) or rng.randf() < 0.12:
			_wander(w, p)


	## The same while its body is out there: it does what the game has it do, and neighbours.gd tells it what came of that.
	func pass_time(w: Life) -> void:
		age += 1
		food = maxf(0.3, food - 0.03)
		if age % ROUNDS == 0:
			_nightly(w)
		if not asleep:
			feel(w.places[at].light * w.day)


	## Awake for a turn in so much light. Eyes live on it: what is left of one opens again, but one that has closed up does not.
	func feel(lit: float) -> void:
		if lit > 0.12:
			if eyes > SHUT:
				eyes = minf(1.0, eyes + 0.12 * lit * eyes * (1.0 - eyes))
			ears *= 0.99
			dark = 0
			if fear_light > 0.65:      # it burns by now
				if lit > 0.5:
					flesh -= 0.02
					hurt_by = LIGHT
					hide += 0.004 * (1.0 - hide)
			else:
				fear_light *= 0.99
		else:
			eyes *= 0.991
			ears += 0.003 * (1.0 - ears)
			dark += 1
			fear_light += 0.002 * (1.0 - fear_light)


	## Home first, one door at a time. Too far, or a place it was hurt in: then here is home.
	func _sleep(w: Life, p: Place) -> void:
		if at != home:
			if shuns != home and w.apart(at, home) <= 3 and _through(w, w.way_to(at, home)):
				return
			if w.guest:      # not a night to move house
				return
			if not kept_in or w.nests.has(at):
				w.note(MOVED, self, home, at)
				home = at
			return
		person += (0.004 if p.bed else 0.0005) * (1.0 - person)
		# Whoever still knows what a door is for shuts it, and piles things against it.
		if person > HANDLES + 0.05:
			for way in p.ways:
				if way.was > 0.0 and way.door < way.was:
					if way.door <= 0.0:
						w.note(BLOCKED, self, -1, at, way.a if way.b == at else way.b)
					way.door = minf(way.was, way.door + 0.25 * person)
					return


	## What there is here, in the one way it lives best on. False when that is not worth staying for.
	func _eat(w: Life, p: Place, lit: float) -> bool:
		if food >= FULL:
			return true
		var senses := eyes * lit + ears * (1.0 - lit)
		var grows := minf(p.grows, 0.24) * for_grows
		var left := minf(p.left, 0.22) * for_left * (0.3 + 0.6 * maxf(arms, jaw) + 0.35 * nose)
		var small := minf(p.small, 0.24) * for_small * (0.3 + 0.8 * senses + 0.3 * legs)
		if grows >= left and grows >= small:
			if grows < 0.02:
				return false
			p.grows -= minf(p.grows, 0.24) * 0.8
			food += grows
			ate_grows += grows
			for_grows += 0.012 * (1.0 - for_grows)
			for_left *= 0.997
			for_small *= 0.997
			for_others *= 0.996
			jaw += 0.012 * (1.0 - jaw)
			return grows > 0.045
		if left >= small:
			if left < 0.02:
				return false
			p.left -= minf(p.left, 0.22) * 0.8
			food += left
			ate_left += left
			for_left += 0.012 * (1.0 - for_left)
			for_grows *= 0.997
			for_small *= 0.997
			arms += 0.03 * (1.0 - arms)
			nose += 0.02 * (1.0 - nose)
			p.eaten += left
			w.heard(at, self, RUMMAGES, 0.1)
			return left > 0.045
		if small < 0.02:
			return false
		p.small -= minf(p.small, 0.24) * 0.5
		food += small
		ate_small += small
		for_small += 0.012 * (1.0 - for_small)
		for_grows *= 0.997
		for_left *= 0.997
		legs += 0.02 * (1.0 - legs)
		if lit < 0.12:
			ears += 0.012 * (1.0 - ears)
		w.heard(at, self, POUNCES, 0.1)
		return small > 0.045


	## Somewhere else, the better of two ways it might go. A bang draws those who live on others and drives the rest off.
	func _wander(w: Life, p: Place) -> void:
		var rng := w.rng
		var n := p.ways.size()
		var best: Way = null
		var most := -INF
		for i in 2:
			var way := p.ways[rng.randi() % n]
			var to := way.a if way.b == at else way.b
			var q := w.places[to]
			if not w.open_to(self, q):
				continue
			var good := q.grows * for_grows + q.left * for_left + q.small * for_small - q.light * w.day * fear_light - q.who.size() * fear_others * 0.12 \
				- way.door * (0.05 if person > HANDLES else 0.25) + q.loud * ears * (for_others * 0.6 - fear_noise * 0.8) + rng.randf() * 0.12
			if to == shuns:
				good -= 1.0
			if good > most:
				most = good
				best = way
		if best != null:
			_through(w, best)


	## Through that door, or at it: for whoever has forgotten handles it has to give way, and that makes arms. False if it may not go there.
	func _through(w: Life, way: Way) -> bool:
		var to := way.a if way.b == at else way.b
		if not w.open_to(self, w.places[to]):
			return false
		if way.door > 0.0 and person <= HANDLES:
			way.door -= arms * (0.4 + bulk) * w.rng.randf_range(0.2, 0.9)
			arms += 0.07 * (1.0 - arms)
			w.heard(at, self, BREAKS, 0.6)
			if way.door > 0.0:
				return true
			way.door = 0.0
			way.broken += 1
			doors += 1
			hide += 0.01 * (1.0 - hide)
			w.note(BROKE, self, doors, to, at)
		legs += 0.01 * (1.0 - legs)
		w.put(self, to)
		w.heard(to, self, WALKS, 0.0)
		return true


	## Another one is here. True if that took the turn.
	func _meet(w: Life, p: Place) -> bool:
		var rng := w.rng
		var o := p.who[rng.randi() % p.who.size()]
		if o == self:
			return false
		var close := o.id == friend or o.line == line
		var mine := might()
		var theirs := o.might() * (0.55 if o.asleep else 1.0)
		var hunger := 1.0 - food / FULL
		var take := hunger * (0.35 + for_others) + nerve * 0.3 + (mine - theirs) * 0.45 - person * 0.5 - (0.6 if close else 0.0) + rng.randf() * 0.2
		var give := person * 0.55 + (0.4 if close else 0.0) + (0.5 - hunger) * 0.6 - fear_others * 0.35 - for_others * 0.3 + rng.randf() * 0.2
		var go := (theirs - mine) * 0.5 + fear_others * 0.45 + (0.6 if o.id == foe else 0.0) + 0.05 + rng.randf() * 0.2
		if o.held:      # its body is out there with somebody watching: nothing happens to it behind its back
			take = -1.0
			give = -1.0
		if go >= take and go >= give:
			leave(w)
			fear_others += 0.006 * (1.0 - fear_others)
			return true
		if take > give:
			_take(w, p, o, mine, theirs)
		else:
			_share(w, p, o)
		return true


	## Out of here, whichever way is open. False if there is none.
	func leave(w: Life) -> bool:
		var p := w.places[at]
		for i in 3:
			var way := p.ways[w.rng.randi() % p.ways.size()]
			var to := way.a if way.b == at else way.b
			if way.door > 0.0 and person <= HANDLES or not w.open_to(self, w.places[to]):
				continue
			legs += 0.01 * (1.0 - legs)
			w.heard(at, self, RUNS, 0.2)
			w.put(self, to)
			return true
		return false


	func _take(w: Life, p: Place, o: Being, mine: float, theirs: float) -> void:
		var rng := w.rng
		w.heard(at, self, FIGHTS, 0.8)
		if not o.asleep and rng.randf() < 0.35 + (o.legs - legs) * 0.7:      # it was quicker
			o.leave(w)
			o.fear_others += 0.02 * (1.0 - o.fear_others)
			o.foe = id
			o.legs += 0.02 * (1.0 - o.legs)
			nerve = maxf(0.0, nerve - 0.004)
			return
		if rng.randf() * (mine + theirs) < mine:
			var hurt := (0.18 + 0.4 * jaw + 0.2 * arms) * (1.0 - 0.65 * o.hide) * rng.randf_range(0.5, 1.2)
			var got := minf(o.food, 0.35) + hurt * (0.4 + o.bulk)
			o.food = maxf(0.0, o.food - 0.35)
			o.flesh -= hurt
			o._hurt(id, at)
			food = minf(FULL, food + got * (0.25 + 0.65 * for_others))
			ate_others += got
			for_others += 0.03 * (1.0 - for_others)
			for_grows *= 0.985
			for_left *= 0.992
			nerve = minf(1.0, nerve + 0.03)
			jaw += 0.04 * (1.0 - jaw)
			nose += 0.03 * (1.0 - nose)
			arms += 0.02 * (1.0 - arms)
			person *= 0.97
			won += 1
			if o.flesh <= 0.0:
				person *= 0.95
				w.die(o, id)
			else:
				w.note(TOOK, self, o.id, at)
				o.leave(w)
		else:
			flesh -= (0.1 + 0.3 * o.jaw) * (1.0 - 0.65 * hide) * rng.randf_range(0.4, 1.0)
			nerve = maxf(0.0, nerve - 0.05)
			_hurt(o.id, at)
			o.nerve = minf(1.0, o.nerve + 0.03)
			w.note(BEATEN_OFF, self, o.id, at)
			if flesh <= 0.0:
				w.die(self, o.id)
			else:
				leave(w)


	## What does not kill it leaves a scar, and a scar is thicker than skin.
	func _hurt(by: int, where: int) -> void:
		foe = by
		hurt_by = ANOTHER
		wounds += 1
		hide += 0.06 * (1.0 - hide)
		fear_others += 0.06 * (1.0 - fear_others)
		fear_noise += 0.05 * (1.0 - fear_noise)
		nerve = maxf(0.0, nerve - 0.02)
		shuns = where
		shuns_for = 20
		if friend == by:
			friend = -1


	func _share(w: Life, p: Place, o: Being) -> void:
		var more := food - o.food
		if more > 0.25:
			food -= more * 0.35
			o.food += more * 0.35
			gave += 1
			if gave == 1 or gave % 12 == 0:
				w.note(GAVE, self, o.id, at)
		friend = o.id
		o.friend = id
		person += 0.012 * (1.0 - person)
		o.person += 0.012 * (1.0 - o.person)
		fear_others *= 0.99
		o.fear_others *= 0.99
		# Never two of the same line: the rarer yours is, the more there are to choose from, and so none takes over the block.
		if food > 1.15 and o.food > 1.0 and rest == 0 and o.rest == 0 and o.line != line and not kept_in and not o.kept_in:
			w.another(self, o, p)


	## Once a night. What is not used goes, and what has gone far enough to be seen goes into the diary.
	func _nightly(w: Life) -> void:
		arms *= 0.96
		legs *= 0.95
		jaw *= 0.965
		nose *= 0.965
		hide *= 0.985
		nerve += (0.4 - nerve) * 0.01
		fear_others *= 0.985
		fear_noise *= 0.985
		person *= 0.988
		bulk = clampf(bulk + (0.009 if food > 1.3 else (-0.012 if food < 0.5 else -0.002)), 0.08, 1.0)
		ate_grows *= 0.86
		ate_left *= 0.86
		ate_small *= 0.86
		ate_others *= 0.86
		# Whoever can see and is not afraid of it comes out by day.
		if eyes > 0.45 and food > 1.0 and fear_light < 0.4:
			rhythm = minf(1.0, rhythm + 0.01)
		elif eyes < 0.1 or fear_light > 0.6:
			rhythm = maxf(0.0, rhythm - 0.01)
		if said != 511:
			_say(w)


	## The changes somebody who saw it would see. Each is told once.
	func _say(w: Life) -> void:
		var now := said
		if arms > 0.72: now |= 1
		if eyes < SHUT: now |= 2
		if ears > 0.75: now |= 4
		if hide > 0.75: now |= 8
		if bulk > 0.82: now |= 16
		if legs > 0.72: now |= 32
		if person < 0.10: now |= 64
		if person > 0.80: now |= 128
		if eyes > 0.85: now |= 256
		if now == said:
			return
		for bit in 9:
			if (now & ~said) & (1 << bit):
				w.note(CHANGED, self, bit + 16 * (doors if bit == 0 else (dark / ROUNDS if bit == 1 else 0)), at)
		said = now


	## What it lives on: 0 to 3, or 4 when it takes whatever comes.
	func lives_on() -> int:
		var all := ate_grows + ate_left + ate_small + ate_others
		var most := maxf(maxf(ate_grows, ate_left), maxf(ate_small, ate_others))
		if all <= 0.0 or most < all * 0.45:
			return 4
		return GROWS if most == ate_grows else (LEFT if most == ate_left else (SMALL if most == ate_small else OTHERS))


	## Everything about it that is a matter of build or bent, for telling two of them apart.
	func shape() -> PackedFloat32Array:
		return PackedFloat32Array([arms, legs, jaw, hide, ears, eyes, nose, bulk, nerve, person, for_grows, for_left, for_small, for_others, fear_light, fear_others, rhythm])


	func to_save() -> Array:
		var out := []
		for key in KEPT:
			out.append(get(key))
		return out


	func from_save(d: Array) -> void:
		for i in mini(d.size(), KEPT.size()):
			var had: Variant = get(KEPT[i])
			if typeof(d[i]) == typeof(had) and (not d[i] is float or is_finite(d[i])):
				set(KEPT[i], d[i])


var places: Array[Place] = []
var ways: Array[Way] = []
var beings: Array[Being] = []
var nests: Array[int] = []           # where the one with a body may sleep
var steps := 0                       # since the block began
var day := 1.0                       # daylight now, 0 to 1
var sky := -1.0                      # daylight there really is, while somebody is here to see it; -1: it goes round by itself
var guest := false                   # somebody is in the house
var born := 0                        # how many there have been in all
var died := 0
var rng := RandomNumberGenerator.new()
var keep_diary := true
var events: Array[Array] = []        # [night, what, who, number, place, more], for diary.gd
var names := {}                      # id -> what the diary calls it, also when it is gone
var noises: Array[Array] = []        # [place, being, which], this step's, for whoever is listening
var listening := false
var traces: Array[Array] = []        # [night, what, place, and from where, who, its size, arms, person], what somebody can still find in the rooms

var _called := {}                    # how many there have been of each such name
var _dead := false                   # somebody has to be taken off the list
var _index := {}                     # place name -> number
var _apart := PackedByteArray()      # how many ways it is from one to another
var _first := PackedByteArray()      # and which of its ways to take for that


func _init(chance: int = 1) -> void:
	rng.seed = hash(chance)
	for row in PLACES:
		var p := Place.new()
		p.id = row[0]
		p.named = row[1]
		p.light = row[2]
		p.cover = row[3]
		p.grow_rate = row[4]
		p.left_rate = row[5]
		p.small_most = float(row[6]) * 6.0
		p.bed = row[7]
		p.house = row[8]
		p.hollow = row[9]
		p.grows = p.grow_rate * 4.0
		p.left = p.left_rate * 30.0
		p.small = p.small_most * 0.7
		_index[p.id] = places.size()
		places.append(p)
	for row in WAYS:
		var way := Way.new()
		way.a = _index[row[0]]
		way.b = _index[row[1]]
		way.was = row[2]
		way.door = way.was
		ways.append(way)
		places[way.a].ways.append(way)
		places[way.b].ways.append(way)
	for id: StringName in [&"ward", &"flat_bed", &"flat_living"]:
		nests.append(_index[id])
	_measure()


## A block with `count` of them in it, no two built the same.
static func begin(chance: int, count: int = FIRST) -> Life:
	var w := new(chance)
	for i in count:
		var b := Being.new()
		for key: StringName in [&"arms", &"legs", &"jaw", &"ears", &"eyes", &"nose", &"bulk", &"nerve"]:
			b.set(key, clampf(w.rng.randfn(0.45, 0.17), 0.08, 0.95))
		b.person = w.rng.randf_range(0.15, 0.75)
		b.rhythm = w.rng.randf()
		b.hide = w.rng.randf_range(0.05, 0.4)
		b.fear_light = w.rng.randf_range(0.0, 0.6)
		b.for_grows = w.rng.randf_range(0.25, 0.7)
		b.for_left = w.rng.randf_range(0.25, 0.7)
		b.for_small = w.rng.randf_range(0.25, 0.7)
		b.for_others = w.rng.randf_range(0.05, 0.5)
		b.food = w.rng.randf_range(0.8, 1.6)
		b.age = w.rng.randi() % ROUNDS
		w.add(b, w.rng.randi() % w.places.size())
	return w


func add(b: Being, where: int, line: int = -1) -> Being:
	b.id = born
	born += 1
	b.line = b.id if line < 0 else line
	b.home = where
	b.at = where
	places[where].who.append(b)
	beings.append(b)
	if b.called == "":
		b.called = _name_for(b)
	names[b.id] = b.called
	return b


func place(id: StringName) -> int:
	return _index.get(id, -1)


func by_id(id: int) -> Being:
	for b in beings:
		if b.id == id:
			return b
	return null


func night() -> int:
	return steps / NIGHT


# ------------------------------------------------------------ time

func step() -> void:
	var part := steps % SHARE
	noises.clear()
	if part == 0:
		_round()
	var i := part
	var n := beings.size()      # whoever comes now waits for the next round
	while i < n:
		var b := beings[i]
		if not (b.dead or b.held):
			b.turn(self)
		i += SHARE
	i = part
	while i < places.size():
		_renew(places[i])
		i += SHARE
	steps += 1


func nights(count: int) -> void:
	for i in count * NIGHT:
		step()


## Eight to a day and a night.
func _round() -> void:
	day = sky if sky >= 0.0 else DAY[(steps / SHARE) % ROUNDS]
	if _dead:
		_dead = false
		var living: Array[Being] = []
		for b in beings:
			if not b.dead:
				living.append(b)
		beings = living


## Things grow, fall down, wash in, and breed, whoever eats them.
func _renew(p: Place) -> void:
	p.grows += p.grow_rate * (1.0 - p.grows / (p.grow_rate * 6.0 + 0.05)) * 0.9
	p.left = minf(p.left + p.left_rate * 1.7, 3.0)
	p.small += 0.002 + p.small * 0.3 * (1.0 - p.small / p.small_most)
	p.loud *= 0.4


# ------------------------------------------------------------ what they do to each other and the block

func put(b: Being, where: int) -> void:
	places[b.at].who.erase(b)
	b.at = where
	places[where].who.append(b)


func apart(a: int, b: int) -> int:
	return _apart[a * places.size() + b]


## The first way of the shortest from one place to another.
func way_to(from: int, to: int) -> Way:
	return places[from].ways[_first[from * places.size() + to]]


## May it go in there? The one with a body keeps to the rooms. The rooms are nobody else's while there is a guest.
func open_to(b: Being, p: Place) -> bool:
	if b.kept_in:
		return p.house and not p.hollow
	return not (guest and p.house and not p.hollow)


## Somebody has come in at the front door. Everybody but the one with a body gets out of the rooms, into the hollows and the street, and
## stays there until it is quiet again. The ones it frightened, for whoever wants to hear them go.
func clear_rooms() -> Array[Being]:
	guest = true
	var gone: Array[Being] = []
	var first := 0
	for b in beings:
		var p := places[b.at]
		if b.dead or b.held or open_to(b, p):
			continue
		var nearest := -1
		for i in places.size():
			if open_to(b, places[i]) and (nearest < 0 or apart(b.at, i) < apart(b.at, nearest)):
				nearest = i
		b.asleep = false
		b.fear_noise += 0.03 * (1.0 - b.fear_noise)
		b.legs += 0.02 * (1.0 - b.legs)
		if gone.is_empty():
			first = b.at
		put(b, nearest)
		gone.append(b)
	if not gone.is_empty():
		note(FLED_YOU, gone[0], gone.size() - 1, first)
	return gone


## `by` is -1 when nobody did it.
func die(b: Being, by: int) -> void:
	if b.kept_in:
		b.flesh = 0.12      # it lies still for a while; the game has a body for it, and that cannot be killed
		return
	b.dead = true
	_dead = true
	died += 1
	var p := places[b.at]
	p.left += 0.25 + b.bulk * 0.7
	p.who.erase(b)
	if by < 0:
		note(DIED, b, b.hurt_by, b.at)
	else:
		note(KILLED, by_id(by), b.id, b.at)


## Two who have shared, and have enough: in the morning there is one more, and it takes after both.
func another(a: Being, b: Being, p: Place) -> void:
	if beings.size() >= MOST:
		return
	var c := Being.new()
	for key: StringName in [&"arms", &"legs", &"jaw", &"hide", &"ears", &"eyes", &"nose", &"bulk", &"nerve", &"person", &"for_grows", &"for_left", &"for_small",
			&"for_others", &"fear_light", &"fear_noise", &"fear_others", &"rhythm"]:
		c.set(key, clampf(lerpf(a.get(key), b.get(key), rng.randf()) + rng.randfn(0.0, 0.07), 0.02, 0.98))
	c.bulk *= 0.7
	c.food = 0.9
	c.age = rng.randi() % ROUNDS
	c.rest = 24
	for one: Being in [a, b]:
		one.food -= 0.45
		one.rest = 30
		one.young += 1
	c.friend = a.id
	add(c, _index[p.id], a.line if rng.randf() < 0.5 else b.line)
	note(BORN, c, a.id, c.at, b.id)


# ------------------------------------------------------------ what is told of it

func note(what: int, who: Being, number: int, where: int, more: int = -1) -> void:
	if who == null:
		return
	if what in [BROKE, BLOCKED, TOOK, KILLED, BEATEN_OFF] and places[where].house and not places[where].hollow and not guest:
		traces.append([night(), what, where, more if what == BROKE or what == BLOCKED else -1, who.id, who.bulk, who.arms, who.person])
		if traces.size() > 40:
			traces.remove_at(0)
	if not keep_diary:
		return
	events.append([night(), what, who.id, number, where, more])
	if events.size() > HISTORY:
		events = events.slice(HISTORY / 4)


## Something somebody could hear, and everybody near does.
func heard(where: int, who: Being, which: int, loud: float) -> void:
	var p := places[where]
	p.loud = maxf(p.loud, loud)
	if listening:
		noises.append([where, who, which])


## What it is called in the diary: by what you would notice first, and where it comes from.
func _name_for(b: Being) -> String:
	var most := 0.12
	var word := ""
	for pair: Array in [[b.arms - 0.42, "long-armed "], [b.legs - 0.42, "quick "], [b.bulk - 0.42, "big "], [0.34 - b.bulk, "small "], [b.eyes - 0.5, "wide-eyed "],
			[0.2 - b.eyes, "blind "], [b.ears - 0.5, "sharp-eared "], [b.hide - 0.3, "thick-skinned "], [b.nerve - 0.5, "bold "], [0.25 - b.nerve, "shy "], [b.person - 0.62, "gentle "]]:
		if float(pair[0]) > most:
			most = pair[0]
			word = pair[1]
	var name := "%sone from %s" % [word, places[b.home].named]
	var count: int = _called.get(name, 0) + 1
	_called[name] = count
	const ORDER := ["", "", "second ", "third ", "fourth ", "fifth ", "sixth ", "seventh ", "eighth ", "ninth ", "tenth "]
	return "the " + (ORDER[count] if count < ORDER.size() else "%dth " % count) + name


func _measure() -> void:
	var n := places.size()
	_apart.resize(n * n)
	_apart.fill(255)
	_first.resize(n * n)
	for from in n:
		var edge: Array[int] = [from]
		_apart[from * n + from] = 0
		while not edge.is_empty():
			var here: int = edge.pop_front()
			for i in places[here].ways.size():
				var way := places[here].ways[i]
				var to := way.a if way.b == here else way.b
				if _apart[from * n + to] == 255:
					_apart[from * n + to] = _apart[from * n + here] + 1
					_first[from * n + to] = i if here == from else _first[from * n + here]
					edge.append(to)


# ------------------------------------------------------------ kept between visits (neighbours.gd writes it with SaveFile)

func to_save() -> Dictionary:
	var all := []
	for b in beings:
		if not b.dead:
			all.append(b.to_save())
	var there := []
	for p in places:
		there.append([p.grows, p.left, p.small, p.eaten, p.loud, p.who.map(func(b: Being) -> int: return b.id)])
	var between := []
	for way in ways:
		between.append([way.door, way.broken])
	return {"steps": steps, "born": born, "died": died, "dice": rng.state, "beings": all, "places": there, "ways": between, "traces": traces.duplicate(true), "called": _called.duplicate()}


## A block as it was left; null when that cannot be read.
static func from_save(d: Dictionary) -> Life:
	var all: Array = SaveFile.field(d, "beings", [])
	var there: Array = SaveFile.field(d, "places", [])
	var between: Array = SaveFile.field(d, "ways", [])
	if all.is_empty() or there.size() != PLACES.size() or between.size() != WAYS.size():
		return null
	var w := new()
	w.steps = SaveFile.field(d, "steps", 0)
	w.died = SaveFile.field(d, "died", 0)
	w.rng.state = SaveFile.field(d, "dice", w.rng.state)
	for i in there.size():
		if not there[i] is Array or (there[i] as Array).size() != 6:
			return null
		w.places[i].grows = there[i][0]
		w.places[i].left = there[i][1]
		w.places[i].small = there[i][2]
		w.places[i].eaten = there[i][3]
		w.places[i].loud = there[i][4]
	for i in between.size():
		w.ways[i].door = between[i][0]
		w.ways[i].broken = between[i][1]
	for one: Variant in all:
		var b := Being.new()
		if not one is Array or (one as Array).size() != Being.KEPT.size():
			return null
		b.from_save(one)
		b.at = clampi(b.at, 0, PLACES.size() - 1)
		b.home = clampi(b.home, 0, PLACES.size() - 1)
		w.places[b.at].who.append(b)
		w.beings.append(b)
		w.names[b.id] = b.called
	for i in there.size():
		var order: Array = there[i][5]
		w.places[i].who.sort_custom(func(a: Being, b: Being) -> bool: return order.find(a.id) < order.find(b.id))
	w.born = SaveFile.field(d, "born", w.beings.size())
	w._called = SaveFile.field(d, "called", {}).duplicate()
	for one: Variant in SaveFile.field(d, "traces", []):
		if one is Array and (one as Array).size() == 8:
			w.traces.append(one)
	w._round()
	return w
