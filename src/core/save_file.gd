class_name SaveFile
extends RefCounted
## One saved run on the disk. This knows how to keep a file whole and how to tell
## a good one from a bad one; what is in it is SaveGame's business.
##
## A file is a mark, a version, a length, a SHA-256 of the contents, and the
## contents: one Dictionary of plain data (numbers, words, vectors), never an
## object or a script. Nothing is decoded before the mark, version, length and
## sum are right.
##
## Writing never touches the good copy. The new file is written whole next to it
## and read back; only then does the old one step aside (.bak) and the new one
## take its name. Killed at any point, one good copy is left.

const MARK := "AFTERWARD RUN  \n"           # 16 bytes
## Raise this when something saved changes its MEANING. A field added or dropped
## needs nothing: whoever reads it says what to do without it (see `field`).
const VERSION := 1
const HEAD := 16 + 4 + 4 + 32
const LARGEST := 4 * 1024 * 1024            # a real one is a few tens of kilobytes

const GOOD: StringName = &"good"
const MISSING: StringName = &"missing"
const DAMAGED: StringName = &"damaged"
const FOREIGN: StringName = &"foreign"      # not ours at all
const OLDER: StringName = &"older"
const NEWER: StringName = &"newer"          # from a later version of the game


static func write(data: Dictionary, path: String) -> Error:
	var body := var_to_bytes(data)
	var next := path + ".new"
	var file := FileAccess.open(next, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_buffer(MARK.to_ascii_buffer())
	file.store_32(VERSION)
	file.store_32(body.size())
	file.store_buffer(_sum(body))
	file.store_buffer(body)
	file.flush()
	file.close()
	# A full disk may take the file and keep half of it.
	if inspect(next).verdict != GOOD:
		DirAccess.remove_absolute(next)
		return ERR_FILE_CANT_WRITE
	if FileAccess.file_exists(path):
		DirAccess.rename_absolute(path, path + ".bak")
	return DirAccess.rename_absolute(next, path)


## The newest good copy, or nothing. What is not good is renamed, so it is never
## tried again and can still be looked at.
static func read(path: String) -> Dictionary:
	# Whole but not yet renamed: the game was stopped between the two, and this
	# is the newest there is. Half written: it never counted.
	var next := path + ".new"
	var found := inspect(next)
	if found.verdict == GOOD:
		return found.data
	if found.verdict != MISSING:
		DirAccess.remove_absolute(next)
	for copy: String in [path, path + ".bak"]:
		found = inspect(copy)
		if found.verdict == GOOD:
			return found.data
		if found.verdict != MISSING:
			set_aside(copy, found.verdict)
	return {}


static func set_aside(path: String, why: StringName) -> void:
	push_warning("Saved run %s is %s: set aside" % [path.get_file(), why])
	if DirAccess.rename_absolute(path, "%s.%s" % [path, why]) != OK:
		DirAccess.remove_absolute(path)


## The newest copy reads well and still stops the game: take the one before it.
static func distrust(path: String) -> void:
	for copy: String in [path + ".new", path, path + ".bak"]:
		if FileAccess.file_exists(copy):
			set_aside(copy, DAMAGED)
			return


## Every copy the game would take up again. What was set aside stays.
static func erase(path: String) -> void:
	for copy: String in [path, path + ".new", path + ".bak"]:
		if FileAccess.file_exists(copy):
			DirAccess.remove_absolute(copy)


## Look at one file without changing anything: { verdict, data }.
static func inspect(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return _found(MISSING)
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return _found(DAMAGED)
	var length := file.get_length()
	var head := file.get_buffer(MARK.length())
	var mark := MARK.to_ascii_buffer()
	if head != mark:
		# The start of our own mark and then nothing is ours, cut short.
		return _found(DAMAGED if head == mark.slice(0, head.size()) else FOREIGN)
	if length < HEAD or length > LARGEST:
		return _found(DAMAGED)
	var version := file.get_32()
	if version != VERSION:
		return _found(NEWER if version > VERSION else OLDER)
	var size := file.get_32()
	var sum := file.get_buffer(32)
	if length != HEAD + size:
		return _found(DAMAGED)
	var body := file.get_buffer(size)
	if body.size() != size or _sum(body) != sum:
		return _found(DAMAGED)
	var data: Variant = bytes_to_var(body)      # never the version that allows objects
	if not data is Dictionary or not is_plain(data):
		return _found(FOREIGN)
	return _found(GOOD, data)


static func _found(verdict: StringName, data: Dictionary = {}) -> Dictionary:
	return {"verdict": verdict, "data": data}


static func _sum(body: PackedByteArray) -> PackedByteArray:
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_SHA256)
	if not body.is_empty():
		sum.update(body)
	return sum.finish()


## Nothing in it but numbers, words, places, and lists of those.
static func is_plain(value: Variant, depth: int = 0) -> bool:
	match typeof(value):
		TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING, TYPE_STRING_NAME, TYPE_VECTOR3, TYPE_TRANSFORM3D:
			return true
		TYPE_ARRAY:
			return depth < 8 and (value as Array).all(func(v: Variant) -> bool: return is_plain(v, depth + 1))
		TYPE_DICTIONARY:
			var d := value as Dictionary
			return depth < 8 and d.keys().all(func(k: Variant) -> bool: return is_plain(k, depth + 1) and is_plain(d[k], depth + 1))
	return false


## One value out of a save. Whatever is missing, of another kind, or not a real
## number is `otherwise`: a save can be short of something, never wrong about it.
static func field(d: Dictionary, key: String, otherwise: Variant) -> Variant:
	var value: Variant = d.get(key)
	match typeof(otherwise):
		TYPE_FLOAT:
			return float(value) if (value is float or value is int) and is_finite(value) else otherwise
		TYPE_STRING_NAME:
			return StringName(value) if value is String or value is StringName else otherwise
		TYPE_VECTOR3:
			return value if value is Vector3 and (value as Vector3).is_finite() else otherwise
		TYPE_TRANSFORM3D:
			return value if value is Transform3D and (value as Transform3D).is_finite() and absf((value as Transform3D).basis.determinant()) > 0.001 else otherwise
	return value if typeof(value) == typeof(otherwise) else otherwise
