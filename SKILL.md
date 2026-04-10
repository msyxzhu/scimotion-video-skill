---
name: scimotion-video
description: |
  Create animated science explainer videos from text scripts using HTML5/GSAP/SVG animations with TTS narration. 
  Produces 1920×1080 horizontal MP4 videos (1.5–4 min) with hand-drawn sketch-style SVG illustrations, 
  draw-on stroke animations, and synchronized Chinese TTS (Azure Speech Service).
  
  Use when: (1) creating science/knowledge explainer animations, (2) turning a script/outline into an animated video,
  (3) making educational content with narration + visuals, (4) building GSAP+SVG animation pages with TTS sync.
  
  Triggers: "make a video", "create an animation", "science explainer", "科普动画", "做视频", "做动画",
  "explainer video", "animated explainer", "SciMotion", "雾象".
---

# SciMotion Video — Science Explainer Animation Skill

Create production-ready animated science explainer videos from plain text.

**Pipeline:** Script → TTS Audio → HTML Animation → MP4 Render

## Quick Start

```
1. Write scene scripts (narration + visual descriptions)
2. Run scripts/generate-tts.py → audio/*.mp3 + manifest.json
3. Build animation.html (GSAP timeline synced to manifest)
4. Run scripts/render.js → output/final.mp4
```

## Video Spec

| Item | Standard |
|------|----------|
| Resolution | 1920×1080 horizontal 16:9 |
| Frame rate | 30fps |
| Codec | H.264, CRF 20, yuv420p |
| Duration | 1.5–4 minutes |
| Max size | 20MB |
| Background | Dark: `#0a0a1a`, Paper: `#f5f0e8` gradient |

## TTS Configuration

Azure Speech Service with SSML:

| Param | Value |
|-------|-------|
| Voice | zh-CN-YunjianNeural |
| Style | narration-relaxed |
| Style Degree | 1.7 |
| Rate | +15% |
| Pitch | +0st |
| Volume | +50% |
| Format | MP3 48kHz 192kbps |

The TTS script generates `manifest.json` — this is the **single source of truth** for all timing.

## Project Structure

```
project-dir/
├── audio/
│   ├── scene01.mp3 ... scene10.mp3
│   └── manifest.json          ← timing source of truth
├── animation.html              ← GSAP + SVG animation
├── generate-tts.py             ← Azure TTS generator  
├── render.js                   ← Puppeteer screencast renderer
└── output/
    └── final.mp4
```

## Step 1: Script

Each scene needs:
- **Narration text** (口语化, ~3.5 chars/sec)
- **Visual description** (specific enough to build SVG + animation)
- **Mood/pace** (fast/medium/slow)

Target: 8–10 scenes, 420–840 chars total narration for 2–4 min video.

See [references/copywriting.md](references/copywriting.md) for script methodology (hooks, structure, pacing).

## Step 2: Generate TTS

```bash
python generate-tts.py
```

Uses `scripts/generate-tts.py` as template. Edit the `scenes` array with your narration text.

**Output:** `audio/manifest.json` with per-scene durations — all animation timing derives from this.

Requirements: `pip install azure-cognitiveservices-speech`

Azure credentials must be set (key + region). See script for env vars.

## Step 3: Build Animation HTML

### Template

Use `assets/animation-template.html` as starting point. It includes:
- Space/click-to-play trigger
- Subtitle system
- GSAP timeline with audio sync
- `?render` mode for Puppeteer
- Progress bar

### Timeline Construction

Calculate scene start times from manifest:

```javascript
const GAP = 0.8; // transition gap between scenes
let t = 0;
for (const scene of scenes) {
  scene.start = t;
  t += scene.duration + GAP;
}
```

### Animation Rules — "2-Second Rule"

**No static frame may last longer than 2 seconds.** Always have motion:

| Element Type | Animation |
|-------------|-----------|
| SVG shapes | draw-on (strokeDashoffset) |
| Text | Fade in / typewriter / bounce |
| Emphasis | Scale pulse with `back.out(1.7)` |
| Idle | Breathing (scale 0.98–1.02), floating particles |
| Transitions | Fade 0.5–0.8s between scenes |

### SVG Style

- `viewBox="0 0 100 100"`, pure stroke, no fill
- `stroke-width: 2–2.5`, `stroke-linecap/linejoin: round`
- Hand-drawn sketch feel, simple lines
- `currentColor` for stroke, themed via CSS color

### Color Palette

| Use | Color |
|-----|-------|
| Accent/title | `#e53e3e` |
| Positive | `#22c55e` |
| Negative | `#ef4444` |
| Neutral | `#4a5568` |
| Info | `#3b82f6` |
| Gold/money | `#eab308` |
| Dark bg | `#0a0a1a` |

### Subtitle Bar

- Bottom center, 60px from bottom
- `font-size: 36px`, white, `z-index: 200`
- Semi-transparent black backdrop with blur

### Required HTML Attributes

```html
<html lang="zh-CN" translate="no">
<meta name="google" content="notranslate">
<meta name="viewport" content="width=1920">
```

## Step 4: Render to MP4

```bash
node render.js
```

Uses `scripts/render.js`. Pipeline:
1. Puppeteer `headless: 'new'` + viewport 1920×1080
2. Load `animation.html?render` (auto-play, no UI)
3. `page.screencast()` → WebM
4. ffmpeg WebM → MP4 (H.264)
5. Concatenate scene audio with 0.8s gaps
6. Merge video + audio with `-shortest`

Requirements: `puppeteer`, `ffmpeg`

## Checklist Before Render

- [ ] 1920×1080 horizontal
- [ ] No static frame > 2s
- [ ] All elements have enter/exit animations
- [ ] Subtitles sync with narration
- [ ] Scene transitions have fade (≥0.5s)
- [ ] Total duration 1.5–4 min
- [ ] File ≤ 20MB
- [ ] `translate="no"` + `notranslate` meta

## References

- [references/copywriting.md](references/copywriting.md) — Script writing methodology (hooks, narrative structures, pacing)
- [references/video-standard.md](references/video-standard.md) — Full video production standard with known pitfalls
