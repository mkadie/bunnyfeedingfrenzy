> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# 🎬 Demo Clip Script — *Bunny Feeding Frenzy*

A ~20-second clip for Reddit / Discord / the forum. Designed for **muted
autoplay**, so all the messaging is in **on-screen captions** — sound is a bonus.
The killer beat is the **tilt-to-aim + "Pew!"** hat moment; lead toward it.

## Specs

- **Length:** ~20s (a 12s cut-down is below).
- **Aspect:** **9:16 vertical** (best for Reddit video / Discord / Shorts). The
  game is *landscape*, so for the gameplay beats either (a) letterbox it in the
  middle with caption space above/below, or (b) use the **stacked layout** —
  player/cap on top, game screen on the bottom — which looks great for the hat
  beat. A simple **16:9 landscape** version also works if that's easier.
- **Frame rate:** 30 fps. **Captions:** large, high-contrast, safe from edges.
- **End card:** title + "testers wanted" + opt-in link/QR.

## Shot list

| Time | Visual | On-screen caption | Audio (optional) |
|------|--------|-------------------|------------------|
| 0:00–0:03 | **Hook.** Gameplay: a carrot arcs out, *feeds* a bunny, bunny floats up smiling, score pops. | **"Feed the bunnies 🥕🐰"** | upbeat music in |
| 0:03–0:07 | Quick montage: feed 2–3 more bunnies, score ticking up; one bunny nearly escapes. | **"…before they hop away!"** | *munch* / *ding* SFX |
| 0:07–0:11 | **The twist.** Fast cuts of the control modes: a finger **tapping** the screen → a **mouse** cursor aiming + click. | **"Play it your way."** | soft whoosh per cut |
| 0:11–0:17 | **Hero shot.** Person wearing the **cap** (or just holding the phone): they **tilt their head/phone** to move the crosshair, then say **"Pew!"** — cut to the screen as the carrot fires and feeds a bunny. Intercut face/cap ↔ game. | **"Tilt to aim. Say 'Pew!' to throw."** then **"Built for any way you can move."** | **unmute here** — the real "Pew!" lands great |
| 0:17–0:20 | **End card.** Title/logo on a clean background. | **"🐰 Bunny Feeding Frenzy** · Free · Android (now testing)<br>**Testers wanted →** `[OPT-IN LINK]`<br>R.O.A.R. · tssfaa.com" | music out |

## 12-second cut-down

1. **0:00–0:03** Hook — feed a bunny, it floats up. Caption: **"Feed the bunnies 🥕"**
2. **0:03–0:09** Hero — tilt + **"Pew!"** fires a carrot. Caption: **"Tilt to aim, say 'Pew!' to throw — play any way you can move."**
3. **0:09–0:12** End card — title + **"Free · Android · testers wanted →** `[OPT-IN LINK]`"

## If filming the hat is hard

Skip the full cap rig and just **hold the phone and tilt it** to aim while saying
"Pew!" — it still shows off tilt + voice. (Settings → CONTROL = Tilt, FIRE =
Voice.) You can add the cap-rig shot later as a v2.

## Capture tips

**Phone gameplay (the game runs landscape):**
```bash
adb shell screenrecord --bit-rate 8000000 /sdcard/bff.mp4   # play, then Ctrl-C
adb pull /sdcard/bff.mp4
```
Rotate/crop to taste in an editor. To also catch the spoken "Pew!", record the
room audio separately (or with the camera) and lay it over.

**The hat/tilt + "Pew!" beat:** film the player with a second phone/camera, then
cut between that and the screen recording. Clap once at the start of both so the
audio/video sync is easy in editing.

**Desktop gameplay (alt source):** OBS Studio, or
`ffmpeg -video_size 1280x960 -f x11grab -i :0 -r 30 bff_desktop.mp4`.

## Notes

- Keep it **honest** — it's an early test build; show real gameplay.
- **Accessibility-respectful:** no "inspiration"/medical framing. The vibe is
  "fun game, plays lots of ways."
- Add **captions/subtitles** for the spoken "Pew!" so it reads while muted.
- Reddit/Discord like **≤ 30s, looping, punchy**; put the hook in the first 2s.

## Ready-made caption files

Drop one of these into your editor (or upload alongside the video) — the cue
timings match the shot list above. Replace `[OPT-IN LINK]` in the last cue first.

- [`demo_captions_20s.srt`](demo_captions_20s.srt) — for the full ~20s clip
- [`demo_captions_12s.srt`](demo_captions_12s.srt) — for the 12s cut-down

If your editor balks at the emoji, just delete them — the timing still works.

---

*Companion docs: [`SEEKING_TESTERS.md`](../SEEKING_TESTERS.md) ·
[`ABOUT.md`](../ABOUT.md) · [`HOW_TO_PLAY.md`](../HOW_TO_PLAY.md)*
