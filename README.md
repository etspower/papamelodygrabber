# MelodyGrabber - 爸爸的扒谱神器

> [!WARNING]
> This project is currently **UNFINISHED** and is still in active development/editing mode. Features may be incomplete or unstable.

A tool to extract melodies from songs, clean them up, and transpose them for specific instruments (Flute, Dizi).

## Features
- **Stem Separation**: Uses `demucs` to isolate vocals or melody lines from accompaniment.
- **Audio to MIDI**: Uses Spotify's `basic-pitch` for transcription.
- **Melody Cleaning**: Custom "Skyline" algorithm to filter out noise and chords, keeping the main melody line.
- **Smart Transposition**: Automatically detects key and transposes music to fit C Flute, G Dizi, or D Dizi (including range adjustments).

## Prerequisites

### 1. Install System Dependencies
**FFmpeg** is required for audio processing.

* **Ubuntu/Debian:**
  ```bash
  sudo apt update
  sudo apt install ffmpeg
  ```
* **MacOS:**
  ```bash
  brew install ffmpeg
  ```
* **Windows:**
  Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH.

### 2. Python Environment
Recommended to use Python 3.10+.

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Note:** `demucs` and `basic-pitch` will download AI models on the first run. This might take some time and bandwidth.

## Usage

Run the desktop application:

```bash
python3 gui.py
```

1. The window will open.
2. Click **Browse** to select an MP3 or WAV file.
3. Select the target instrument.
4. Click **Start Processing**.
5. The app will separate audio, transcribe, and transpose.
6. Once complete, you can:
   - **Play Melody**: Listen to the extracted line.
   - **Open Output Folder**: Find your MIDI files in the `output/` directory.

## Project Structure

* `gui.py`: Main Desktop Application (Tkinter).
* `backend/`:
    * `audio_processor.py`: Handles Demucs (separation) and Basic Pitch (MIDI conversion).
    * `midi_cleaner.py`: Implements the Skyline algorithm to clean raw MIDI.
    * `transposer.py`: Handles key detection and transposition logic.

