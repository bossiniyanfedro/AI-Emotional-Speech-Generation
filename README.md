## Emotional Speech Generation — Prototype

This repo contains:
- `PART_A.md`: System design (pipeline, models, data, evaluation, deployment, challenges)
- `solution.py`: Simple TTS prototype that outputs `.wav`

### Quick Start

Prerequisites:
- macOS (recommended): uses built-in `say` + `afconvert` (no extra installs)
- Other OS: Python 3.10+ and `pyttsx3`

Install (non-macOS):
```bash
pip install pyttsx3
```

Run:
```bash
python solution.py "Hello world" hello.wav
```

Styles:
```bash
python solution.py "This is neutral." neutral.wav --style neutral
python solution.py "This is enthusiastic!" enthusiastic.wav --style enthusiastic
python solution.py "This sounds sad." sad.wav --style sad
```

Optional voice selection:
- macOS example voices: `Samantha`, `Alex`, `Ava`, `Victoria`, etc.
```bash
python solution.py "Hello" hello.wav --voice Samantha
```

Backends (auto by default):
- macOS → `mac_say`
- Others → `pyttsx3`
```bash
python solution.py "Hello" hello.wav --backend mac_say
python solution.py "Hello" hello.wav --backend pyttsx3
```

### Notes
- On macOS, output is generated via `say` → AIFF → converted to WAV (16-bit PCM) using `afconvert`.
- On Windows/Linux, `pyttsx3` is used; voices and quality depend on the system TTS engine.
- Input validation: rejects empty text; requires `.wav` extension; creates parent directories if missing.
- Basic style control adjusts speaking rate and volume. (No pitch control via `say`.)

