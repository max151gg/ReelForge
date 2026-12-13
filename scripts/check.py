"""Check binaries and self-hosted files before starting the studio."""
from importlib.metadata import version
from pathlib import Path
import shutil
import subprocess
import sys

from app.config import ROOT
from engine.captions import font_file


def main():
    missing=[]
    for package in ("fastapi","uvicorn","pydantic","numpy","pillow","openai"):
        print(package,version(package))
    for binary in ("ffmpeg","ffprobe"):
        if not shutil.which(binary):
            missing.append(binary)
        else:
            print(subprocess.check_output([binary,"-version"],text=True).splitlines()[0])
    if not missing:
        for flag,required in (("-filters",(" ass "," xfade "," overlay "," loudnorm "," silencedetect "," astats ")),("-encoders",(" libx264 "," aac "))):
            text=subprocess.check_output(["ffmpeg","-hide_banner",flag],text=True,encoding="utf8",errors="replace")
            missing.extend(k.strip() for k in required if k not in text)
    if not font_file():
        missing.append("Segoe UI Bold or DejaVu Sans Bold")
    for file in ("web/static/studio.js","web/static/studio.css","web/index.html","engine/assets/blue-marble.png"):
        if not (ROOT/file).is_file():
            missing.append(file)
    if sys.platform=="win32":
        query="Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }"
        voices=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",query],capture_output=True,timeout=30)
        print("Speech voices",voices.stdout.decode(errors="replace").strip() or "Check Windows Speech settings. English Flite fallback requires a compatible FFmpeg build.")
    elif not (shutil.which("espeak-ng") or shutil.which("espeak")):
        missing.append("eSpeak NG")
    if missing:
        raise SystemExit("Missing dependencies -- "+", ".join(missing))
    print("Studio files, fonts and FFmpeg capabilities verified.")


if __name__=="__main__":
    main()
