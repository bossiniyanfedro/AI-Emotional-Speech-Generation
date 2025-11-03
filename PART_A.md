## Emotional Speech Generation — System Design

### 1) Pipeline Overview
- **Text ingestion**: accept raw script (UTF-8), optional metadata (speaker, target duration, style/emotion cues per sentence).
- **Pre-processing**:
  - Text normalization (numbers, dates, abbreviations → words), language ID.
  - Sentence segmentation and punctuation restoration if needed.
  - Prosody planning features: punctuation emphasis, length/pauses, paragraph boundaries.
- **Linguistic features**:
  - Grapheme-to-phoneme (G2P) conversion; stress marks; POS tags (optional); prosody/phrase breaks.
- **Emotion & style control**:
  - Convert high-level style (neutral, excited, sad, warm, authoritative) into a controllable latent/embedding.
  - Optionally inject per-sentence controls (intensity 0–1, pace, pitch targets, pause length).
- **Acoustic model (TTS)**:
  - Convert linguistic features + style embedding → mel-spectrogram (non-autoregressive for speed, with duration prediction).
- **Vocoder**:
  - Mel-spectrogram → waveform (neural vocoder optimized for real-time).
- **Post-processing**:
  - Loudness normalization (e.g., -16 LUFS), de-essing, optional room tone, cross-fades between sentences, silence trimming.
- **Packaging**:
  - Output `.wav` (48 kHz mono by default) and optional `.json` sidecar with timestamps and controls used.

### 2) Model Choices
- **Acoustic models** (expressive-capable):
  - FastSpeech 2/StyleSpeech/PortaSpeech: non-autoregressive, explicit duration/pitch/energy control, good for style parameters.
  - VITS/VITS2: end-to-end with high quality; can be conditioned on global style tokens (GST) or reference audio.
  - Tacotron 2 (baseline): strong quality, slower, can accept reference encoder for prosody; good for research but slower for production.
  - Transformer/flow/AR+Diffusion hybrids (e.g., Grad-TTS, NaturalSpeech): high quality, controllable but more complex.
- **Vocoder**:
  - HiFi-GAN (V1/Universal) or UnivNet: fast, real-time, robust.
  - BigVGAN v2: higher fidelity at higher compute.
- **Recommended starting stack** (for speed + control):
  - FastSpeech 2 (or StyleSpeech) for mel prediction with explicit pitch/energy/duration predictors.
  - HiFi-GAN vocoder.
  - Add GST or reference encoder for emotion transfer; optionally conditional layer norms for style.

### 3) Emotion Control
- **Categorical style embeddings**: learned vectors per emotion label (neutral, excited, sad, serious). Simple UI mapping.
- **Continuous controls**: pitch (mean/variance), speaking rate (durations), energy (amplitude proxy). Map “intensity” slider to these.
- **Global Style Tokens (GST)**: learned token bank; select or mix tokens to get target vibe.
- **Reference prosody encoder**: feed short target reference (e.g., 3–5 s) to transfer style to new text.
- **Prompting text** (for LLM-assisted prosody planning): convert high-level directions to per-sentence control trajectories.
- **Fine-tuning**: small LoRA/adapter per style or per-voice for fast personalization.

Practical recipe: emotion = categorical embedding; intensity ∈ [0,1] controls pitch shift (± semitones), duration scaling (±% rate), and energy scaling; optionally add token mix for color (warm/serious).

### 4) Data Requirements
- **Core**: high-quality, studio-quiet speech, single narrator style, 44.1/48 kHz, with transcripts.
- **Emotion coverage**:
  - LJSpeech (neutral) for base articulation (if starting from scratch; otherwise use foundation models).
  - Emotional corpora: RAVDESS, EmoV-DB, IEMOCAP, MSP-IMPROV (acteds), CREMA-D; audiobook chapters with labeled mood segments.
  - Documentary/news-style datasets: curated audiobooks, podcasts with narration tone (rights-cleared).
- **Labels**:
  - Categorical emotions per utterance.
  - Prosodic contours (pitch/energy) extracted automatically; duration from forced alignment.
  - Optional crowd labels for “engagement,” “warmth,” “authority.”
- **Data scale**: 20–100 hours for a single high-quality voice with good control; more for multi-speaker/multi-style.
- **Augmentation**: speed/pitch perturbation, room impulse (light), but avoid noise; keep narration clean.

### 5) Evaluation
- **Subjective**:
  - MOS (naturalness), SMOS (speaker similarity), EMOS (emotion strength/appropriateness), ABX vs. baselines.
  - Task-aligned tests: “Would you use this for a documentary?” Yes/No preference.
- **Objective**:
  - Intelligibility: CER/WER via ASR.
  - Prosody match: RMSE on F0/energy contours vs. target, duration error vs. planned timing.
  - Latency: ms per character; real-time factor.
- **Operational**:
  - Failure rates (skips/repeats), clipping %, loudness variance, stability on long-form passages.

### 6) Deployment ("one button")
- **Service**: REST/gRPC endpoint `POST /synthesize` with text, style, intensity, voice.
- **Orchestration**: sentence chunking, parallel mel generation, streaming vocoder; stitch with crossfades.
- **Caching**: text+style hash → waveform cache; segment-level cache for repeated intros/outros.
- **Frontend**: minimal web UI (textarea, style dropdown, intensity slider, voice), progress bar, download `.wav`.
- **Batch mode**: CLI `synthesize file.txt --style excited --out out.wav`.
- **Scalability**: model server on GPU (TensorRT/ONNX), autoscale, prioritize short previews; background long-form.

### 7) Challenges & Mitigations
- **Expressiveness vs. stability**: expressive models can mispronounce or drift on long-form.
  - Mitigate with robust text normalization, sentence-level synthesis + stitching, duration control, prosody regularization.
- **Data scarcity for emotions**: limited labeled emotional narration.
  - Use transfer learning from large neutral corpora; GSTs; synthetic labels from prosody features; weak supervision with LLM scoring.
- **Voice/style entanglement**: changing emotion also changes voice timbre.
  - Use disentangling objectives; conditional normalization; multi-speaker training with shared style space.
- **Latency**: long scripts.
  - Non-AR models, streaming vocoder, parallel chunks, lazy post-processing.
- **Consistency across long takes**: keep tone consistent.
  - Global plan per scene; lock style seed; constrain pitch/energy variance.
- **Licensing/rights**: training data and cloned voices.
  - Only use rights-cleared data; provide built-in voices with clear licensing; user consent for cloning.

