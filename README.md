# EBO

EBO is an interactive speech-therapy robot platform that combines a physical servo-driven face with a desktop Tkinter application for assessment, practice, and progress tracking.

## Project Overview

EBO is designed as a 4-in-1 learning and screening workflow:

1. Pre-assessment using standardized speaking tasks
2. Speech disorder detection and correction support
3. Personalized learning pathway generation
4. Re-evaluation and progress visualization

The current software supports three core usage modes:

- Study/Communication (`Com_app`)
- Setup/Calibration (`Setup_app`)
- Entertainment Frame Editor (`Ent_app`)

## Mechanical and Hardware Context

Based on your methods/procedure design:

- Face system maps core facial muscle groups to servo control
- Total mapped actuators: 24 servos (eyes, eyelids, eyebrows, jaw, lips, tongue, neck)
- Mouth mechanism uses 11 servos for articulation-related shaping
- Neck mechanism uses 2 MG996R servos for head orientation
- Webcam (Logitech C270) is used for user face tracking and interaction
- Vowel shaping is aligned with IPA-inspired references for articulation support

## Software Integration

EBO software combines multiple AI modules:

- **Fluency detection**: repetition/filler pattern detection and feedback
- **Articulation detection**: MFCC + deep learning based articulation analysis
- **Voice disorder detection**: jitter, shimmer, GNE, pitch-related features with classifier output
- **Grammar support**: ASR transcription + grammar correction/scoring flow
- **Facial expression interaction**: MediaPipe-based tracking with expression states for robot response

## Main Apps

- `project_py/apps/homepage.py` - Main entry and navigation
- `project_py/apps/Com_app.py` - Assessment, correction, and guided speaking flow
- `project_py/apps/Setup_app.py` - Servo/state setup and visual mapping tools
- `project_py/apps/Ent_app.py` - Entertainment timeline/frame editor

## Project Structure

- `project_py/apps` - UI entry applications
- `project_py/core` - Core state/UI/serial/user logic
- `project_py/analysis` - Fluency/articulation/grammar analysis modules
- `project_py/voice` - Voice feature extraction and disorder classification
- `project_py/ai` - Whisper ONNX wrapper
- `assets_group` - Grouped runtime assets (`png`, `h`, `txt`)
- `audio` - Audio media used by entertainment flow
- `data` - Config, mappings, points, frames, logs, datasets
- `ml/models/whisper` - Whisper ONNX encoder/decoder files
- `ml/models` - Trained ML artifacts (`.pkl`)
- `ml/training` - Training/experimentation scripts

## Setup

1. Create and activate virtual environment (PowerShell):
   - `python -m venv .venv`
   - `.\.venv\Scripts\Activate.ps1`
2. Install dependencies:
   - `pip install -r requirement.txt`
3. Configure environment variables:
   - Update `.env` and set `OPENAI_API_KEY`.

## Run

From project root:

- `python project_py/apps/homepage.py`

## Runtime Notes

- Whisper int8 models are used by default:
  - `ml/models/whisper/whisper_encoder_int8.onnx`
  - `ml/models/whisper/whisper_decoder_int8.onnx`
- Entertainment app expects `audio/lazy_song.mp3`.
- User text/chat files are under `assets_group/txt`.
