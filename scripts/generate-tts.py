#!/usr/bin/env python3
"""
SciMotion TTS Generator — Azure Speech Service
Generates per-scene MP3 audio + manifest.json with durations.

Usage:
  1. Edit the `scenes` list below with your narration text
  2. Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION env vars (or edit defaults)
  3. Run: python generate-tts.py

Output: audio/scene01.mp3 ... sceneNN.mp3 + audio/manifest.json
"""
import os
import json
import subprocess
import sys

try:
    import azure.cognitiveservices.speech as speechsdk
except ImportError:
    print("Install azure-cognitiveservices-speech: pip install azure-cognitiveservices-speech")
    sys.exit(1)

OUTPUT_BASE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(OUTPUT_BASE, "audio")

# ─── Config (override via env vars) ───
SPEECH_KEY = os.environ.get("AZURE_SPEECH_KEY", "YOUR_KEY_HERE")
SPEECH_REGION = os.environ.get("AZURE_SPEECH_REGION", "southeastasia")

VOICE = "zh-CN-YunjianNeural"
STYLE = "narration-relaxed"
STYLE_DEGREE = "1.7"
RATE = "+15%"
PITCH = "+0st"
VOLUME = "+50%"

# ─── Scenes: edit this list ───
scenes = [
    {"id": "scene01", "label": "Hook", "text": "YOUR NARRATION TEXT HERE"},
    # Add more scenes...
]

SSML_TEMPLATE = '''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
    xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="zh-CN">
  <voice name="{voice}">
    <mstts:express-as style="{style}" styledegree="{degree}">
      <prosody rate="{rate}" pitch="{pitch}" volume="{volume}">
        {text}
      </prosody>
    </mstts:express-as>
  </voice>
</speak>'''

def generate():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if SPEECH_KEY == "YOUR_KEY_HERE":
        print("❌ Set AZURE_SPEECH_KEY env var or edit the script")
        sys.exit(1)

    speech_config = speechsdk.SpeechConfig(subscription=SPEECH_KEY, region=SPEECH_REGION)
    speech_config.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Audio48Khz192KBitRateMonoMp3
    )

    print(f"🎙️ {VOICE} | {STYLE} degree={STYLE_DEGREE} rate={RATE}\n")

    manifest = {}
    for scene in scenes:
        mp3_path = os.path.join(OUTPUT_DIR, f"{scene['id']}.mp3")
        audio_config = speechsdk.audio.AudioOutputConfig(filename=mp3_path)
        synthesizer = speechsdk.SpeechSynthesizer(
            speech_config=speech_config, audio_config=audio_config
        )

        ssml = SSML_TEMPLATE.format(
            voice=VOICE, style=STYLE, degree=STYLE_DEGREE,
            rate=RATE, pitch=PITCH, volume=VOLUME, text=scene['text']
        )
        result = synthesizer.speak_ssml_async(ssml).get()

        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            probe = subprocess.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", mp3_path],
                capture_output=True, text=True
            )
            duration = float(probe.stdout.strip())
            manifest[scene['id']] = {
                "label": scene.get('label', scene['id']),
                "text": scene['text'],
                "duration": round(duration, 2),
                "mp3": f"{scene['id']}.mp3"
            }
            print(f"  ✅ {scene['id']}: {duration:.2f}s")
        else:
            c = result.cancellation_details
            print(f"  ❌ {scene['id']}: {c.reason} — {c.error_details}")

    manifest_path = os.path.join(OUTPUT_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    total = sum(v['duration'] for v in manifest.values())
    print(f"\n📋 Manifest: {manifest_path}")
    print(f"🎬 Total: {total:.1f}s ({total/60:.1f} min)")

if __name__ == "__main__":
    generate()
