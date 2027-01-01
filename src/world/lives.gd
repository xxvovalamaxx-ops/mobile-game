class_name Lives
extends RefCounted
## The people who lived in the house: twenty of them, written by hand, and the family that was there before them.
##
## A person comes first and the furniture follows. Who they were decides what hangs in the hall, what stands on the
## table, what is in the drawers, and what was half done on the evening everything stopped. Nobody wrote it down for a
## visitor, so nothing in the rooms explains it. The words `who` to `hid` below are for whoever builds the rooms; the
## player never reads them. All names are invented.
##
## Every new run throws a die (`begin`): one of the twenty, or the family (dress_flat_living.gd, dress_flat_bed.gd),
## whose rooms are then left exactly as they are. It is kept with the run. src/world/lived_in.gd puts the things there.

## The flats somebody can walk into. There is one so far.
const FLATS: Array[StringName] = [&"2A"]

## `list`    what is stuck on the fridge, in their own hand
## `tint`    of a coat or a shoe: see TINTS in lived_in.gd
## `people`  how many eat here, `books` how many rows of them, `bare` what the usual household lacks
## `gone`    whose clothes are not in the wardrobe
## `things`  [where, what, x, z, turned, {more}]: x to the right and z towards you as you stand before it (PLACES in lived_in.gd)
## `near`    the neighbour this life touches, and what of it can be seen. One life in five has one.
const LIVES: Array[Dictionary] = [
	{
		"id": &"pryce", "name": "Walter Pryce, 74", "bell": "W. PRYCE",
		"who": "Alone since his sister died. Slow on the stairs, quick with his fingers.",
		"work": "Looked after the station clocks for forty-one years.",
		"loved": "Anything that ticks. He could not pass one that had stopped.",
		"evening": "A clock from the hallway of some school lay on its back on the table, its supper-time forgotten beside it.",
		"habit": "Wound every one of them himself, each evening. After that evening they ran down one by one.",
		"hid": "A locket, under the batteries by his bed. Nobody had ever asked.",
		"people": 1, "books": 1, "gone": "hers",
		"list": "batteries, the big ones\nlamp oil\nsoup\n\nTues. - the school. Bring the SMALL screwdriver",
		"things": [
			["table", "chair", 0.02, 0.80, 3.0], ["table", "wall_clock", 0.0, 0.06, 0.2, {"lie": "back", "at": 6.1}], ["table", "glasses", 0.27, 0.22, 0.4], ["table", "torch", -0.33, -0.24, 0.5],
			["table", "battery", 0.24, -0.02, 0.0], ["table", "battery", 0.31, 0.04, 0.0], ["table", "supper_plate", 0.44, -0.22, 0.3], ["table", "cup", -0.46, 0.18, 0.9], ["table", "knife", -0.22, 0.20, 0.3],
			["living_west", "wall_clock", -0.78, 1.78, 0.0, {"at": 2.4}], ["living_west", "wall_clock", -0.36, 1.52, 0.0, {"at": 9.7}], ["living_west", "wall_clock", 0.06, 1.80, 0.0, {"at": 4.9}],
			["dresser", "alarm_clock", -0.50, 0.02, 0.1], ["dresser", "alarm_clock", -0.36, 0.05, -0.1], ["dresser", "alarm_clock", -0.22, 0.01, 0.05], ["dresser", "alarm_clock", -0.09, 0.04, 0.15], ["side", "radio", -0.01, 0.0, 0.2],
			["books_mid_2", "alarm_clock", 0.10, 0.04, 0.1], ["books_mid_2", "photo_mid:wedding", 0.30, 0.05, -0.1],
			["low", "wall_clock", 0.25, 0.0, 0.7, {"lie": "back", "at": 11.2}], ["low", "book", -0.25, 0.05, 1.1], ["low", "tumbler", -0.42, -0.12, 0.0],
			["hook_l", "coat_man", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["mat", "boots", 0.22, 0.0, 0.0], ["mat", "shoes", -0.10, 0.0, 0.0, {"tint": "black"}],
			["chest", "house_keys", 0.16, 0.05, 0.5], ["chest", "alarm_clock", -0.14, -0.05, 0.2], ["in_hall", "torch_battery", 0.10, -0.12, 0.3], ["in_hall", "battery", -0.12, -0.10, 0.0],
			["night", "alarm_clock", -0.08, -0.08, 0.1], ["night", "tumbler", 0.10, -0.05, 0.0], ["in_night", "torch_battery", -0.06, -0.08, 0.2], ["in_night", "silver_locket", 0.07, -0.16, 0.9],
			["sewing", "music_box", 0.05, 0.0, 0.1], ["sewing", "glasses", -0.22, 0.12, 0.5], ["commode", "wall_clock", -0.20, 0.0, 0.1, {"lie": "back", "at": 7.4}], ["commode", "book", 0.28, 0.02, 1.4],
			["bedroom", "slippers", 12.42, 1.95, 1.4], ["cot", "ironing", 0.35, 0.0, 0.1], ["cot", "hat_box", -0.15, 0.02, 0.0]],
	},
	{
		"id": &"quintero", "name": "Dolores Quintero, 61", "bell": "D. QUINTERO",
		"who": "Alone, never lonely. Half the street had stood on her stool with their arms out.",
		"work": "Altered clothes at home. Hems, sleeves, other people's weddings.",
		"loved": "Boleros. The radio stood where she could reach it with pins in her mouth.",
		"evening": "A red coat lay open on the table, one sleeve still to do, the jar of buttons beside it.",
		"habit": "Other people's clothes in piles, one pile to a person, and never two on the same seat.",
		"hid": "Letters with a ribbon round them, on top of the wardrobe behind the hats.",
		"people": 1, "books": 0, "gone": "his",
		"list": "thread - black, white, that green\nneedles\ncoffee\n\nMrs. H: sleeves up 2\nMr. O: FRIDAY",
		"things": [
			["table", "chair", 0.05, 0.78, 3.3], ["table", "coat_woman", 0.0, -0.03, -1.55, {"lie": "back"}], ["table", "buttons", -0.33, 0.325, 0.0], ["table", "glasses", 0.10, 0.32, 0.3], ["table", "cup", 0.52, 0.31, 0.5],
			["living", "horse", 14.50, 8.60, 0.09], ["sill_e", "radio", 0.35, 0.0, 0.05], ["dresser", "buttons", 0.12, 0.02, 0.0],
			["sofa", "ironing", 0.25, 0.10, 0.1], ["sofa", "ironing", 0.66, 0.10, -0.15], ["tv", "ironing", -0.14, 0.0, 0.1], ["tv", "hat_box", 0.24, 0.0, 0.0], ["side", "ironing", 0.0, 0.0, 0.3],
			["low", "ironing", -0.28, 0.0, 1.5], ["low", "comb", 0.10, 0.1, 0.4], ["low", "cup", 0.32, -0.08, 1.2],
			["hook_l", "coat_man", 0, 0, 0], ["hook_r", "coat_man", 0, 0, 0, {"tint": "navy"}], ["mat", "shoes", 0.30, 0.0, 0.05], ["mat", "shoes", 0.0, 0.0, 0.0, {"tint": "brown"}],
			["chest", "house_keys", 0.17, 0.06, 0.2], ["chest", "bowl_of_keys", -0.12, -0.04, 0.6], ["in_hall", "candles", 0.12, -0.10, 1.35],
			["cot", "ironing", -0.18, 0.0, 0.05], ["cot", "ironing", 0.18, 0.0, -0.1], ["cot", "ironing", 0.54, 0.0, 0.1], ["bedroom", "stool", 14.72, -0.30, 0.3], ["sewing", "lamp", -0.18, -0.05, 0.4], ["sewing", "buttons", 0.08, 0.06, 0.0], ["sewing", "glasses", 0.22, 0.12, 0.5],
			["wardrobe_top", "hat_box", -0.30, 0.02, 0.4], ["wardrobe_top", "hat_box", 0.08, 0.05, 0.0], ["wardrobe_top", "letters", 0.42, -0.08, 0.3],
			["dressing", "hairbrush", -0.20, 0.02, 0.3], ["dressing", "scent", 0.10, -0.02, 0.2], ["dressing", "powder", 0.28, 0.0, 0.0], ["in_wide", "silver_locket", 0.06, -0.14, 0.6], ["night", "alarm_clock", 0.0, -0.06, 0.1], ["commode", "ironing", 0.10, 0.0, 1.5], ["commode", "photo_big:family", -0.28, -0.05, 0.2]],
	},
	{
		"id": &"haddad", "name": "Nadia Haddad, 34", "bell": "HADDAD",
		"who": "Alone. Slept while the house was loud and left when it went to bed.",
		"work": "Night nurse.",
		"loved": "The sea, two hours away by train. She brought it home in jars.",
		"evening": "Breakfast at the hour of supper. One white shoe on the mat, the other where she had sat down to tie it.",
		"habit": "Three alarm clocks, none within reach of the bed.",
		"hid": "Two sealed tins that belonged to the hospital, behind the hat box in the wardrobe.",
		"people": 1, "books": 1, "gone": "his",
		"list": "MILK\nbread\neggs if they have any\nblackout cloth for the bedroom !!\nstamps",
		"things": [
			["table", "chair", 0.25, 0.84, 2.7], ["table", "soup_bowl", 0.22, 0.20, 0.0], ["table", "cup", 0.02, 0.26, 0.6], ["table", "plate", 0.50, 0.18, 0.0], ["table", "jar_amber", 0.30, -0.10, 0.0], ["table", "open_book", -0.30, 0.02, 3.2],
			["living", "shoe_r", 14.40, 12.62, 2.2, {"tint": "white"}], ["mat", "shoe_l", 0.33, 0.0, 0.05, {"tint": "white"}], ["mat", "shoes", 0.0, 0.0, 0.0, {"tint": "brown"}], ["mat", "slippers", -0.28, 0.0, 0.1],
			["sofa", "coat_woman", 0.10, 0.06, -1.55, {"lie": "back"}], ["hook_m", "scarf", 0, 0, 0],
			["chest", "first_aid", -0.13, -0.02, 0.1], ["chest", "water_bottle", 0.06, -0.09, 0.0], ["chest", "house_keys", 0.18, 0.09, 0.5], ["in_hall", "bandage", 0.12, -0.12, 0.0], ["in_hall", "bandage", -0.10, -0.12, 0.8],
			["night", "tumbler", 0.08, -0.06, 0.0], ["night", "book", -0.08, 0.03, 0.2], ["commode", "alarm_clock", -0.30, 0.06, 0.1], ["dressing", "alarm_clock", 0.36, 0.0, 0.2], ["sewing", "alarm_clock", 0.0, 0.05, -0.2],
			["board", "shells", -0.35, 0.0, 0.0], ["board", "shells", -0.05, 0.0, 1.0], ["sill_e", "shells", 0.10, 0.0, 0.5], ["low", "shells", 0.30, 0.05, 0.0], ["low", "cup", -0.10, -0.08, 0.2],
			["wardrobe", "hat_box", 0.20, 0.0, 0.0], ["wardrobe", "tin_antibiotics", -0.10, -0.08, 0.2], ["wardrobe", "tin_antibiotics", -0.10, 0.07, 0.1],
			["in_commode_2", "bandage", -0.25, -0.15, 0.0], ["in_commode_2", "antiseptic", 0.02, -0.16, 0.0], ["dressing", "hairbrush", -0.15, 0.03, 0.4], ["dressing", "comb", 0.08, 0.03, 0.2], ["cot", "ironing", 0.25, 0.0, 0.1],
			["stove", "kettle", 0.10, 0.02, 0.6], ["dresser", "photo_mid:family", 0.25, -0.05, -0.2], ["dresser", "first_aid", -0.30, 0.0, 0.1]],
	},
	{
		"id": &"kowalczyk", "name": "Ignatius Kowalczyk, 58", "bell": "SUPER",
		"who": "Everybody called him Iggy and nobody asked how he was.",
		"work": "The super. Boiler, bulbs, mice, other people's locks.",
		"loved": "A ball game on the radio with the sound turned low.",
		"evening": "Ate standing at the counter, the tools still out on the table, and a neighbour's key laid where he would see it.",
		"habit": "A tag on every key.",
		"hid": "Three bottles behind the books. He had promised.",
		"near": {"who": &"vance", "by": "the key to a neighbour's flat, with the name on its tag"},
		"people": 1, "books": 1, "gone": "hers",
		"list": "sink, 3rd floor\nstair bulb\nmouse, ground floor (AGAIN)\nwashers, half inch\n\ncall about the boiler",
		"things": [
			["counter", "supper_plate", 0.05, 0.08, 0.0], ["counter", "fork", 0.23, 0.08, 0.1], ["counter", "knife", -0.13, 0.08, -0.2], ["counter", "radio", 0.02, -0.16, 0.0], ["counter", "tumbler", 0.38, -0.02, 0.0],
			["table", "chair", 0.0, -0.68, 0.0], ["table", "crate", -0.17, -0.12, 0.06], ["table", "oil_tin", 0.36, -0.20, 0.4], ["table", "torch", 0.10, 0.27, 0.2], ["table", "rope", 0.42, 0.13, 0.4], ["table", "tape", -0.12, 0.27, 0.0], ["table", "clipboard", -0.42, 0.26, 1.50],
			["hall", "bucket", 13.10, 5.25, 0.3], ["hall", "extinguisher", 10.62, 5.62, 1.4], ["hall", "tyre", 10.66, 7.56, 0.05, {"lie": "side", "y": -0.005}], ["living", "bucket", 9.55, 8.55, 0.7], ["living", "metal_stool", 9.50, 9.10, 0.2], ["living", "sack", 12.55, 9.02, 0.6],
			["chest", "house_keys", -0.16, 0.05, 0.4, {"tag": "near"}], ["chest", "house_keys", 0.02, -0.08, 0.1, {"tag": "BOILER"}], ["chest", "house_keys", 0.17, 0.05, -0.3, {"tag": "ROOF"}],
			["in_hall", "battery", -0.14, -0.10, 0.0], ["in_hall", "torch_battery", 0.0, -0.14, 0.2], ["in_hall", "candles", 0.17, -0.12, 1.4], ["hook_l", "coat_man", 0, 0, 0, {"tint": "brown"}], ["mat", "boots", 0.28, 0.0, 0.1], ["mat", "boots", -0.02, 0.0, -0.05, {"tint": "brown"}],
			["books_mid_1", "bottle", -0.26, -0.090, 0.0], ["books_mid_1", "bottle", -0.12, -0.090, 1.0], ["books_mid_1", "bottle", 0.02, -0.090, 2.0], ["books_mid_1", "row_a", -0.24, 0.052, 0.0], ["books_mid_1", "row_c", 0.06, 0.052, 0.0],
			["low", "tumbler", 0.20, 0.06, 0.0], ["low", "papers", -0.28, 0.0, 0.1], ["night", "alarm_clock", 0.0, -0.05, 0.2], ["in_night", "torch_battery", 0.04, -0.12, 0.2], ["commode", "lamp_oil", 0.25, 0.0, 0.1], ["commode", "papers", -0.22, 0.0, 0.1],
			["cot", "carton_low", 0.12, 0.0, 0.1], ["bedroom", "boots", 12.45, 3.35, 1.7], ["cup_low_r", "cleaner", 0.20, 0.0, 0.0], ["cup_low_r", "bleach", 0.35, 0.0, 0.4]],
	},
	{
		"id": &"baptiste", "name": "Marguerite Baptiste, 67", "bell": "M. BAPTISTE",
		"who": "Alone, with nine hundred children, all of them grown by now.",
		"work": "Teacher. Should have stopped two years before and did not.",
		"loved": "Her classes. One photograph for every year, and she knew the names.",
		"evening": "Marking. A tall pile not done, a short one done, her glasses on the sheet between them.",
		"habit": "Sat on a school chair at home as well. She said it kept her honest.",
		"hid": "A tin of coffee behind the novels. The doctor had said no.",
		"people": 1, "books": 3, "gone": "his",
		"list": "red pencils\nchalk (the school has none)\nprunes\n\nparents Thurs. 6:30 - wear the blue",
		"things": [
			["table", "school_chair", 0.05, 0.82, 3.1], ["table", "papers", -0.36, 0.03, 0.1], ["table", "papers", -0.36, 0.02, 0.0, {"y": 0.146}], ["table", "clipboard", 0.05, 0.12, 0.1], ["table", "glasses", 0.05, 0.12, 0.4, {"y": 0.045}], ["table", "papers", 0.42, 0.0, -0.1], ["table", "cup", 0.24, -0.20, 0.7], ["table", "lamp", 0.0, -0.24, 0.0],
			["books_high_1", "photo_big:children", 0.10, 0.05, 0.1], ["books_high_1", "photo_big:children", 0.32, 0.05, -0.1], ["books_mid_1", "photo_big:children", -0.34, 0.05, 0.1], ["books_mid_1", "photo_mid:children", -0.10, 0.05, 0.0], ["books_mid_1", "photo_big:children", 0.14, 0.05, -0.1],
			["books_mid_2", "photo_big:children", -0.32, 0.05, 0.1], ["books_mid_2", "photo_mid:children", -0.08, 0.05, -0.1], ["books_mid_2", "photo_big:children", 0.16, 0.05, 0.0], ["books_low_2", "coffee", 0.30, -0.075, 0.4],
			["dresser", "photo_big:children", -0.40, -0.04, 0.2], ["dresser", "photo_mid:children", -0.16, -0.04, 0.0], ["side", "radio", -0.01, 0.0, -0.1], ["low", "open_book", 0.20, 0.02, 0.3], ["low", "cup", -0.12, -0.12, 0.1], ["low", "stack_a", -0.36, 0.05, 0.2],
			["living", "slippers", 11.72, 11.55, -0.5], ["sofa", "cushion", 0.60, 0.0, 0.2, {"lie": "lean"}], ["hook_l", "coat_woman", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["mat", "shoes", 0.26, 0.0, 0.0, {"tint": "brown"}],
			["chest", "clipboard", -0.12, 0.0, 0.1], ["chest", "house_keys", 0.17, 0.08, 0.5], ["in_hall", "candles", 0.14, -0.12, 1.4], ["hall", "box_open", 13.05, 5.12, 0.1],
			["night", "book", 0.05, 0.0, 0.2], ["night", "glasses", -0.10, 0.07, 0.3], ["night", "alarm_clock", 0.13, -0.15, 0.0], ["cot", "papers", 0.05, 0.0, 0.1], ["cot", "stack_b", 0.45, 0.0, 0.3], ["dressing", "hairbrush", 0.0, 0.03, 0.4], ["dressing", "jewel_box", 0.36, 0.0, 0.2], ["dressing", "photo_small:house", -0.32, 0.0, 0.2],
			["commode", "stack_a", -0.25, 0.0, 0.1], ["commode", "photo_big:children", 0.15, -0.05, 0.1]],
	},
	{
		"id": &"seo", "name": "Howard Seo, 45", "bell": "H. SEO",
		"who": "Alone. Fed two hundred people a night and himself last.",
		"work": "Line cook.",
		"loved": "A lake upstate where he once caught nothing for four days.",
		"evening": "His mother's soup on the stove, one bowl out, everything for it cut and lined up.",
		"habit": "Knives side by side, edges away from him. Tins with their names to the front.",
		"hid": "A cut that was not healing. The bandage and the brown bottle are by his bed, not in the kitchen.",
		"people": 1, "books": 0, "gone": "hers",
		"list": "bones (ask Luis)\nginger\nstar anise\nsalt\n\nNO MORE JARS",
		"things": [
			["stove", "pot", 0.13, -0.07, 0.6], ["stove", "kettle", -0.14, 0.10, 0.2], ["counter", "good_knife", -0.10, 0.10, 0.0], ["counter", "good_knife", -0.02, 0.10, 0.0], ["counter", "soup_bowl", 0.36, 0.10, 0.0], ["counter", "jar_dark", 0.12, -0.12, 0.0], ["counter", "jar_green", 0.24, -0.12, 0.6], ["counter", "salt", 0.38, -0.14, 0.0], ["counter", "jar_amber", -0.02, -0.14, 0.0],
			["shelf", "jar_amber", -0.42, 0.0, 0.0], ["shelf", "jar_amber", -0.305, 0.0, 0.4], ["shelf", "jar_dark", -0.175, 0.0, 0.9], ["shelf", "tea", -0.05, 0.0, 0.0], ["shelf", "sugar", 0.08, 0.0, 0.0], ["shelf", "jar_green", 0.21, 0.0, 0.0], ["shelf", "jar_dark", 0.32, 0.0, 0.2],
			["table", "can_beans", -0.45, -0.18, 0.0], ["table", "can_beans", -0.33, -0.18, 0.0], ["table", "can_beans", -0.21, -0.18, 0.0], ["table", "can_beans", -0.45, -0.05, 0.0], ["table", "can_beans", -0.33, -0.05, 0.0], ["table", "jar_peaches", 0.05, -0.18, 0.0], ["table", "jar_peaches", 0.18, -0.18, 0.0], ["table", "jar_dark", 0.31, -0.18, 0.0], ["table", "jar_dark", 0.43, -0.18, 0.0], ["table", "crate", 0.135, 0.165, 0.02],
			["living", "chair", 12.35, 12.05, 0.3], ["low", "road_map", 0.10, 0.0, 0.2], ["low", "tumbler", -0.30, 0.05, 0.0], ["tv", "tv", 0.02, 0.0, 0.2], ["sofa", "cushion", 0.55, 0.0, 0.16, {"lie": "lean"}],
			["hook_l", "coat_man", 0, 0, 0], ["mat", "boots", 0.25, 0.0, 0.0, {"tint": "black"}], ["mat", "slippers", -0.10, 0.0, 0.0], ["chest", "house_keys", 0.14, 0.05, 0.6], ["chest", "sunglasses", -0.12, 0.05, 0.2], ["hall", "bucket", 13.05, 5.10, 0.2], ["hall", "rope", 13.45, 5.05, 0.4],
			["in_night", "bandage", -0.08, -0.12, 0.0], ["in_night", "antiseptic", 0.07, -0.12, 0.0], ["night", "alarm_clock", 0.05, -0.06, 0.1], ["night", "bandage", -0.09, 0.05, 0.5], ["commode", "photo_mid:family", 0.05, -0.04, 0.1], ["cot", "ironing", 0.30, 0.0, 0.0], ["cot", "road_map", -0.12, 0.0, 0.3], ["cup_low_l", "jar_peaches", -0.40, 0.0, 0.0], ["cup_low_l", "jar_peaches", -0.28, 0.0, 0.0]],
	},
	{
		"id": &"raman", "name": "Priya Raman, 29", "bell": "RAMAN",
		"who": "Alone, up all night by choice.",
		"work": "Repaired radios for a living and listened to them for love.",
		"loved": "Far stations. The further, the better, whatever they were saying.",
		"evening": "One set opened on the table, its insides out, waiting for two in the morning and a clear sky.",
		"habit": "Left a cup wherever she had been thinking.",
		"hid": "A map with one road drawn over in red, under the sofa cushion. She had not told anybody she was going.",
		"people": 1, "books": 2, "gone": "his",
		"list": "D cells x 8\nfuses\nsolder\nrice\n\nTHURS. 2 A.M. - clear sky - DO NOT SLEEP",
		"things": [
			["table", "chair_worn", -0.10, 0.80, 2.9], ["table", "radio", -0.12, 0.05, 0.1, {"lie": "back"}], ["table", "battery", 0.22, 0.10, 0.0], ["table", "battery", 0.29, 0.06, 0.0], ["table", "battery", 0.24, 0.18, 0.0], ["table", "torch", 0.40, -0.08, 0.7], ["table", "clipboard", -0.46, 0.12, 0.2], ["table", "cup", 0.46, 0.22, 0.2], ["table", "cup", -0.46, -0.22, 1.9], ["table", "knife", 0.16, 0.27, 0.4], ["table", "lamp", 0.10, -0.24, 0.0],
			["sill_e", "radio", -0.02, 0.0, 0.1], ["board", "radio", 0.10, 0.0, -0.1], ["low", "radio", 0.25, 0.0, -0.2], ["low", "cup", -0.10, 0.10, 0.6], ["low", "cup", -0.23, -0.12, 2.0], ["low", "papers", -0.40, 0.12, 1.6], ["tv", "radio", -0.07, 0.0, 0.0], ["tv", "battery", 0.24, 0.05, 0.0], ["tv", "battery", 0.32, 0.05, 0.0],
			["sofa", "road_map", 0.56, 0.0, 0.1], ["sofa", "cushion", 0.56, 0.022, 0.1, {"y": 0.009}], ["sill_e", "cup", -0.40, 0.0, 0.3], ["sill_e", "cup", 0.35, 0.0, 2.3], ["side", "cup", 0.05, 0.05, 0.9], ["side", "book", -0.08, -0.08, 0.4],
			["hook_l", "coat_man", 0, 0, 0, {"tint": "navy"}], ["hook_m", "scarf", 0, 0, 0], ["mat", "boots", 0.20, 0.0, 0.2], ["mat", "shoes", -0.12, 0.03, -0.1], ["chest", "cup", -0.15, 0.02, 0.7], ["chest", "house_keys", 0.15, 0.06, 0.9], ["in_hall", "torch_battery", 0.0, -0.12, 0.3], ["in_hall", "battery", 0.14, -0.10, 0.0],
			["night", "cup", -0.09, 0.03, 0.5], ["night", "torch", 0.05, -0.10, 0.3], ["dressing", "cup", 0.40, 0.0, 0.1], ["dressing", "torch_battery", -0.05, 0.02, 0.0], ["in_wide", "family_photo", 0.0, -0.18, 0.2], ["sewing", "radio", 0.0, 0.0, 0.1], ["commode", "radio", -0.18, 0.0, 0.0], ["commode", "cup", 0.30, 0.05, 1.0], ["cot", "box_open", 0.12, 0.0, 0.1]],
	},
	{
		"id": &"fitch", "name": "Leonard Fitch, 52", "bell": "L. FITCH",
		"who": "Alone, and lately tired of it.",
		"work": "Drove a night cab.",
		"loved": "The bridges at four in the morning, when they were his.",
		"evening": "An hour's sleep on the sofa under his coat, the clock set, and two clean cups on the table for five o'clock.",
		"habit": "A road map in every drawer, though he had not needed one in years.",
		"hid": "A locket at the back of the hall drawer. It was not for himself.",
		"near": {"who": &"quintero", "by": "his mended coat on its hook, her name still pinned to it"},
		"people": 1, "books": 0, "gone": "hers",
		"list": "oil, 2 quarts\nplug for the back left\nrazor blades\ncoffee - the GOOD one\n\nD. at five !",
		"things": [
			["sofa", "coat_man", -0.14, 0.03, -1.57, {"lie": "back", "tint": "brown"}], ["sofa", "cushion", 0.66, 0.0, 0.1], ["living", "boots", 10.60, 11.55, 1.5], ["low", "alarm_clock", -0.36, 0.0, 3.3], ["low", "sunglasses", -0.18, 0.10, 0.3], ["low", "water_bottle", 0.02, -0.12, 0.0], ["low", "plate", 0.30, 0.02, 0.0], ["low", "fork", 0.30, 0.02, 0.9, {"y": 0.012}],
			["table", "chair", -0.20, -0.67, 0.0], ["table", "chair", 0.22, 0.67, 3.14], ["table", "cup", -0.20, -0.20, 0.6], ["table", "cup", 0.22, 0.20, 3.7], ["table", "dried_flowers", 0.02, 0.0, 0.3], ["table", "coffee", 0.40, -0.12, 0.4], ["table", "sugar", 0.36, 0.06, 0.0],
			["hook_r", "coat_man", 0, 0, 0, {"tint": "navy", "tag": "near"}], ["hook_m", "scarf", 0, 0, 0], ["mat", "shoes", 0.20, 0.0, 0.0, {"tint": "black"}],
			["chest", "bowl_of_keys", -0.12, -0.03, 0.4], ["chest", "sunglasses", 0.12, 0.09, 0.2], ["in_hall", "road_map", -0.04, -0.14, 0.08], ["in_hall", "silver_locket", 0.19, -0.24, 0.3], ["in_dresser_l", "road_map", 0.0, -0.18, 0.1], ["in_dresser_r", "road_map", 0.02, -0.18, -0.1], ["in_night", "road_map", 0.0, -0.17, 1.57], ["in_dresser_r", "torch_battery", 0.21, -0.10, 0.1],
			["side", "radio", 0.0, 0.0, 0.12], ["dresser", "photo_mid:house", 0.25, -0.05, -0.2], ["tv", "tv", 0.0, 0.0, 0.25], ["hall", "tyre", 10.66, 7.56, 0.05, {"lie": "side", "y": -0.005}], ["hall", "oil_tin", 13.10, 4.98, 0.4], ["hall", "oil_tin", 13.32, 5.00, 1.4], ["night", "alarm_clock", 0.0, -0.05, 0.1], ["night", "tumbler", 0.10, 0.08, 0.0],
			["commode", "photo_small:house", 0.10, -0.02, 0.1], ["commode", "ironing", -0.25, 0.0, 1.55], ["cot", "carton_shut", 0.15, 0.0, 0.1], ["bed", "ironing", 0.25, -0.20, 0.1]],
	},
	{
		"id": &"dale", "name": "Emmett and Rosa Dale, 76 and 71", "bell": "DALE",
		"who": "Fifty years on Saturday. His legs had stopped before he did.",
		"work": "He had driven a bus; she had fed a school. Now she looked after him.",
		"loved": "Each other, and the window, from which he counted the buses.",
		"evening": "Two plates: hers washed and turned over by the sink, his still full. He was waiting by the window.",
		"habit": "Their two cups always stood so close that they touched.",
		"hid": "He had bought her a music box and got it as far as the bottom of the wardrobe. It must have taken him a day.",
		"people": 2, "books": 1,
		"list": "his drops\nsoft bread\neggs\nthe rye for me\n\nSAT. - FIFTY - cake (he must not see this)",
		"things": [
			["living", "wheelchair", 12.30, 12.42, -0.62], ["table", "chair", 0.20, -0.67, 0.05], ["table", "supper_plate", 0.42, 0.10, 0.0], ["table", "fork", 0.42, 0.28, 1.57], ["table", "tumbler", 0.22, 0.22, 0.0], ["table", "jug", 0.05, -0.05, 2.2], ["table", "antiseptic", -0.20, -0.18, 0.0], ["table", "bandage", -0.32, -0.16, 0.4], ["table", "glasses", -0.10, 0.20, 0.3],
			["counter", "plate", 0.10, 0.02, 0.0, {"lie": "over"}], ["counter", "fork", 0.28, 0.05, 0.1], ["counter", "tumbler", 0.38, -0.05, 0.0], ["low", "cup", -0.055, 0.02, 0.0], ["low", "cup", 0.055, 0.02, 3.14], ["low", "remote", 0.30, 0.08, 0.6], ["low", "open_book", -0.36, 0.0, 0.1],
			["books_high_1", "photo_mid:wedding", 0.15, 0.05, 0.1], ["books_mid_2", "photo_mid:wedding", 0.12, 0.05, -0.1], ["books_mid_2", "photo_big:family", -0.20, 0.05, 0.1], ["dresser", "photo_mid:wedding", 0.24, -0.05, -0.2], ["sewing", "radio", -0.10, 0.0, 0.1], ["tv", "tv", 0.0, 0.0, 0.22],
			["hook_l", "coat_man", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["hook_r", "coat_woman", 0, 0, 0], ["mat", "shoes", 0.32, 0.0, 0.0, {"tint": "brown"}], ["mat", "boots", 0.02, 0.0, 0.0, {"tint": "black"}], ["chest", "bowl_of_keys", -0.12, -0.03, 0.4], ["chest", "first_aid", 0.15, 0.05, 0.1], ["in_hall", "candles", 0.10, -0.12, 1.4],
			["bedroom", "crutches", 11.05, 3.42, 1.57, {"lie": "back"}], ["bedroom", "slippers", 12.40, 1.80, 1.5], ["bedroom", "slippers", 11.25, 1.22, 0.2, {"tint": "brown"}], ["night", "tumbler", 0.10, -0.08, 0.0], ["night", "antiseptic", -0.02, -0.10, 0.0], ["night", "antiseptic", -0.09, -0.06, 0.6], ["night", "glasses", 0.0, 0.10, 0.3], ["in_night", "tin_antibiotics", 0.0, -0.14, 0.1],
			["wardrobe", "music_box", -0.25, 0.0, 0.2], ["wardrobe", "hat_box", 0.15, 0.0, 0.0], ["dressing", "hairbrush", -0.15, 0.03, 0.3], ["dressing", "powder", 0.15, 0.0, 0.0], ["dressing", "scent", 0.32, 0.0, 0.2], ["commode", "photo_big:wedding", 0.05, -0.05, 0.1], ["commode", "ironing", -0.32, 0.0, 1.55], ["cot", "ironing", 0.35, 0.0, 0.1]],
	},
	{
		"id": &"bielak", "name": "Tom Bielak, 38", "bell": "T. BIELAK",
		"who": "Alone for six years and still not moved in.",
		"work": "Carried other people's furniture up other people's stairs.",
		"loved": "A girl of nine who lived three hours away and telephoned on Sundays.",
		"evening": "He had at last cut the tape on the first of his own boxes and taken one picture out of it.",
		"habit": "One plate, one cup, one fork. Nothing to wash up.",
		"hid": "A rabbit in the bottom of the wardrobe. She was too old for it now and he had not been told.",
		"people": 1, "books": 0, "bare": ["china", "shelf", "books", "glass"], "gone": "hers",
		"list": "beer\nbread\nlight bulb\n\ncall BEFORE 8, her time",
		"things": [
			["living", "box_taped", 9.45, 8.42, 0.04], ["living", "box_taped", 9.46, 8.43, -0.06, {"y": 0.340}], ["living", "box_taped", 9.44, 8.98, 0.02], ["living", "box_taped", 10.14, 8.36, 0.1], ["living", "box_taped", 14.30, 8.42, -0.04], ["living", "box_taped", 14.31, 8.43, 0.06, {"y": 0.340}], ["living", "box_open", 12.70, 12.45, 0.5], ["living", "box_taped", 14.96, 8.46, 1.5],
			["low", "photo_big:children", 0.05, 0.05, 1.4], ["low", "tumbler", -0.30, 0.05, 0.0], ["low", "good_knife", 0.32, 0.05, 0.6], ["low", "tape", 0.42, -0.10, 0.0], ["table", "chair", -0.20, -0.72, 0.2], ["table", "plate", -0.20, -0.22, 0.0], ["table", "fork", -0.02, -0.22, 0.1], ["table", "cup", 0.10, -0.17, 0.6], ["table", "carton_shut", 0.35, 0.12, 0.1],
			["tv", "tv", 0.0, 0.0, 0.1], ["hall", "box_taped", 13.12, 5.02, 0.05], ["hall", "box_taped", 13.13, 5.03, -0.08, {"y": 0.340}], ["hook_l", "coat_man", 0, 0, 0, {"tint": "brown"}], ["mat", "boots", 0.25, 0.02, 0.2, {"tint": "brown"}], ["chest", "house_keys", 0.14, 0.09, 0.3], ["chest", "rope", -0.12, -0.03, 0.2], ["in_hall", "torch_battery", 0.0, -0.12, 0.2], ["in_hall", "road_map", -0.04, -0.17, 0.05],
			["bedroom", "box_taped", 13.55, 4.18, 0.03], ["bedroom", "box_taped", 13.56, 4.19, 0.1, {"y": 0.340}], ["bedroom", "carton_low", 13.55, 3.62, 0.1], ["bedroom", "boots", 12.50, 1.35, 1.2], ["cot", "carton_shut", -0.12, 0.0, 0.05], ["cot", "carton_shut", 0.44, 0.0, -0.06], ["night", "alarm_clock", 0.03, -0.09, 0.1], ["night", "tumbler", 0.10, 0.06, 0.0], ["night", "photo_small:children", -0.10, -0.02, 0.2],
			["wardrobe", "rabbit", -0.12, 0.0, 0.2], ["commode", "suitcase", -0.10, 0.0, 0.02], ["shelf", "coffee", 0.10, 0.0, 0.2], ["shelf", "can_beans", -0.05, 0.0, 0.2], ["shelf", "can_beans", -0.18, 0.0, 0.2], ["counter", "water_bottle", 0.20, -0.10, 0.0], ["counter", "bottle", 0.32, -0.12, 0.5]],
	},
	{
		"id": &"okonkwo", "name": "Adaeze Okonkwo, 44", "bell": "OKONKWO",
		"who": "Alone in the flat, never alone on a Wednesday.",
		"work": "Cleaned offices, and preached to whoever came up the stairs.",
		"loved": "The singing, before anybody had said a word.",
		"evening": "Putting out the chairs. Four stood in their two rows, the last ones were still against the wall.",
		"habit": "Six glasses and a jug on the table, always, in case all six came.",
		"hid": "A suitcase, packed, on top of the wardrobe. She had not found the words to tell them.",
		"people": 1, "books": 1, "bare": ["glass"], "gone": "his",
		"list": "candles, a dozen\npaper cups\nthe good cookies\nchairs from Mrs. B. !\n\nring the bell only ONCE",
		"things": [
			["living", "chair", 12.62, 12.30, 0.12], ["living", "chair", 13.26, 12.32, -0.06], ["living", "chair_worn", 12.60, 11.42, 0.08], ["living", "chair_worn", 13.24, 11.40, -0.10], ["living", "school_chair", 9.62, 8.62, 1.5], ["living", "metal_stool", 9.55, 9.20, 0.3],
			["tv", "lit_candles", -0.36, 0.10, 0.0], ["tv", "open_book", 0.02, 0.05, 0.0], ["tv", "lit_candles", 0.36, 0.0, 0.8], ["tv", "photo_mid:house", -0.18, -0.10, 0.1], ["table", "jug", 0.0, -0.05, 2.2], ["table", "tumbler", -0.42, -0.10, 0.0], ["table", "tumbler", -0.32, -0.10, 0.0], ["table", "tumbler", -0.22, -0.10, 0.0], ["table", "tumbler", -0.42, 0.02, 0.0], ["table", "tumbler", -0.32, 0.02, 0.0], ["table", "tumbler", -0.22, 0.02, 0.0], ["table", "plate_stack", 0.36, 0.02, 0.0], ["table", "candles", 0.12, 0.20, 0.8],
			["low", "stack_a", -0.35, 0.0, 0.1], ["low", "stack_a", 0.0, 0.0, 0.0], ["low", "stack_b", 0.35, 0.0, -0.1], ["dresser", "candles", -0.42, 0.0, 0.3], ["dresser", "candles", -0.30, 0.0, 0.35], ["sewing", "radio", -0.08, 0.0, -0.1], ["sill_w", "lit_candles", 0.0, 0.0, 0.3], ["side", "lit_candles", 0.0, 0.0, 0.2],
			["hook_l", "coat_woman", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["mat", "shoes", 0.30, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", 0.05, 0.0, 0.0, {"tint": "brown"}], ["chest", "open_book", -0.08, 0.02, 0.0], ["chest", "house_keys", 0.20, 0.10, 0.4], ["in_hall", "candles", -0.12, -0.12, 1.4], ["in_hall", "candles", 0.10, -0.12, 1.3], ["hall", "bucket", 13.05, 5.05, 0.2], ["hall", "cleaner", 13.32, 5.00, 0.2], ["hall", "bleach", 13.46, 5.02, 0.6],
			["wardrobe_top", "suitcase", 0.05, 0.02, 0.05], ["in_side_1", "road_map", 0.0, -0.17, 1.57], ["night", "open_book", 0.0, 0.0, 1.57], ["commode", "lit_candles", 0.30, 0.0, 0.0], ["commode", "photo_mid:family", -0.10, -0.04, 0.1], ["dressing", "comb", 0.0, 0.05, 0.2], ["dressing", "powder", 0.20, 0.0, 0.0], ["cot", "ironing", 0.0, 0.0, 0.1], ["cot", "ironing", 0.40, 0.0, 0.0], ["bedroom", "slippers", 12.42, 1.90, 1.5]],
	},
	{
		"id": &"almeida", "name": "Victor Almeida, 48", "bell": "V. ALMEIDA",
		"who": "Alone, if you did not count the plants, and he did.",
		"work": "Gardener for the city parks.",
		"loved": "Whatever other people had given up on and put out on the kerb.",
		"evening": "Repotting at the table. One lay on its side, half out of its pot.",
		"habit": "Kept a chair by the biggest one and sat with it in the evenings.",
		"hid": "A neighbour's plant, in the cupboard. He was to water it while she was away, and it had died on him.",
		"near": {"who": &"raman", "by": "her key by the door, and her name on the pot he hid"},
		"people": 1, "books": 1, "gone": "hers",
		"list": "bone meal\ntwine\nbulb for the fern\nbread\n\nP.'s plants: Tues. + Fri.",
		"things": [
			["table", "flowerpot", 0.05, 0.02, 0.3, {"lie": "side"}], ["table", "flowerpot", -0.34, -0.12, 0.0], ["table", "dry_plant", 0.40, -0.12, 0.3], ["table", "good_knife", 0.10, 0.24, 1.4], ["table", "jug", -0.36, 0.16, 2.0], ["table", "chair", 0.0, 0.72, 3.1], ["living", "sack", 13.58, 12.35, 0.4], ["living", "bucket", 13.10, 12.55, 0.4],
			["living", "chair_worn", 10.18, 12.55, -1.45], ["side", "dead_plant", 0.0, 0.0, 0.8], ["sill_e", "flowerpot", -0.62, 0.0, 0.0], ["sill_e", "dry_plant", -0.32, 0.006, 0.5], ["sill_e", "flowerpot", 0.0, 0.0, 0.2], ["sill_e", "dry_plant", 0.36, 0.0, 1.5], ["sill_w", "dry_plant", 0.04, 0.0, 2.0],
			["tv", "dry_plant", -0.40, 0.10, 0.2], ["tv", "flowerpot", -0.10, 0.02, 0.0], ["tv", "dry_plant", 0.20, 0.0, 1.0], ["tv", "flowerpot", 0.46, 0.0, 0.4], ["dresser", "dry_plant", -0.45, 0.0, 0.4], ["dresser", "dry_plant", 0.45, 0.0, 2.4], ["counter", "radio", 0.05, -0.10, 0.1], ["low", "dry_plant", 0.30, 0.0, 0.3], ["low", "open_book", -0.15, 0.0, 0.1],
			["cup_high_l", "dry_plant", -0.32, -0.03, 0.4, {"tag": "near"}], ["chest", "house_keys", -0.12, 0.05, 0.3, {"tag": "near"}], ["chest", "house_keys", 0.16, 0.05, -0.4], ["in_hall", "rope", 0.0, -0.17, 1.57], ["hook_l", "coat_man", 0, 0, 0, {"tint": "green"}], ["hook_m", "scarf", 0, 0, 0], ["hall", "boots", 13.05, 5.05, 0.3, {"tint": "brown"}], ["mat", "slippers", 0.20, 0.0, 0.0], ["mat", "shoes", -0.10, 0.0, 0.0, {"tint": "black"}],
			["board", "dry_plant", -0.42, 0.022, 0.3], ["board", "flowerpot", 0.0, 0.0, 0.0], ["board", "dry_plant", 0.40, 0.0, 1.6], ["night", "alarm_clock", 0.0, -0.10, 0.1], ["night", "book", 0.02, 0.06, 0.2], ["sewing", "dry_plant", 0.10, 0.0, 0.8], ["commode", "dry_plant", -0.30, 0.0, 2.8], ["commode", "tin_antibiotics", 0.20, 0.0, 0.2], ["cot", "carton_low", 0.12, 0.0, 0.0], ["shelf", "coffee", 0.0, 0.0, 0.3]],
	},
	{
		"id": &"santangelo", "name": "Gloria Santangelo, 55", "bell": "G. SANTANGELO",
		"who": "Alone, with the best gossip in the house.",
		"work": "Hairdresser. Six days in a shop, the seventh in her own bedroom, for friends.",
		"loved": "Places with palm trees. She had been to none of them.",
		"evening": "Somebody sat before the mirror with her hair half done. Two cups, a bowl of water, a comb where it fell.",
		"habit": "Scent first, then the door.",
		"hid": "Her glasses, at the back of the drawer. Nobody should know that she cut by feel.",
		"near": {"who": &"adler", "by": "the neighbour's keys on the dressing table, with their tag"},
		"people": 1, "books": 0, "gone": "his",
		"list": "setting lotion\nhairpins\npeaches\nNOT the cheap scent\n\nM. at four - wash + set, no charge",
		"things": [
			["bedroom", "chair", 14.86, 0.74, 1.57], ["dressing", "hairbrush", -0.40, 0.05, 0.2], ["dressing", "hairbrush", -0.30, 0.04, -0.2], ["dressing", "comb", -0.10, 0.08, 0.1], ["dressing", "comb", -0.11, 0.02, -0.2], ["dressing", "powder", 0.07, 0.04, 0.0], ["dressing", "scent", 0.24, -0.02, 0.4], ["dressing", "scent_b", 0.34, 0.0, 0.2], ["dressing", "scent", 0.45, 0.02, 1.2], ["dressing", "house_keys", 0.22, 0.09, 0.2, {"tag": "near"}],
			["bedroom", "comb", 14.45, 1.22, 0.7], ["sewing", "soup_bowl", -0.12, 0.05, 0.0], ["sewing", "jug", 0.16, 0.0, 2.0], ["commode", "cup", -0.34, 0.05, 0.4], ["commode", "cup", -0.20, 0.08, 2.2], ["commode", "jewel_box", 0.05, -0.03, 0.0], ["commode", "hairbrush", 0.32, 0.05, 0.6], ["commode", "scent_b", 0.28, -0.10, 0.0], ["in_wide", "glasses", 0.10, -0.26, 0.3], ["in_wide", "comb", -0.05, -0.12, 0.2], ["in_side_2", "silver_locket", 0.0, -0.14, 0.4],
			["bed", "ironing", 0.15, -0.10, 0.1], ["bed", "ironing", 0.52, 0.12, 0.3], ["wardrobe_top", "hat_box", -0.35, 0.0, 0.1], ["wardrobe_top", "hat_box", 0.02, 0.02, 0.4], ["wardrobe_top", "hat_box", 0.39, 0.0, 0.0], ["cot", "ironing", 0.10, 0.0, 0.0], ["night", "scent", 0.0, 0.0, 0.0], ["night", "alarm_clock", -0.10, -0.08, 0.2],
			["hook_l", "coat_woman", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["hook_r", "coat_man", 0, 0, 0, {"tint": "brown"}], ["mat", "shoes", 0.38, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", 0.14, 0.0, 0.0, {"tint": "white"}], ["mat", "shoes", -0.12, 0.0, 0.0, {"tint": "brown"}], ["chest", "scent", -0.18, 0.0, 0.0], ["chest", "hairbrush", -0.02, 0.05, 0.5], ["chest", "sunglasses", 0.16, 0.08, 0.2],
			["table", "chair", 0.0, 0.67, 3.14], ["table", "plate", 0.0, 0.20, 0.0], ["table", "fork", 0.17, 0.20, 0.1], ["table", "tumbler", -0.20, 0.10, 0.0], ["table", "jar_peaches", 0.36, -0.10, 0.0], ["table", "dried_flowers", 0.0, -0.18, 0.0], ["board", "radio", 0.36, 0.0, -0.05], ["dresser", "photo_mid:family", 0.22, -0.05, -0.1], ["low", "open_book", 0.10, 0.0, 0.2], ["low", "sunglasses", -0.22, 0.05, 0.1], ["low", "road_map", -0.34, -0.12, 0.1], ["tv", "tv", 0.0, 0.0, 0.2]],
	},
	{
		"id": &"osei", "name": "Franklin Osei, 63", "bell": "F. OSEI",
		"who": "Alone. Nobody in the house had ever seen him without a collar.",
		"work": "Doorman across town. Held the same door for twenty-six years.",
		"loved": "Opera, standing room.",
		"evening": "Polishing. One shoe on the table shone, the other had not been started.",
		"habit": "Tomorrow laid out on the bed the night before: coat, scarf, shirts.",
		"hid": "Other people's letters, at the bottom of the chest of drawers. Bad news he had not wanted to hand over.",
		"people": 1, "books": 1, "gone": "hers",
		"list": "black polish\nlaces, waxed\nrazor blades\n\nflowers for 12B, Sat.\ndo NOT whistle",
		"things": [
			["table", "chair", 0.0, 0.72, 3.14], ["table", "papers", 0.40, -0.12, 0.0], ["table", "shoe_l", 0.06, 0.06, 0.3, {"tint": "black"}], ["table", "shoe_r", -0.14, 0.08, 0.2, {"tint": "brown"}], ["table", "polish", 0.24, 0.12, 0.0], ["table", "hairbrush", 0.26, 0.26, 1.2], ["table", "glasses", -0.32, 0.20, 0.4], ["table", "cup", -0.44, -0.05, 0.6], ["table", "lamp", -0.08, -0.24, 0.0],
			["mat", "shoes", 0.42, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", 0.21, 0.0, 0.0, {"tint": "black"}], ["mat", "boots", -0.02, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", -0.25, 0.0, 0.0, {"tint": "brown"}], ["mat", "slippers", -0.465, 0.0, 0.0], ["hook_l", "coat_man", 0, 0, 0], ["hook_r", "coat_man", 0, 0, 0, {"tint": "navy"}], ["chest", "bowl_of_keys", -0.13, -0.03, 0.4], ["chest", "hairbrush", 0.08, 0.10, 1.57], ["chest", "house_keys", 0.19, -0.02, 0.4],
			["in_hall", "candles", 0.14, -0.12, 1.4], ["dresser", "photo_mid:ancestor", 0.25, -0.05, -0.1], ["low", "radio", 0.28, 0.0, 0.1], ["low", "book", -0.10, 0.0, 0.2], ["low", "glasses", -0.10, 0.0, 0.3, {"y": 0.031}], ["low", "tumbler", -0.35, 0.08, 0.0], ["tv", "stack_a", -0.17, 0.0, 0.0], ["tv", "stack_b", 0.12, 0.0, 0.0], ["tv", "photo_big:house", 0.35, -0.05, 0.1], ["sofa", "cushion", 0.60, 0.0, 0.1, {"lie": "lean"}],
			["bed", "coat_man", 0.20, -0.15, -1.57, {"lie": "back", "tint": "navy"}], ["bed", "ironing", 0.44, 0.67, 0.05], ["bed", "scarf", 0.26, 0.33, -1.57, {"lie": "back"}], ["bedroom", "shoes", 12.45, 2.55, 1.57, {"tint": "black"}], ["night", "alarm_clock", 0.0, -0.08, 0.0], ["night", "comb", 0.0, 0.08, 0.0], ["dressing", "hairbrush", -0.10, 0.04, 0.0], ["dressing", "comb", 0.10, 0.04, 0.0], ["dressing", "scent_b", 0.30, 0.0, 0.0],
			["in_commode_0", "letters", -0.28, -0.14, 0.1], ["in_commode_0", "letters", -0.06, -0.14, -0.1], ["in_commode_0", "letters", 0.18, -0.15, 0.2], ["commode", "ironing", -0.20, 0.0, 1.57], ["commode", "ironing", 0.24, 0.0, 1.57], ["cot", "hat_box", 0.0, 0.0, 0.0], ["cot", "ironing", 0.42, 0.0, 0.0], ["shelf", "coffee", 0.0, 0.0, 0.2]],
	},
	{
		"id": &"adler", "name": "Miriam Adler, 82", "bell": "S. & M. ADLER",
		"who": "A widow for eleven years, and did not mention it.",
		"work": "Had kept the books of a button factory. Kept them still, in her head.",
		"loved": "Sol, who had come home at ten past six for forty years.",
		"evening": "Table laid for two and one of them eaten. The other plate was as clean as every evening.",
		"habit": "Wound the music box last thing at night.",
		"hid": "The crutches, on top of the wardrobe. If her daughter had seen them she would have come and packed.",
		"people": 2, "books": 1,
		"list": "chicken (a small one)\nstring beans\nlemon\nmatches\n\nrye. He likes the rye.",
		"things": [
			["table", "chair", -0.92, 0.0, 1.62], ["table", "chair", 0.92, 0.02, -1.57], ["table", "supper_plate", -0.42, 0.0, 0.0], ["table", "fork", -0.43, 0.02, 1.2, {"y": 0.014}], ["table", "tumbler", -0.28, -0.20, 0.0], ["table", "plate", 0.42, 0.0, 0.0], ["table", "fork", 0.42, 0.18, 1.57], ["table", "knife", 0.42, -0.17, 1.57], ["table", "tumbler", 0.24, 0.16, 0.0], ["table", "lit_candles", 0.0, 0.0, 0.0],
			["hook_l", "coat_man", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["hook_r", "coat_woman", 0, 0, 0], ["mat", "boots", 0.34, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", 0.04, 0.0, 0.0, {"tint": "brown"}], ["chest", "bowl_of_keys", -0.13, -0.03, 0.4], ["chest", "sunglasses", 0.10, 0.10, 0.1], ["chest", "photo_small:wedding", 0.17, -0.10, -0.2], ["in_hall", "candles", 0.0, -0.13, 1.5],
			["low", "glasses", 0.35, 0.05, 0.2], ["low", "book", 0.20, 0.0, 0.1], ["low", "cup", -0.25, 0.05, 0.3], ["low", "buttons", -0.05, -0.10, 0.0], ["living", "slippers", 11.72, 11.55, -0.6, {"tint": "brown"}], ["books_high_1", "photo_mid:wedding", 0.10, 0.05, 0.1], ["books_mid_1", "photo_big:family", -0.05, 0.05, 0.0], ["books_mid_2", "photo_mid:wedding", 0.05, 0.05, -0.1], ["books_high_2", "photo_big:house", -0.10, 0.05, 0.1], ["dresser", "photo_big:wedding", 0.24, -0.05, -0.2], ["side", "radio", 0.0, 0.0, 0.1],
			["fridge", "jar_peaches", -0.14, 0.05, 0.4], ["fridge", "jar_peaches", 0.0, 0.05, 1.0], ["fridge", "jar_peaches", 0.14, 0.05, 0.0], ["wardrobe_top", "crutches", 0.0, 0.0, 1.57, {"lie": "back"}], ["bedroom", "slippers", 11.25, 1.22, 0.1], ["bedroom", "slippers", 12.42, 1.80, 1.57, {"tint": "brown"}], ["night", "glasses", 0.0, 0.08, 0.1], ["night", "book", 0.03, -0.05, 0.1], ["night", "alarm_clock", -0.13, -0.10, 0.1],
			["dressing", "music_box", -0.28, 0.0, 0.2], ["dressing", "powder", 0.10, 0.03, 0.0], ["dressing", "scent", 0.24, 0.0, 0.3], ["dressing", "hairbrush", -0.07, 0.05, 1.2], ["dressing", "jewel_box", 0.40, 0.0, -0.2], ["in_wide", "silver_locket", 0.0, -0.14, 0.4], ["commode", "photo_mid:family", 0.20, -0.05, 0.0], ["commode", "ironing", -0.22, 0.0, 1.57], ["cot", "ironing", 0.20, 0.0, 0.1]],
	},
	{
		"id": &"clarke", "name": "Desmond Clarke, 36", "bell": "D. CLARKE",
		"who": "Alone, asleep by nine.",
		"work": "Boxed, at a hundred and forty-eight pounds.",
		"loved": "Four in the morning, the bridge, nobody else running.",
		"evening": "Wrapping his hands. One roll was still on the table, half used.",
		"habit": "The stool and the bucket in the corner of the room, as if somebody would ring a bell.",
		"hid": "Glasses, in the drawer by the bed. A man who cannot see the left hand coming does not get another fight.",
		"people": 1, "books": 0, "gone": "hers",
		"list": "eggs, 2 doz.\nliver\ntape, the white\nepsom salts\n\nweigh in SAT. - 148 !!",
		"things": [
			["living", "metal_stool", 9.62, 8.72, 0.785], ["living", "bucket", 9.48, 9.30, 0.4], ["living", "gallon", 10.10, 8.40, 0.3], ["living", "gallon", 10.32, 8.42, 1.3], ["living", "rope", 12.75, 12.35, 0.6], ["low", "bandage", -0.12, 0.05, 0.3], ["low", "bandage", 0.05, 0.10, 1.4], ["low", "tape", 0.18, 0.02, 0.0], ["low", "tape", 0.25, 0.06, 0.0], ["low", "tumbler", -0.35, 0.05, 0.0], ["low", "antiseptic", 0.40, -0.05, 0.0],
			["table", "chair", 0.20, -0.67, 0.0], ["table", "soup_bowl", 0.20, -0.20, 0.0], ["table", "fork", 0.36, -0.20, 0.1], ["table", "jug", -0.05, -0.05, 2.0], ["table", "can_beans", -0.45, -0.20, 0.0], ["table", "can_beans", -0.45, -0.08, 0.0], ["table", "can_beans", -0.45, 0.04, 0.0], ["table", "can_beans", -0.33, -0.20, 0.0], ["table", "can_beans", -0.33, -0.08, 0.0], ["table", "water_bottle", 0.45, 0.15, 0.0], ["table", "water_bottle", 0.36, 0.20, 0.0],
			["dresser", "photo_big:family", 0.20, -0.05, -0.1], ["counter", "radio", 0.02, -0.12, -0.1], ["tv", "tv", 0.0, 0.0, 0.0], ["hook_l", "coat_man", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["mat", "boots", 0.28, 0.0, 0.1], ["mat", "boots", -0.05, 0.0, 0.0, {"tint": "white"}], ["chest", "house_keys", 0.10, 0.05, 0.2], ["chest", "bandage", -0.15, 0.0, 0.3], ["in_hall", "bandage", 0.0, -0.12, 0.2], ["hall", "rope", 13.10, 5.05, 1.2],
			["in_night", "glasses", 0.03, -0.16, 0.3], ["in_night", "bandage", -0.08, -0.08, 0.2], ["night", "alarm_clock", 0.0, -0.05, 0.0], ["night", "water_bottle", 0.12, 0.05, 0.0], ["in_commode_2", "bandage", -0.25, -0.15, 0.0], ["in_commode_2", "bandage", -0.10, -0.15, 0.3], ["in_commode_2", "antiseptic", 0.10, -0.15, 0.0], ["in_commode_2", "first_aid", 0.30, -0.16, 0.1],
			["commode", "photo_mid:family", 0.0, -0.05, 0.1], ["commode", "tape", 0.25, 0.05, 0.0], ["cot", "ironing", 0.10, 0.0, 0.0], ["cot", "ironing", 0.45, 0.0, 0.0], ["bedroom", "boots", 12.48, 1.90, 1.57], ["fridge", "water_bottle", -0.15, 0.0, 0.0], ["fridge", "water_bottle", 0.0, 0.0, 0.0], ["fridge", "water_bottle", 0.15, 0.0, 0.0]],
	},
	{
		"id": &"whitlock", "name": "June Whitlock and Pat Moreno, 53 and 50", "bell": "WHITLOCK / MORENO",
		"who": "Two of them, nineteen years, one set of friends and one bed.",
		"work": "A shop that framed pictures. What nobody collected came home with them.",
		"loved": "Arguing about which wall.",
		"evening": "Supper for two eaten, the candle still between the plates, and one picture hung crooked with the stool under it.",
		"habit": "Two of everything, side by side.",
		"hid": "Pat had packed a case for both of them and put it on the wardrobe. June was not to look up.",
		"people": 2, "books": 2, "gone": "his",
		"list": "wire + hooks\nglass, 16 x 20, two\nwine\n(and NOT the cheap one - P.)\n\ndo we need bread? - J.",
		"things": [
			["living", "stool", 10.10, 8.62, 0.2], ["living_north", "picture", 0.0, 1.66, 0.13], ["living_west_floor", "picture", -0.62, 0.0, 0.0], ["living_west_floor", "picture", 0.0, 0.0, 0.0], ["dresser_floor", "picture", 0.0, 0.0, 0.0], ["hall_north_floor", "picture", 0.0, 0.0, 0.0], ["hall_south_floor", "picture", 0.0, 0.0, 0.0], ["bed_south_floor", "picture", 0.0, 0.0, 0.0], ["bed_south_floor", "picture", 0.62, 0.0, 0.0], ["bed_west", "picture", 0.0, 1.70, -0.01],
			["table", "chair", -0.20, -0.72, 0.2], ["table", "chair", -0.10, 0.74, 3.0], ["table", "plate", -0.20, -0.22, 0.0], ["table", "plate", -0.12, 0.22, 0.0], ["table", "fork", -0.18, -0.21, 0.5, {"y": 0.014}], ["table", "knife", -0.10, 0.24, 1.0, {"y": 0.014}], ["table", "tumbler", 0.02, -0.20, 0.0], ["table", "tumbler", 0.08, 0.16, 0.0], ["table", "lit_candles", 0.18, 0.0, 0.0], ["table", "bottle", 0.32, 0.12, 0.3], ["table", "photo_big:landscape", 0.44, -0.16, 0.3, {"lean": 1.5}],
			["low", "cup", -0.12, 0.05, 0.0], ["low", "cup", 0.02, 0.06, 0.9], ["low", "photo_mid:none", 0.30, 0.0, 0.3, {"lean": 1.5}], ["low", "photo_small:none", 0.42, 0.10, 0.1, {"lean": 1.5}], ["low", "tape", -0.35, 0.0, 0.0], ["books_high_1", "photo_mid:landscape", 0.08, 0.05, 0.1], ["books_high_1", "photo_mid:house", 0.30, 0.05, -0.1], ["books_mid_1", "photo_big:ancestor", -0.05, 0.05, 0.1], ["books_mid_2", "photo_big:landscape", 0.10, 0.05, 0.0], ["dresser", "photo_mid:none", 0.10, -0.05, 0.1], ["dresser", "photo_big:house", 0.34, -0.05, -0.1], ["side", "radio", 0.01, 0.0, -0.15],
			["living", "slippers", 11.70, 11.60, -0.4], ["living", "slippers", 12.06, 11.48, -0.7, {"tint": "brown"}], ["hook_l", "coat_man", 0, 0, 0, {"tint": "navy"}], ["hook_m", "scarf", 0, 0, 0], ["hook_r", "coat_woman", 0, 0, 0], ["mat", "shoes", 0.38, 0.0, 0.0, {"tint": "black"}], ["mat", "shoes", 0.14, 0.0, 0.0, {"tint": "brown"}], ["mat", "boots", -0.14, 0.0, 0.0], ["chest", "house_keys", -0.12, 0.05, 0.3], ["chest", "house_keys", 0.10, 0.05, -0.3],
			["wardrobe_top", "suitcase", 0.0, 0.02, 0.03], ["in_side_3", "road_map", 0.0, -0.17, 1.57], ["night", "glasses", -0.08, 0.05, 0.1], ["night", "glasses", 0.10, 0.05, 0.1], ["night", "alarm_clock", 0.0, -0.08, 0.1], ["dressing", "hairbrush", -0.15, 0.03, 0.2], ["dressing", "scent", 0.10, 0.0, 0.2], ["commode", "photo_big:wedding", 0.10, -0.05, 0.1], ["cot", "carton_low", 0.12, 0.0, 0.0], ["shelf", "coffee", 0.05, 0.0, 0.2]],
	},
	{
		"id": &"vance", "name": "Samuel Vance, 59", "bell": "S. VANCE",
		"who": "Alone. Spoke seldom and corrected people when he did.",
		"work": "Proofreader at a newspaper, nights.",
		"loved": "A sentence with nothing left in it to take out.",
		"evening": "A page under the lamp, his supper cold on top of the pile beside it.",
		"habit": "Paper had the big bed. He slept in the small one.",
		"hid": "A book of his own. It lies on the wardrobe, behind a hat box, tied with string.",
		"people": 1, "books": 3, "gone": "hers",
		"list": "typewriter ribbon\nred pencils, soft\nbread\n\nITS. Not IT'S. (tell Harris)",
		"things": [
			["table", "chair", 0.05, 0.76, 3.1], ["table", "papers", -0.42, -0.10, 0.1], ["table", "papers", -0.42, -0.10, -0.1, {"y": 0.146}], ["table", "papers", 0.42, -0.10, 0.0], ["table", "supper_plate", 0.42, -0.10, 0.0, {"y": 0.146}], ["table", "clipboard", 0.02, 0.12, 0.0], ["table", "glasses", 0.22, 0.20, 0.4], ["table", "lamp", 0.04, -0.22, 0.2], ["table", "cup", -0.20, 0.22, 0.4],
			["low", "papers", -0.36, 0.0, 0.1], ["low", "papers", 0.0, 0.0, 0.0], ["low", "stack_a", 0.36, 0.0, 0.2], ["sofa", "papers", 0.30, 0.0, 0.2], ["sofa", "papers", 0.66, 0.0, -0.1], ["tv", "papers", -0.15, 0.0, 0.0], ["tv", "papers", 0.19, 0.0, 0.1], ["tv", "stack_b", 0.49, 0.0, 0.0], ["dresser", "papers", 0.32, 0.0, 0.0], ["dresser", "stack_a", 0.02, 0.0, 0.1], ["board", "radio", 0.30, 0.0, 0.05],
			["living", "papers", 9.36, 8.50, 1.6], ["living", "papers", 9.36, 8.52, 1.5, {"y": 0.146}], ["living", "stack_a", 9.38, 8.95, 1.5], ["living", "stack_b", 9.38, 8.95, 1.6, {"y": 0.123}], ["living", "papers", 9.36, 9.36, 1.55], ["hall", "papers", 13.00, 4.95, 0.1], ["hall", "papers", 13.00, 4.95, 0.0, {"y": 0.146}], ["hall", "stack_a", 13.38, 4.96, 0.1],
			["bed", "papers", -0.20, -0.36, 0.1], ["bed", "papers", 0.18, -0.36, 0.0], ["bed", "papers", 0.56, -0.34, -0.1], ["bed", "stack_a", -0.18, 0.02, 0.0], ["bed", "stack_b", 0.18, 0.02, 0.2], ["bed", "stack_a", 0.56, 0.02, 0.0], ["bed", "papers", 0.02, 0.42, 0.1], ["bed", "row_c", 0.40, 0.42, 0.0],
			["board", "lamp", -0.48, 0.006, 0.2], ["board", "glasses", -0.28, 0.02, 0.2], ["board", "tumbler", -0.16, 0.0, 0.0], ["cot", "open_book", 0.20, 0.0, 1.5], ["bedroom", "slippers", 12.05, 0.32, 3.0], ["night", "stack_b", 0.0, 0.0, 0.1], ["commode", "stack_a", -0.30, 0.0, 0.0], ["commode", "papers", 0.06, 0.0, 0.0],
			["wardrobe_top", "hat_box", -0.10, 0.04, 0.0], ["wardrobe_top", "letters", 0.30, -0.06, 0.1], ["hook_l", "coat_man", 0, 0, 0], ["hook_m", "scarf", 0, 0, 0], ["mat", "shoes", 0.25, 0.0, 0.0, {"tint": "black"}], ["chest", "papers", -0.10, 0.0, 0.0], ["chest", "house_keys", 0.18, 0.08, 0.4], ["in_hall", "torch_battery", 0.0, -0.12, 0.2], ["in_hall", "candles", 0.16, -0.12, 1.4], ["shelf", "coffee", 0.05, 0.0, 0.1], ["shelf", "can_beans", -0.12, 0.0, 0.1], ["in_dresser_l", "candles", 0.0, -0.16, 1.2]],
	},
	{
		"id": &"holt", "name": "Alma Holt, 47", "bell": "A. HOLT",
		"who": "Alone. Walked as if the floor might move.",
		"work": "Deckhand on the harbour ferry.",
		"loved": "Fog, because then they needed her.",
		"evening": "Just in. One boot off by the sofa, the other on the mat, a rope's end half spliced on the low table.",
		"habit": "A light in the balcony window for whoever was still out there.",
		"hid": "A photograph of a family, under the candles in the dresser. She had been in it.",
		"people": 1, "books": 0, "gone": "his",
		"list": "wool socks\nlamp oil\noranges\ntobacco for Ray\n\n5:40 boat all week",
		"things": [
			["low", "rope", -0.06, 0.0, 0.3], ["low", "good_knife", 0.18, 0.05, 0.4], ["low", "cup", 0.38, 0.0, 0.2], ["low", "rope", -0.41, 0.0, 1.2], ["living", "boot_l", 10.62, 11.62, 1.9, {"tint": "black"}], ["mat", "boot_r", 0.25, 0.02, 0.4, {"tint": "black"}], ["mat", "slippers", -0.05, 0.0, 0.0], ["sofa", "coat_man", 0.10, 0.03, -1.57, {"lie": "back", "tint": "navy"}],
			["sill_w", "lit_candles", 0.10, 0.0, 0.0], ["sill_w", "lamp_oil", -0.18, 0.0, 0.2], ["side", "lamp_oil", 0.05, 0.0, 0.4], ["side", "shells", -0.12, -0.08, 0.0], ["dresser", "shells", 0.10, 0.0, 0.0], ["dresser", "shells", 0.24, 0.02, 0.8], ["sill_e", "radio", 0.10, 0.0, 0.05], ["dresser", "photo_mid:landscape", 0.45, -0.05, -0.2],
			["table", "chair", -0.92, 0.0, 1.57], ["table", "plate", -0.42, 0.0, 0.0], ["table", "tumbler", -0.28, -0.18, 0.0], ["table", "jug", 0.0, 0.0, 2.0], ["table", "can_beans", 0.20, -0.10, 0.2], ["table", "rope", 0.42, 0.08, 0.3], ["hall", "rope", 13.05, 5.05, 0.2], ["hall", "rope", 13.05, 5.05, 1.3, {"y": 0.048}], ["hall", "bucket", 13.45, 5.05, 0.2], ["hall", "gallon", 10.55, 5.55, 0.2], ["hook_m", "scarf", 0, 0, 0], ["chest", "house_keys", 0.15, 0.05, 0.3], ["chest", "torch", -0.12, 0.05, 0.2], ["in_hall", "torch_battery", 0.0, -0.12, 0.1], ["in_hall", "battery", 0.14, -0.12, 0.1],
			["in_dresser_l", "candles", -0.12, -0.16, 1.2], ["in_dresser_l", "family_photo", 0.12, -0.22, 0.2], ["board", "shells", -0.30, 0.0, 0.0], ["board", "shells", 0.10, 0.0, 0.0], ["night", "alarm_clock", 0.0, -0.06, 0.0], ["night", "shells", 0.10, 0.06, 0.0], ["in_night", "torch_battery", 0.0, -0.12, 0.1], ["commode", "ironing", -0.15, 0.0, 1.57], ["commode", "water_bottle", 0.25, 0.0, 0.0], ["cot", "rope", 0.0, 0.0, 0.2], ["cot", "ironing", 0.42, 0.0, 0.1], ["dressing", "comb", 0.0, 0.05, 0.1], ["dressing", "shells", 0.35, 0.0, 0.0], ["bedroom", "boots", 13.45, 4.10, 3.1, {"tint": "brown"}], ["shelf", "coffee", 0.0, 0.0, 0.1]],
	},
	{
		"id": &"marsh", "name": "Eddie Marsh, 31", "bell": "DOLLS MENDED - MARSH",
		"who": "Alone, with a waiting room.",
		"work": "Mended toys at his kitchen table. Bears mostly.",
		"loved": "The moment a child checked whether it was really the same one.",
		"evening": "A bear on its back, a roll of bandage, an ear half sewn. She was coming for it on Saturday.",
		"habit": "Those that waited sat on the sofa in the order they had come, each with the name of its owner.",
		"hid": "The one he could not save, in the cupboard. He had not told the boy.",
		"people": 1, "books": 1, "gone": "hers",
		"list": "glass eyes, brown, two\nstuffing\nstrong thread\nglue\n\nEmily, Sat. at ten",
		"things": [
			["table", "chair", 0.0, 0.76, 3.1], ["table", "toy_bear", 0.0, 0.05, 0.1, {"tag": "EMILY"}], ["table", "bandage", 0.22, 0.10, 0.4], ["table", "buttons", 0.26, -0.10, 0.0], ["table", "buttons", 0.38, -0.05, 0.6], ["table", "glasses", 0.20, 0.27, 0.2], ["table", "lamp", 0.0, -0.24, 0.0], ["table", "toy_doll", -0.38, 0.0, 0.3, {"lie": "back"}], ["table", "cup", 0.48, 0.24, 0.3], ["table", "comb", -0.20, 0.27, 0.2],
			["sofa", "toy_dog", 0.18, -0.05, 0.0, {"tag": "THEO"}], ["sofa", "toy_elephant", 0.42, -0.05, 0.1, {"tag": "ROSIE"}], ["sofa", "toy_rabbit", 0.66, -0.05, -0.1, {"tag": "MAGS"}], ["cup_high_l", "rabbit", -0.30, 0.0, 0.1, {"tag": "BENNY"}], ["side", "dolls_house", 0.0, 0.0, 0.8], ["dresser", "toy_doll", 0.30, 0.0, -0.2], ["dresser", "toy_dog", 0.05, 0.0, 0.2], ["sill_e", "radio", -0.30, 0.0, -0.04],
			["low", "buttons", 0.35, 0.0, 0.0], ["low", "jar_green", 0.20, 0.0, 0.0], ["low", "ironing", -0.25, 0.0, 1.57], ["hook_l", "coat_man", 0, 0, 0, {"tint": "green"}], ["hook_m", "scarf", 0, 0, 0], ["mat", "boots", 0.20, 0.0, 0.0, {"tint": "brown"}], ["mat", "slippers", -0.12, 0.0, 0.0], ["chest", "toy_elephant", -0.12, 0.0, 0.3, {"tag": "PAID"}], ["chest", "house_keys", 0.14, 0.08, 0.4], ["in_hall", "candles", 0.0, -0.13, 1.4],
			["night", "alarm_clock", 0.0, -0.06, 0.1], ["night", "toy_rabbit", -0.08, 0.04, 0.1], ["sewing", "lamp", -0.15, 0.0, 0.2], ["sewing", "buttons", 0.15, 0.0, 0.0], ["cot", "toy_bear", 0.0, 0.0, 1.5], ["cot", "carton_shut", 0.42, 0.0, 0.0], ["commode", "dolls_house", -0.15, 0.0, 0.0], ["commode", "music_box", 0.28, 0.0, 0.0], ["in_commode_1", "bandage", 0.0, -0.15, 0.1], ["in_wide", "silver_locket", 0.0, -0.14, 0.2], ["bedroom", "slippers", 12.42, 1.90, 1.5, {"tint": "brown"}], ["shelf", "coffee", 0.0, 0.0, 0.1], ["shelf", "candles", 0.22, 0.0, 1.57]],
	},
]

const LivedIn := preload("res://src/world/lived_in.gd")

static var forced := -1         # tests: the number the next run throws


# ---------------------------------------------------------------- who

## The number this run was given: the kept run's own, or a new one. 0 is the family as it always was, and what every
## test and every picture gets that does not ask for somebody else (`-- --life=pryce`).
static func begin(kept: Dictionary, keeps: bool) -> int:
	Items.own.clear()
	if not kept.is_empty():
		return int(SaveFile.field(kept.get("seeds", {}), "lives", 0))      # a run from before there were others was the family's
	if forced >= 0:
		return forced
	var asked := OS.get_cmdline_user_args()
	for a in asked:
		if a.begins_with("--life="):
			return number_of(StringName(a.get_slice("=", 1)))
	return randi_range(1, 0x7fffffff) if keeps and not asked.has("--skip-intro") else 0


## Who lived in that flat: an id out of LIVES, or &"" for the family. A house has everybody only once.
static func at_home(number: int, flat: StringName = &"2A") -> StringName:
	if number == 0:
		return &""
	var everybody: Array[StringName] = [&""]
	for life in LIVES:
		everybody.append(life.id)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(number)
	for one in FLATS:
		var who: StringName = everybody.pop_at(dice.randi() % everybody.size())
		if one == flat:
			return who
	return &""


static func life(id: StringName) -> Dictionary:
	for one in LIVES:
		if one.id == id:
			return one
	return {}


## The first number that brings that person home.
static func number_of(id: StringName) -> int:
	if life(id).is_empty():
		return 0
	var n := 1
	while at_home(n) != id:
		n += 1
	return n


## The names on the board at the street door, this flat's among them. A neighbour whose life touches it is always there.
static func house(number: int) -> PackedStringArray:
	var here := life(at_home(number))
	var names: PackedStringArray = [here.get("bell", "")]
	var others: Array = LIVES.filter(func(one: Dictionary) -> bool: return one.id != here.get("id", &"") and one.id != &"kowalczyk")
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(number) + 1
	if here.has("near"):
		var friend := life(here.near.who)
		names.append(friend.bell)
		others.erase(friend)
	while names.size() < 4:
		names.append((others.pop_at(dice.randi() % others.size()) as Dictionary).bell)
	return names


## Called by Building once the flat stands, before anybody has looked.
static func move_in(b: Building) -> void:
	var number: int = b.seeds.get("lives", 0)
	var who := life(at_home(number))
	LivedIn.settle(b, who, house(number), (life(who.near.who).bell as String) if who.has("near") else "")
