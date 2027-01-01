class_name LifeDiary
extends RefCounted
## What happened on the block, in plain sentences, one line a thing, for us and for nobody else: the game never
## shows a word of it. life.gd only notes numbers; they become words here, when it is written down.
##
## Not every scuffle is told, but two who keep at it are.

const FILE := "life_diary.txt"
const LONGEST := 256 * 1024          # bytes; past this the older half goes

const SAY := {
	Life.KILLED: ["{a} killed {b} {in}.", "{a} went for {b} {in}, and {b} did not get up again.", "{In}, {a} was the end of {b}."],
	Life.TOOK: ["{a} took what {b} had, {in}.", "{b} was eating {in} when {a} came. {b} lost it, and some skin.", "{a} lay in wait for {b} {in}, and took what it had."],
	Life.BEATEN_OFF: ["{a} went for {b} {in} and got the worst of it.", "{b} would not give way {in}. {a} left bleeding."],
	Life.GAVE: ["{a} shared what it had with {b} {in}.", "{a} left half of its food for {b} {in}."],
	Life.MOVED: ["{a} does not go back to {b} any more. It sleeps {in} now.", "{a} moved from {b} to {p}."],
	Life.BROKE: ["{a} broke the door from {p} to {to}.", "The door between {p} and {to} gave way to {a}."],
	Life.BLOCKED: ["{a} shut what is left of the door from {p} to {to} and piled things against it.", "{a} dragged something heavy in front of the door between {p} and {to}."],
	Life.BORN: ["In the morning there was one more {in}: {a}. It takes after {b} and {c}.", "{b} and {c} are not alone {in} any more. {a} is with them."],
	Life.WOKE: ["{a} woke up."],
	Life.STUNNED: ["Something burst right beside {a} {in}. Its ears have not been the same since."],
	Life.FED_ON_YOU: ["{a} caught somebody {in} and kept what they carried."],
	Life.LET_GO: ["{a} had somebody by the wrist {in}. It took what was held out to it, and let go."],
	Life.FLED_YOU: ["Somebody came in at the front door. {a} was gone from {p} before they saw it, and {n} more with it."],
	Life.LOST_YOU: ["{a} lost whoever it was {in}.", "{a} stood {in} for a while and listened. Then it gave up."],
}
const DEATHS := {
	Life.HUNGER: "{a} starved {in}.",
	Life.LIGHT: "{a} was caught by the daylight {in}, and that was that.",
	Life.ANOTHER: "{a} died {in} of what had been done to it.",
}
const CHANGES: Array[String] = [
	"{a} has got thick arms from the doors.", "{a} has not seen light for {n} nights. Its eyes have closed up.", "{a} hears everything now.",
	"{a} has more scar than skin.", "{a} has grown heavy.", "{a} has grown long in the leg. It is hardly ever in one place.",
	"There is not much left in {a} of whoever it was.", "{a} keeps its bed in order and puts things back where they were.", "{a} has eyes as wide as saucers from sitting in the sun.",
]

## Not everything is a room to be in.
const AT := {&"roof": "under the roof", &"stairs": "on the stairs", &"lot": "on the waste ground", &"across_up": "upstairs opposite"}

var always := -1                    # the one of whom everything is told
var _told := {}                      # [what, a, b] -> how often it has happened


## The sentences for everything noted since the last time.
func tell(w: Life) -> PackedStringArray:
	var out: PackedStringArray = []
	var night := -1
	for e in w.events:
		var line := _one(w, e)
		if line == "":
			continue
		if int(e[0]) != night:
			night = e[0]
			out.append("Night %d." % (night + 1))
		out.append("  " + line)
	w.events.clear()
	return out


func _one(w: Life, e: Array) -> String:
	var what: int = e[1]
	var number: int = e[3]
	var says := ""
	var words := {"a": w.names.get(e[2], "one of them"), "b": w.names.get(number, "one of them"), "p": w.places[e[4]].named}
	words["in"] = AT.get(w.places[e[4]].id, "in " + w.places[e[4]].named)
	words["In"] = String(words["in"])[0].to_upper() + String(words["in"]).substr(1)
	match what:
		Life.DIED:
			says = DEATHS.get(number, DEATHS[Life.HUNGER])
		Life.CHANGED:
			says = CHANGES[number % 16]
			words["n"] = number / 16
			if number % 16 == 0 and number / 16 < 2:
				says = "{a} has got thick arms."
			elif number % 16 == 1 and number / 16 < 2:
				says = "{a} has lost the use of its eyes."
		_:
			var often := 1
			var known: bool = e[2] == always or number == always and what != Life.MOVED
			if what in [Life.TOOK, Life.BEATEN_OFF, Life.GAVE]:
				var key := [what, e[2], number]
				often = int(_told.get(key, 0)) + 1
				_told[key] = often
				if not often in [4, 12, 40] and not (often == 1 and (known or hash(key) % 5 == 0)):
					return ""
			elif what == Life.MOVED and not known and hash([e[2], number, e[0]]) % 5 != 0:
				return ""
			var ways: Array = SAY[what]
			says = ways[hash([e[0], e[2], number]) % ways.size()]
			if what == Life.MOVED:
				words["b"] = w.places[number].named
			elif what == Life.FLED_YOU:
				words["n"] = number
			elif what == Life.BLOCKED:
				words["to"] = w.places[e[5]].named
			elif what == Life.BROKE:
				words["to"] = words.p
				words["p"] = w.places[e[5]].named
				if number > 1:
					says += " It has broken %d doors by now." % number if number % 4 == 0 else ""
			elif what == Life.BORN:
				words["c"] = w.names.get(e[5], "another")
			if often > 1:
				says += " Not for the first time." if often < 10 else " It is always the same two."
	var parts := says.format(words).split(". ")
	for i in parts.size():
		parts[i] = parts[i][0].to_upper() + parts[i].substr(1)
	return ". ".join(parts)


## At the end of the file, which is kept short.
static func write(lines: PackedStringArray, folder: String) -> void:
	if lines.is_empty():
		return
	var path := folder.path_join(FILE)
	var old := FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""
	if old.length() > LONGEST:
		old = old.substr(old.find("\nNight ", old.length() / 2) + 1)
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return
	file.store_string(old + "\n".join(lines) + "\n")
	file.close()
