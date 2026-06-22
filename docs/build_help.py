#!/usr/bin/env python3
"""
Generate a single, self-contained help page: docs/help.html

Picture-first ("mostly pictures" for multi-lingual use) with minimal English
captions, branching into the three player interfaces: TILT+VOICE (the hat),
TOUCH, and MOUSE.  All screenshots are embedded as base64 data URIs so the file
is fully portable -- drop it anywhere, open in any browser, wire it to a Help
button.  Re-run this script after changing the screenshots or copy.

    python3 docs/build_help.py
"""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "screenshots")
OUT = os.path.join(HERE, "help.html")


def img(name):
    """Return a base64 data URI for a screenshot."""
    with open(os.path.join(SHOTS, name), "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return "data:image/png;base64," + b64


IMG = {
    "title": img("1_title.png"),
    "action": img("2_play_action.png"),
    "throw": img("6_feed_and_throw.png"),
    "happy": img("4_floating.png"),
    "end": img("5_end.png"),
    "settings": img("7_settings.png"),
    "name": img("8_enter_name.png"),
}

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bunny Feeding Frenzy - How to Play</title>
<style>
  :root {{
    --navy:#2b3550; --navy2:#3a4566; --pink:#e6398b; --sky:#b8d6e8;
    --green:#6ab04c; --carrot:#e8862e; --yellow:#f2c12e; --ink:#1d2333;
  }}
  * {{ box-sizing:border-box; }}
  body {{
    margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;
    color:#1d2333; background:#eaf2f8; line-height:1.4;
  }}
  .wrap {{ max-width:880px; margin:0 auto; padding:16px; }}
  header {{ text-align:center; padding:18px 12px 6px; }}
  h1 {{ font-size:2.0rem; margin:.2em 0 .1em; color:var(--pink); letter-spacing:1px; }}
  h1 .sub {{ display:block; color:var(--navy); font-size:1.1rem; letter-spacing:0; }}
  .badge {{
    display:inline-block; background:var(--navy); color:#fff; border-radius:999px;
    padding:7px 16px; font-size:.86rem; margin-top:8px;
  }}
  h2 {{
    font-size:1.35rem; margin:30px 0 10px; color:var(--navy);
    border-bottom:4px solid var(--sky); padding-bottom:6px;
  }}
  img.shot {{
    width:100%; height:auto; border-radius:12px; display:block;
    box-shadow:0 4px 14px rgba(20,30,60,.18); image-rendering:pixelated;
  }}
  figure {{ margin:0 0 6px; }}
  figcaption {{ text-align:center; font-size:1.0rem; color:#3a4566; margin-top:6px; }}
  .flow {{
    display:flex; align-items:center; justify-content:center; gap:10px;
    font-size:2.2rem; flex-wrap:wrap; margin:12px 0;
  }}
  .flow .lbl {{ font-size:.95rem; color:var(--navy); }}
  .flow .step {{ display:flex; flex-direction:column; align-items:center; min-width:90px; }}
  .arrow {{ font-size:1.8rem; color:var(--pink); }}
  /* control cards */
  .cards {{ display:grid; grid-template-columns:1fr; gap:14px; }}
  @media(min-width:680px) {{ .cards {{ grid-template-columns:1fr 1fr 1fr; }} }}
  .card {{
    background:#fff; border-radius:16px; padding:16px; text-align:center;
    box-shadow:0 3px 10px rgba(20,30,60,.12); border-top:8px solid var(--sky);
  }}
  .card.hat {{ border-top-color:var(--pink); }}
  .card.touch {{ border-top-color:var(--green); }}
  .card.mouse {{ border-top-color:var(--carrot); }}
  .card .big {{ font-size:3rem; line-height:1.1; }}
  .card h3 {{ margin:8px 0 4px; font-size:1.15rem; }}
  .card .do {{ font-size:1.0rem; color:#333; }}
  .card .do b {{ color:var(--pink); }}
  .tag {{
    display:inline-block; font-size:.72rem; background:var(--pink); color:#fff;
    border-radius:999px; padding:2px 10px; margin-bottom:6px; letter-spacing:.5px;
  }}
  /* numbered steps */
  ol.steps {{ list-style:none; padding:0; margin:0; }}
  ol.steps li {{
    display:flex; gap:14px; align-items:center; background:#fff; border-radius:14px;
    padding:12px 14px; margin-bottom:12px; box-shadow:0 2px 8px rgba(20,30,60,.10);
  }}
  ol.steps .n {{
    flex:0 0 auto; width:40px; height:40px; border-radius:50%; background:var(--pink);
    color:#fff; font-weight:bold; font-size:1.3rem; display:flex; align-items:center;
    justify-content:center;
  }}
  ol.steps .ic {{ font-size:2rem; flex:0 0 auto; width:46px; text-align:center; }}
  ol.steps .tx {{ font-size:1.05rem; }}
  .note {{
    background:#fff7e6; border-left:6px solid var(--yellow); border-radius:8px;
    padding:12px 14px; margin:12px 0; font-size:.98rem;
  }}
  .about {{
    background:var(--navy); color:#eaf2f8; border-radius:16px; padding:18px 20px;
    margin-top:28px; font-size:.98rem;
  }}
  .about h2 {{ color:#fff; border-color:#4a5680; margin-top:0; }}
  .about b {{ color:var(--yellow); }}
  footer {{ text-align:center; color:#5a6680; font-size:.9rem; padding:22px 12px 30px; }}
  footer a {{ color:var(--pink); text-decoration:none; }}
  .two {{ display:grid; grid-template-columns:1fr; gap:14px; }}
  @media(min-width:620px) {{ .two {{ grid-template-columns:1fr 1fr; }} }}
</style>
</head>
<body>
<div class="wrap">

  <header>
    <h1>&#128048;&#129365; Bunny Feeding Frenzy<span class="sub">How to Play</span></h1>
    <div class="badge">&#9855; A special-needs input-device <b>trainer &amp; demo</b> &middot; R.O.A.R. / TSSFAA.com</div>
    <figure style="margin-top:14px">
      <img class="shot" alt="Title screen" src="{title}">
    </figure>
  </header>

  <h2>&#127919; The goal</h2>
  <figure>
    <img class="shot" alt="Bunnies on the field, carrots flying" src="{action}">
  </figure>
  <div class="flow">
    <span class="step"><span>&#129365;</span><span class="lbl">Throw a carrot</span></span>
    <span class="arrow">&#10142;</span>
    <span class="step"><span>&#128048;</span><span class="lbl">Feed a bunny</span></span>
    <span class="arrow">&#10142;</span>
    <span class="step"><span>&#128522;</span><span class="lbl">Score!</span></span>
  </div>
  <p style="text-align:center;font-size:1.05rem">Feed the bunnies <b>before they hop off the screen.</b></p>

  <h2>&#127918; Choose how YOU play</h2>
  <p style="text-align:center">Pick your <b>control</b> in <b>Settings</b> &mdash; tap <b>CONTROL</b> (aim) and <b>FIRE</b> (throw).</p>
  <figure>
    <img class="shot" alt="Settings screen: Control = Mouse/Touch/Tilt, Fire = Tap/Hold/Voice/Auto" src="{settings}">
  </figure>

  <div class="cards">
    <div class="card hat">
      <div class="tag">HAT or PHONE</div>
      <div class="big">&#129506;&#128241; &#8596;&#65039; &#128483;&#65039;</div>
      <h3>Tilt + &ldquo;Pew&rdquo;</h3>
      <p class="do"><b>Tilt</b> your head or phone to aim<br><b>Say &ldquo;Pew!&rdquo;</b> to throw</p>
      <p style="font-size:.8rem;color:#777">Settings: CONTROL = <b>Tilt</b>, FIRE = <b>Voice</b></p>
    </div>
    <div class="card touch">
      <div class="tag">PHONE / TABLET</div>
      <div class="big">&#128072;&#129365;</div>
      <h3>Touch</h3>
      <p class="do"><b>Tap</b> the screen where you want the carrot to land</p>
      <p style="font-size:.8rem;color:#777">Settings: CONTROL = <b>Touch</b></p>
    </div>
    <div class="card mouse">
      <div class="tag">COMPUTER</div>
      <div class="big">&#128433;&#65039;&#129365;</div>
      <h3>Mouse</h3>
      <p class="do"><b>Move</b> to aim<br><b>Click</b> to throw</p>
      <p style="font-size:.8rem;color:#777">Settings: CONTROL = <b>Mouse</b></p>
    </div>
  </div>

  <h2>&#129365; Playing</h2>
  <ol class="steps">
    <li><span class="n">1</span><span class="ic">&#127919;</span><span class="tx"><b>Aim</b> at a bunny (the red crosshair shows where).</span></li>
    <li><span class="n">2</span><span class="ic">&#129365;</span><span class="tx"><b>Throw</b> a carrot &mdash; lead a hopping bunny, the carrot arcs as it flies.</span></li>
    <li><span class="n">3</span><span class="ic">&#128522;</span><span class="tx"><b>Fed!</b> The bunny munches and floats up happy. You score.</span></li>
    <li><span class="n">4</span><span class="ic">&#9888;&#65039;</span><span class="tx">If a bunny reaches the far side it <b>escapes</b> &mdash; you lose a carrot &#129365; (a life).</span></li>
  </ol>
  <div class="two">
    <figure><img class="shot" alt="Throwing a carrot at a bunny" src="{throw}"><figcaption>&#129365; Throw to feed</figcaption></figure>
    <figure><img class="shot" alt="A fed bunny floating up smiling" src="{happy}"><figcaption>&#128522; Fed &amp; happy</figcaption></figure>
  </div>
  <div class="note">&#129365;&#129365;&#129365; The carrots at the <b>top-right</b> are your lives. Lose <b>3</b> and it&rsquo;s game over.</div>

  <h2>&#127942; High scores</h2>
  <div class="two">
    <figure><img class="shot" alt="Game over and high score table" src="{end}"></figure>
    <figure><img class="shot" alt="Enter your initials" src="{name}"><figcaption>Beat a top score? Enter your initials.</figcaption></figure>
  </div>
  <div class="note">&#128241; On a phone the keyboard pops up automatically. Otherwise type your letters, then <b>SAVE</b>.</div>

  <div class="about">
    <h2>&#127891; About this trainer</h2>
    <p>This game is a <b>demonstration &amp; training tool for special-needs input devices</b>,
    made by an input-device trainer at <b>R.O.A.R.</b> (TSSFAA.com).</p>
    <p>The backstory: the trainer needed a baseball cap to <b>zip-tie a Sip-&rsquo;n&rsquo;-Puff and a
    motion sensor (IMU)</b> onto. While browsing a second-hand shop he spotted a knock-off
    <b>&ldquo;Duck Hunt&rdquo;</b> cap &mdash; and a Duck-Hunt-inspired game became the perfect way to
    demonstrate tilt-to-aim and &ldquo;Pew&rdquo;-to-fire on the hat rig. &#127907;&#129365;</p>
  </div>

  <footer>
    <b>R.O.A.R.</b> &mdash; Giving everyone a voice &middot; <a href="https://tssfaa.com">TSSFAA.com</a>
  </footer>

</div>
</body>
</html>
"""


def main():
    html = HTML.format(**IMG)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    kb = os.path.getsize(OUT) / 1024
    print("wrote %s (%.0f KB, self-contained)" % (OUT, kb))


if __name__ == "__main__":
    main()
