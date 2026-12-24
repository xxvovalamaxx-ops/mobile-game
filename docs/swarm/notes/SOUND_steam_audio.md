# Steam Audio (owner's yes, 25 December 2026)
- **Not used:** `stechyo/godot-steam-audio`. Archived in April 2026, alpha, made for Godot 4.4, its own page says not to ship a game with it.
- **Used:** Valve's own SDK 4.8.1 (Apache-2.0, checksum matches GitHub's), in `D:/GitHub Projects/AFTERWARD builds/_tools/steam-audio-4.8.1/steamaudio` (headers, Windows x64, Android arm64). Not in the repository yet.
- **To build:** a small GDExtension of our own (CMake, godot-cpp for 4.6): one audio effect or stream playback that runs Steam Audio's binaural effect (HRTF) per voice for the creature, steps and doors;
  occlusion and reverb stay ours. An extra (`headphones`), off at first; without the library the game sounds as before. libphonon.so is 21.5 MB, phonon.dll 53 MB: only the binaural part is needed, see whether a smaller own build of the SDK can do it.
- **Missing on this PC:** the Android NDK (Google, through sdkmanager). It is a new install: ask the owner first. The Windows half can be built and heard without it.
- Licences page: Steam Audio notice and Apache-2.0 text.
