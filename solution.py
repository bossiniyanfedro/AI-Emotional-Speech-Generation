#!/usr/bin/env python3

import argparse
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional, List


SUPPORTED_STYLES = {
    "neutral": {"rate": 200, "volume": 1.0},
    "enthusiastic": {"rate": 240, "volume": 1.0},
    "sad": {"rate": 160, "volume": 0.9},
}


def is_macos() -> bool:
    return platform.system().lower() == "darwin"


def synthesize_macos_say(text: str, out_wav_path: Path, style: str, voice: Optional[str]) -> None:
    # Outputs AIFF
    # Convert to WAV with afconvert
    say_path = shutil.which("say")
    afconvert_path = shutil.which("afconvert")
    if not say_path or not afconvert_path:
        raise RuntimeError("macOS 'say' or 'afconvert' not found on PATH.")

    style_cfg = SUPPORTED_STYLES.get(style, SUPPORTED_STYLES["neutral"])
    rate = int(style_cfg["rate"])  # words per minute

    with tempfile.TemporaryDirectory() as tmpdir:
        aiff_path = Path(tmpdir) / "tts.aiff"
        # Build
        cmd = [say_path, "-r", str(rate), "-o", str(aiff_path)]
        if voice:
            cmd.extend(["-v", voice])
        cmd.append(text)

        # Run
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"say failed: {proc.stderr.strip()}")

        # Convert to WAV 16-bit LE PCM
        convert_cmd = [
            afconvert_path,
            str(aiff_path),
            str(out_wav_path),
            "-f",
            "WAVE",
            "-d",
            "LEI16",
        ]
        proc2 = subprocess.run(convert_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc2.returncode != 0:
            raise RuntimeError(f"afconvert failed: {proc2.stderr.strip()}")


def synthesize_pyttsx3(text: str, out_wav_path: Path, style: str, voice: Optional[str]) -> None:
    try:
        import pyttsx3  
    except Exception as e:
        raise RuntimeError(
            "pyttsx3 is required for non-macOS synthesis. Install with: pip install pyttsx3"
        ) from e

    style_cfg = SUPPORTED_STYLES.get(style, SUPPORTED_STYLES["neutral"])
    engine = pyttsx3.init()
    # Configure voice if provided
    if voice:
        try:
            for v in engine.getProperty("voices"):
                if voice.lower() in (v.name or "").lower():
                    engine.setProperty("voice", v.id)
                    break
        except Exception:
            pass
    # Configure rate/volume
    try:
        engine.setProperty("rate", int(style_cfg["rate"]))
        engine.setProperty("volume", float(style_cfg["volume"]))
    except Exception:
        pass

    # Save to file
    engine.save_to_file(text, str(out_wav_path))
    engine.runAndWait()


def validate_args(text: str, out_path: str, style: str) -> Path:
    if not isinstance(text, str) or len(text.strip()) == 0:
        raise ValueError("Text must be a non-empty string.")
    out = Path(out_path).expanduser().resolve()
    if out.suffix.lower() != ".wav":
        raise ValueError("Output file must have .wav extension.")
    out.parent.mkdir(parents=True, exist_ok=True)
    if style not in SUPPORTED_STYLES:
        raise ValueError(f"Unsupported style '{style}'. Choose from: {', '.join(SUPPORTED_STYLES)}")
    return out


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Simple Emotional TTS Prototype → WAV")
    parser.add_argument("text", type=str, help="Input text to synthesize")
    parser.add_argument("out_wav", type=str, help="Path to output .wav file")
    parser.add_argument(
        "--style",
        type=str,
        default="neutral",
        choices=list(SUPPORTED_STYLES.keys()),
        help="Speaking style",
    )
    parser.add_argument(
        "--voice",
        type=str,
        default=None,
        help="Voice name hint (system dependent). Example on macOS: 'Samantha'",
    )
    parser.add_argument(
        "--backend",
        type=str,
        default=None,
        choices=["auto", "mac_say", "pyttsx3"],
        help="Force backend. Default auto selects mac_say on macOS, otherwise pyttsx3.",
    )

    args = parser.parse_args(argv)

    try:
        out_wav_path = validate_args(args.text, args.out_wav, args.style)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    backend = args.backend or "auto"
    try:
        if backend == "auto":
            if is_macos():
                synthesize_macos_say(args.text, out_wav_path, args.style, args.voice)
            else:
                synthesize_pyttsx3(args.text, out_wav_path, args.style, args.voice)
        elif backend == "mac_say":
            synthesize_macos_say(args.text, out_wav_path, args.style, args.voice)
        elif backend == "pyttsx3":
            synthesize_pyttsx3(args.text, out_wav_path, args.style, args.voice)
        else:
            raise ValueError("Unknown backend")
    except Exception as e:
        print(f"Synthesis failed: {e}", file=sys.stderr)
        return 1

    # Existence check
    if not out_wav_path.exists() or out_wav_path.stat().st_size == 0:
        print("Synthesis did not produce output.", file=sys.stderr)
        return 1

    print(f"Wrote: {out_wav_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
