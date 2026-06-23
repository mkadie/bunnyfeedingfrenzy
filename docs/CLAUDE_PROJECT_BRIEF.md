# Project Brief — *Bunny Feeding Frenzy* tester-recruitment campaign

*Paste this whole file into a Claude.ai chat to give it full context, then ask it
to draft posts, replies, FAQs, etc. It's self-contained.*

---

## What the game is (one paragraph)

*Bunny Feeding Frenzy* is a cute, 16-bit-style arcade game (Duck-Hunt-inspired):
bunnies hop across a field and the player throws carrots to feed them before they
escape. It doubles as an **accessibility demonstrator** — the same game is playable
by mouse, touchscreen tap, **head/phone tilt + a "Pew!" voice trigger**, or
switch/dwell/auto-fire. It's a **demonstration & training tool for special-needs
input devices**, made by an input-device trainer at **R.O.A.R. (tssfaa.com)**,
whose tagline is *"Giving everyone a voice."* Built in Python/pygame; runs on
Android (now in Google Play testing) and Windows/Linux/Mac; an RP2350 handheld port
is planned.

**Origin story (good color for posts):** the trainer needed a baseball cap to
zip-tie a Sip-'n'-Puff and an IMU motion sensor onto; spotted a knock-off "Duck
Hunt" cap at a thrift shop; and built a Duck-Hunt-style game as the demonstrator.

## Who we want / the ask

- **Goal:** recruit testers for the **Google Play closed/internal test** so the app
  can progress toward production. Google requires a cohort of testers to stay opted
  in for ~14 days.
- **Ideal testers:** anyone with a modern Android device; **especially people who
  use or are interested in assistive/adaptive input** (the core audience).
- **What testers do:** opt in via a Play link, install, play a few rounds, and
  report: does it install/run, how the controls feel, anything confusing or buggy,
  accessibility ideas.

## Channels to target

- **Reddit** — e.g. accessibility, assistive-tech, gamedev/playtesting, indie-game,
  and disability-gaming communities (let Claude suggest specific subreddits and
  tailor tone + flair to each; respect each sub's self-promo rules).
- **Adafruit forum** / maker communities — lead with the hardware angle (IMU tilt,
  Sip-'n'-Puff, RP2350 plans).
- **Discord** — short, punchy one-liners; accessibility / adaptive-gaming / maker
  servers.

## Tone & messaging

- Warm, humble, concrete. Lead with the playful hook (feed bunnies with carrots),
  then the accessibility mission, then the ask.
- Emphasize **free, no ads, no data grab**, quick to help.
- **Accessibility-respectful language:** person-first, no "inspiration" framing, no
  medical or therapeutic *claims*. It's a demo/training/fun tool, not a medical
  device.
- Don't overpromise (it's an early test build). Invite honest feedback.
- Always include a clear call-to-action + the opt-in link + a contact.

## Placeholders to fill before posting

- `[OPT-IN LINK]` — the Google Play internal/closed-test join URL.
- `[CONTACT]` — how testers reach the developer (reply / DM / email).
- Optional: a short demo GIF or 2-3 screenshots (very effective on Reddit/Discord).

## Facts sheet (keep claims accurate)

- Name: **Bunny Feeding Frenzy** · Maker: **R.O.A.R.**, https://tssfaa.com
- Android package: `com.tssfaa.bunnyfeedingfrenzy`
- Platforms: Android (in testing), Windows/Linux/Mac desktop; RP2350 planned.
- Controls: mouse (move+click), touch (tap-to-throw), tilt (head/phone IMU) + voice
  ("Pew!"); accessibility fire modes: dwell, single button/switch, auto-fire.
- Features: 5 difficulty levels, optional gentler "assistive" pace + "close-enough"
  aim assist, optional advanced bunnies with cloud power-ups (carrot Rain, Sleep
  freeze), local high-score table per control style.
- Status (as of this brief): signed build **versionCode 6** verified; spec bumped
  to **7** for the next upload; in Google Play internal testing.

## Suggested things to ask Claude.ai for

- Tailored posts per subreddit/forum/Discord (with title + body + flair).
- A short FAQ / canned replies for common tester questions.
- A 2–3 sentence app-store "what's new in this test" note.
- A friendly DM template for following up with people who express interest.
- Refinements to the demo clip (see `docs/DEMO_CLIP_SCRIPT.md`).

*(Companion docs in the repo: `ABOUT.md`, `SEEKING_TESTERS.md`, `HOW_TO_PLAY.md`,
`docs/DEMO_CLIP_SCRIPT.md`.)*
