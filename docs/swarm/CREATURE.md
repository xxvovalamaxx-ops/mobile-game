# The creature, from the owner's pictures (22 December)

Targets: `targets/owner_06_creature_face.jpg` (close-up), `owner_12_creature_turnaround.jpg` (front, front, side, back), `owner_01_creature_in_corridor.jpg` (how it stands in the light).
Pictures to look at only: nothing traced, projected or textured from them. Everything is our own sculpt on the CC0 base body, by script, as before. BRIEF.md (rules, queue, commits) still applies.

## What to keep from the pictures
- A grown man's body starved to rope: 1.85 m, long arms, ribs and pelvis showing, spine standing out as a row of knuckles, hands half open, weight forward on bare feet.
- Skin: waxy, yellow-grey to bruise red, wet. Torn open in a line down the breastbone with dark red inside; scabs and flaps at the knees, wrists and forearms; veins as thick as fingers running from the neck over the shoulders like roots.
- Growth: pale orange fungus frills with real gills on the head, shoulders, forearms and shins; loose tendrils 5 to 20 cm long that curl away from shoulders and arms and move by themselves.
- Mouth: human, too wide, cracked lips, brown broken teeth, strings of spit that stretch when it opens.
- Clothes: old jeans gone to rags above or below the knee, belt loops and back pockets still there, stiff with dirt.

## The head: as in the picture (the owner's decision, 22 December; do not reopen)
- Study owner_06 at full size. The skull has burst from inside: a cracked grey-brown dome of bone shows at the top centre, and a deep wet dark-red cleft runs from it straight down between the brows to the upper lip.
- From both sides of the cleft grow stacked frills of fungus, five or six a side, overlapping like roof tiles and fanning outwards and up: 6 to 14 cm across, 8 to 15 mm thick at the root, thin at the rim. Wavy lobed
  rims, burnt orange; cream-white faces, wet; dark red-purple where they leave the flesh; fine radial gills underneath and on the upper faces towards the root. Two taller frills stand up behind the crown. No eyes: the frills cover them.
- The whole is wider than the shoulders' neck line, about 38 cm across and 26 cm high above the mouth. Left and right answer each other but are not mirrored.
- From behind (owner_12, right): thin grey scalp with a few hairs, the ears still there, frills showing over the crown.
- The frills live: they quiver when it breathes, spread a little when it listens, press flat when it runs. The hum still comes from it.
- It was the child of the apartment upstairs. Round its left wrist, grown into the skin, is a child's watch strap.
- Build the head growth as its own mesh and material on the head bone (`hunter_head.glb`), separate from the body.

## Technical
- Base mesh 25 to 35k triangles near, 8k at 8 m, 2.5k at 20 m. One 2048 set (albedo, normal, roughness and wetness) for the body, one 1024 for growth, jeans on the body set. High detail sculpted by script and baked down.
- Bones: the existing skeleton and gait code in `hunter_body.gd` stay; add one bone per frill (up to twelve), jaw, and eight tendril chains of three.
- Shader: wet specular, cheap light-through-skin term for the torch on frills and fingers (NOT the BACKLIGHT output), gills darker in the depth.
- Judge from: 09_, 10_, 24_, 25_, a face close-up at 0.7 m by torchlight, and the turnaround beside owner_12.
