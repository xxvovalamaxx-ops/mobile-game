# 14. Traces: how a home says who lived there

## The answer
1. Simulate the **facts** without limit. Never generate a **sentence**. People write every sentence; the facts choose which one lies where.
2. That is enough. At 10 minutes and 2 sentences a home, 20 hours is 240 sentences. A pool of 1,200, each dealt once, lasts 100 hours. **[C]**
3. No language model on the phone, and none as author. As a fact-checker at the desk: yes.
4. Handwriting, drawings and voices come from volunteers, stored as pen strokes and short clips. Photographs: shoot our own, then really rot the prints.
5. About 20 MB in all, plus 7 MB per extra language. **[C]**

**Collision:** "infinite, nothing scripted" against "rings true". Lives can be infinite. Good sentences cannot.

## What I found
**Repetition betrays the machine, not one text.**
- Readers told AI poems from human ones 46.6% of the time, below chance. **[S]** [Porter](https://pmc.ncbi.nlm.nih.gov/articles/PMC11564748)
- But across 20,000 stories by four models, 11 words turn up in 88.3%: Elias, Mara, Elara, lighthouses, clockmakers. **[S]** [Cornell](https://arxiv.org/abs/2605.26492)
- Shadows of Doubt mail-merged scripted diaries and letters **[S]** [Edge, pre-alpha](https://www.pressreader.com/australia/edge/20201231/283940295295493), then had to make one note, "Watch your back, rat", rarer. **[S]** [patch](https://steamdb.info/patchnotes/18749162) A player counts six or so handwritings. **[S]** [Steam](https://steamcommunity.com/app/986130/discussions/0/3829791550544041517/) A modder had to add traceable relationships. **[R]** [mod](https://github.com/benjahirsh/SODMotives)
- Emily Short: generated text works when tied to something in the game. **[S]** [blog](https://emshort.blog/2016/09/21/bowls-of-oatmeal-and-text-generation/)
- The Last of Us: the team handwrote Ish's letters; coworkers' children gave drawings. **[S]** [GamesRadar](https://www.gamesradar.com/some-the-last-of-us-collectible-letters-were-handwritten-by-the-dev-team)

**Models on phones: no.**
- Gemini Nano: 140 million devices **[S]** [Google](https://android-developers.googleblog.com/2026/07/android-on-device-inference.html), under 6% of 2019's 2.5 billion Androids. **[C]** [count](https://www.gsmarena.com/25_billion_devices_are_now_running_android-news-36945.php) Apple's needs an iPhone 15 Pro **[S]** [blog](https://dev.to/jovan_chan_9500711396d4e6/apple-foundation-models-for-developers-in-2026-on-device-swift-ai-xcode-263-agentic-coding-and-1gpa); our target is a 12.
- Shipping our own (Gemma 4 E2B): 2.58 GB, about 20 tokens a second on an S26 Ultra. **[S]** [Google](https://developers.google.com/edge/litert-lm/models/gemma-4)
- A developer reports Apple's model refusing to sort harmless text about grief. **[S]** [forum](https://developer.apple.com/forums/thread/857739) Every home here is that.
- Two phones would write two texts, so a friend's "same building" would differ. **[J]**

**Players and stores.** 63% of gamers chose the most negative answer on AI in games. **[S]** [Quantic](https://quanticfoundry.com/2025/12/18/gen-ai/) Chatbot text on one background screen, plus AI translation, made The Alters a scandal. **[S]** [PC Gamer](https://www.pcgamer.com/games/adventure/spitting-in-the-face-of-your-international-audience-the-alters-caught-using-generative-ai-for-background-text-and-translations-despite-not-disclosing-such-on-steam) Steam wants AI content made beforehand declared. **[S]** [Steamworks](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) Google Play wants in-app reporting for live AI text. **[S]** [policy](https://support.google.com/googleplay/android-developer/answer/14094294)

**Handwriting.** The best-known open model learned from non-commercial data. **[S]** [IAM](https://fki.tic.heia-fr.ch/databases/iam-on-line-handwriting-database) Fonts fail on languages: of 356 handwriting families in Google Fonts, 15 have Cyrillic, 5 Greek, 4 Hebrew, 1 Arabic. **[R, counted]** [repo](https://github.com/google/fonts) Real pen data needs about 12 points a letter. **[C, measured]**

**Photographs.** Fortepan holds over 100,000, many from discarded family albums, CC BY-SA. **[S]** [about](https://fortepan.hu/en/about-us) But copyright does not clear the person in the picture; that falls on us. **[S]** [Library of Congress, archived](https://webarchive.library.unt.edu/web/20201218012520/http://lcweb2.loc.gov/ammem/copothr.html) A real family cast as a monster's is wrong anyway. **[J]**

**Survival.** Pencil is stable, dye inks fade. **[S]** [Illinois](https://psap.library.illinois.edu/format-id-guide/inkothermedia) Thermal copies start fading within five years **[S]** [Illinois](https://psap.library.illinois.edu/advanced-help/paper-unbound-officecopy-thermal): old receipts are blank. Mould eats photographs' gelatin. **[S]** [FilmCare](https://www.filmcare.org/vd_mold.php)

## What it means for AFTERWARD
**The register.** Per quarter 80 homes, 200 people (Talk of the Town also ran about 200 **[S]** [paper](https://cdn.aaai.org/ojs/12825/12825-52-16341-1-2-20201228.pdf)). Each has kin, job, school, illness, debts, habits, a hand, a plan for the last day.

**Twenty traces.** "Hand" = letters from 24 volunteers, 3 alphabets, 0.8 MB, shared by all. **[C]** Counts are targets. **[J]**

|Trace|Facts|Drawn as|Variants|
|---|---|---|---|
|Shopping list|household, illness, guest|hand|endless|
|Calendar|birthdays, shifts|print, hand|endless|
|Height marks|children's growth|cuts, pencil|endless|
|Doorbell|names, divorce, lodger|tape over pen|400 names|
|Phone numbers|kin, doctor|pencil on wall|endless|
|Medicine box|illness, carer|label, hand|60|
|Bills|money|typed form|endless|
|Owner's marks|owner, borrower|scratch, stitch|endless|
|Wear|who sat where|mask|endless|
|Photo backs|names, place|pencil|100|
|Fridge note|who is out|hand|200|
|Letter page|distant kin|hand|150|
|Postcard|trip|photo, hand|100|
|Exercise book|child, teacher|two hands|150|
|Recipe|mother's line|two hands|80|
|Stairwell notice|quarrels|2 to 4 hands|80|
|Child's drawing|family, who is missing|children's strokes, 0.2 MB|endless|
|Photograph|ages, occasion|300 pictures, 7.5 MB|× damage|
|Answering machine|kin, job|clips, 4.8 MB|200|
|Cassette label|love, habit|hand|140|

Paper scans add 4 MB; 1,200 lines recorded whole, 2.4 MB. Sums: photo 512 × 384 at 1 bit a pixel; clip 8 s at 24 kbit/s; letters 110 signs × 4 versions × 26 bytes. The first nine hardly need translating: lean on them. A tap shows plain type.

**The rule for sentences**
- Written to someone who already knows. Three lines, 25 words at most.
- One thing, one number. No feelings named, no end of the world.
- The other half is in the room, not on the paper.
- Names carry their case forms per language. Phone numbers come from [ranges kept for drama](https://www.ofcom.org.uk/phones-and-broadband/phone-numbers/numbers-for-drama).
- Read once, never dealt again.

**Twelve examples.** A model wrote these: briefs for a human writer, not final text.
1. *Pot lid:* Soup is for TODAY. The other pot is the dog's.
2. *Wall:* Dr Weiss 496 0142. Dr Weiss at home (only if blue)
3. *Calendar:* 9th, 10:40, gate 2. Take his good coat and a belt.
4. *Cupboard door:* Sugar, 2 cups, third floor, 14/3. Again 2/4. Again.
5. *Recipe, third floor:* 2 cups sugar (downstairs). Do not open the oven. I said do not.
6. *Exercise book:* On Sunday we saw Grandad. He thought I was Peter. I said yes. *Red ink:* Good. Watch your commas.
7. *Photo back:* The lake, year of the wasps. Me, Ilse, Ilse's mistake.
8. *Machine:* It's me. Nothing's wrong. Ring when you're up. But nothing's wrong.
9. *Letter:* You ask if I still have the green chair. I do. Nobody sits in it, if that is what you are asking.
10. *Stairwell:* Whoever feeds the pigeons: STOP. *Other hand:* They were here before you, Mr Toth.
11. *Medicine:* Morning white. Evening white and half a pink. If she spits it out, jam.
12. *Cassette:* ~~Concert, DO NOT TAPE OVER~~ sorry. It's me reading Gran the paper.

**By hand, always:** every sentence with a verb, everything spoken, anything on death, love or a child. The machine fills lists, names, dates, numbers. 18,000 words is 30 days at 40 lines a day. **[C]**

**"Wait, I know this person"** **[J]**
- Twelve people per quarter each leave five traces in four homes.
- Every link shows from both ends, never in the same words (4 and 5).
- Each has a handle that is not a name: a misspelling, a dog, a cough on tape.
- Names change with the speaker: Magda, Mrs Halmos, "the one on the third".
- One link lies within two homes; their own home comes last. No log: hold two papers side by side.
- The waiting child too: in a teacher's register, in a complaint about humming on the stairs.

**Fix first:** DESIGN.md says a hundred years on, stopped fifty years ago: about 2076. **[C]** Nobody has cassettes then. Never print a year; every calendar stops on the same day.

## What would change my mind / unknown
- Test: 10 real found notes, 10 ours, 10 a model's. If ten readers cannot sort them, I am wrong about models.
- Not found: how many notes phone players read. Short's and Qud's own texts were blocked.
- Owner: does the AI lock cover words and voices? I say yes.

## Three ideas nobody asked for
1. **Raking torch.** Ink fades, the groove stays. Lay the beam flat across a blank pad and the last note appears. Strokes already give the relief.
2. **Borrowed things.** Pans, ladders and books carry their owner's mark. Bring one back and that home changes. Loot gets an address.
3. **Rot day.** Forty volunteers, signed releases, one day of family snapshots. Bury the prints in wet leaves, scan them weekly (masks on: mould). Real damage, no AI, faces mostly gone.
