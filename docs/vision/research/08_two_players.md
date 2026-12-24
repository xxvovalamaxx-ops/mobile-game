# 08. Two players

[S] read in a search extract, [R] read in the source, [C] measured or calculated, [J] my judgement.

## The answer
1. A friend turns horror into adventure. It brings people in; it does not by itself keep them.
2. Keep the order: solo, async, live. But shape the code for two **now**. Today it assumes one person everywhere.
3. Live means two people, not four. One phone runs the world, the other shows it.
4. Data and server costs are tiny. The dangers are the late rebuild and the phone call.
5. The first friend version needs no live network: pass the building, which is the save file.

**Collision:** "you and your friend in the simulation" against "live co-op last". Last to ship is right. Last to design is wrong.

## What I found

**Phones want this**
- Tomb Busters, co-op horror looting on phones: over 12 million players a day in August. [S](https://news.qq.com/rain/a/20260824A03DFB00) Its store text: alone it is a horror game, two an adventure, three a treasure hunt, four a comedy. [S](https://apps.apple.com/cn/app/id6544797261) One editorial says many still play alone. [S](https://gamingonphone.com/editorial/tomb-busters-needs-to-lean-harder-into-its-co-op-potential/)
- We Were Here, strictly two players with walkie-talkies: series over 20 million players. [S](https://gamespress.com/Dont-escape-the-We-Were-Here-franchise-sale)
- Day-30 return: "friendslop" about 3%, Phasmophobia 5.3%. [S](https://appmagic.rocks/blog/friendslop-steam-games-2025)

**Fear.** 156 adults in a haunted house: more friends, *higher* arousal. [S](https://journals.sagepub.com/doi/10.1177/09567976211032231) I found no such test for horror games.

**Late is expensive**
- Klei: "pretty much every single part of Don't Starve needs to be changed". [S](https://forums.kleientertainment.com/topic/37450-dont-starve-together-progress-report/)
- Subnautica skipped it to ship faster, and found adding it later would take many months. [S](https://unknownworlds.com/news/subnautica-multiplayer-when-if-how-and-why) Subnautica 2 has optional co-op: 4 million sold in five days. [S](https://www.gamespress.com/SUBNAUTICA-2-SURPASSES-4-MILLION-COPIES-SOLD)

**Two phones cannot each simulate.** Same PC, same program, 24 bottles, same shove. One bottle starting 1 mm off: 143 of 576 (25%) ended over 10 cm apart. [C] Different chips are worse: Fiedler calls exact agreement across machines nearly impossible. [R](https://github.com/mas-bandwidth/gafferongames)

**Bandwidth**, 20 updates a second [C]:

|Host to friend, worst|kbit/s|
|---|---|
|40 moving bodies × 11 bytes|70.4|
|6 creatures × 18 bytes|17.3|
|Player, 22 bytes|3.5|
|Sounds and events|1.5|
|Packet headers|13.6|
|**Total**|**106**|

- Typical (4 bodies, 1 creature): 28. Friend to host: 17. Together 45, or 20 MB an hour.
- Measured with about 29 bodies awake: Godot's built-in sync 259 to 446 kbit/s, own packing 53. Do not use the built-in one for loose things.

**Connecting**
- Godot's stock networking needs an opened router port. [R](https://raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/networking/high_level_multiplayer.rst) WebRTC avoids that and builds for Android and iOS. [R](https://github.com/godotengine/webrtc-native/releases) Epic's free service also has a Godot plugin with relay and voice; its iOS build is from source. [R](https://github.com/3ddelano/epic-online-services-godot)
- Vendors say 10 to 25% of pairs need a relay, more on mobile. [S](https://www.forasoft.com/learn/video-streaming/articles-streaming/turn-bandwidth-calculator) Cloudflare: 1,000 GB free, then $0.05 per GB. [S](https://developers.cloudflare.com/realtime/turn/faq/) That is 50,000 relayed pair-hours a month free, then $0.001 an hour. [C]
- Supabase Pro allows 500 messages a second [S](https://supabase.com/docs/guides/realtime/limits): 12 pairs at 40 a second [C]. Use it for invites and async files only.

**Pocket and phone call.** iOS suspends a backgrounded app and its connections break. [S](https://developer.apple.com/forums/thread/802375) Stardew's official phone guide names the host getting calls on a cell network as its worst case. [S](https://www.stardewvalley.net/mobile-multiplayer-guide/)

**Whose world.** Grounded: any invited friend can open the shared world while the owner is away, one host at a time. [S](https://www.destructoid.com/grounded-shared-worlds-online-multiplayer-co-op-feature/) Realms does it with a server, from $3.99 a month. [S](https://minecraft.net/realms)

**Microphone.** DESIGN.md says "No microphone" and gives no reason. A good one: using a Bluetooth headset's mic lowers game sound quality. [S](https://support.unity.com/hc/en-us/articles/4418213440916) Ours lives on sound. Keep the ban.

## What it means for AFTERWARD

**What two can do that one cannot** (mostly rules we already have)
- Two-handed carrying pushes your torch aside. A friend holds the light.
- One person lifts 12 kg; heavier things scrape. Two should lift 24, quietly. [J]
- One holds the door while the other wedges the chair.
- One winds the music box upstairs, the other empties the kitchen.
- Caught: you are outside, your pack is inside, your friend is still in there.

**Sound-stealth with two chatting friends.** They will talk on a call or a sofa. Do not fight it. Two people already make twice the sounds, and three in six seconds already starts a hunt (`hunter.gd`). Scale nothing. Give signals that cost noise: a knock, a tap on a pipe. A torch blink is silent but seen.

**Rules**
- The building belongs to whoever's address it is. You take home what is in your own pack.
- Join by link, or by code on the same Wi-Fi or hotspot with no server. iOS asks permission for that. [S](https://developer.apple.com/wwdc20/10110) Only seeds and changes travel, tens of kilobytes. The guest comes in by the front door.
- Guest leaves: the body stands 30 seconds, then only the pack is left.
- Host leaves: the host sends a full save every 30 seconds (30 KB is 8 kbit/s [C]). The friend's phone can carry on from it.
- One purchase covers both players. [J]

**Decide now** (counts from our code)
1. **People are a list.** `Game.player` is used 50 times in 16 files and means both "my eyes" and "whoever is in there". Split into `me` and `people`.
2. **Noise carries who.** Today `by_player` is yes or no. Same for blame.
3. **Every movable thing has a number**, also things made later: shards, dropped items, packs. `FreeLoose._move_to()` changes a thing's parent, so its path changes, and Godot's messages need matching paths.
4. **One door for actions:** who, does what, to what. Thumbs ask, the world answers. Today `Carry` and `Draggable` push bodies directly.
5. **Nothing in the world depends on pause.** It stops only when you are alone. Today losing focus deafens the hunter for 3 seconds; with two, one phone call would shield both.
6. **Caught, escaped, tension, notes and pack belong to a person.** Today `_escape()` ends the run for everyone.
7. **Save in two halves:** world and people. The same file is then the save, the join packet and the async gift.
8. **Hunter's mind apart from its body and voice.** The second phone poses it from 18 bytes. Only the host rolls dice: 22 lines use unseeded chance.
9. **Physics sleep and rule-changing Extras belong to the world,** not to one person's distance or phone settings.

The test needs no network: a second, dummy person walks the clinic in the automated checks.

**Can wait:** connection type, lobby, voice, friend's body model, smoothing, reconnect, store-required blocking and reporting. [S](https://support.google.com/googleplay/android-developer/answer/9876937)

**Already right:** the hunter chases sounds, not players; one noise funnel; saves are seeds plus changes; things are named by where they were built; `_plan()` tells if two phones hold the same building.

## What would change my mind / unknown
- If five solo testers are not frightened, do not add a friend to hide it.
- If pairs stop being afraid by the second visit, stay async.
- If over 40% of real pairs need the relay, use Epic's.
- Not measured: anything on a real phone.
- Not found: how many play these games alone; Epic's own mobile limits.
- DayZ duos: no maker's source on friends. Content Warning: sales only.

## Three ideas nobody asked for
1. **One key.** A shared building has one key, passed between two phones like chess by post. You enter after your friend and read what they did: the open drawer, the wedged door. No live network.
2. **One torch for two.** The pair has one working torch, handed over by hand. It keeps them close, and spares the phone a second shadow light.
3. **It learned your knock.** Friends signal by knocking. After some visits, something knocks back in your rhythm, from a room your friend is not in. No microphone: only stored timings.
