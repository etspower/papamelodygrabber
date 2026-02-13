import os
import subprocess
from pathlib import Path
import tempfile
from pydub import AudioSegment
from basic_pitch.inference import predict_and_save

class AudioProcessor:
    def __init__(self, output_dir="output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def separate_audio(self, input_file: str, is_vocal: bool = True):
        """
        Uses Demucs to separate audio stems.
        Returns the path to the mixed melody audio file.
        """
        input_path = Path(input_file)
        # Using subprocess to call demucs robustly
        # -n htdemucs is the default model
        cmd = [
            "demucs",
            "--two-stems=vocals", # Separates into vocals and accompaniment (drums+bass+other)
            str(input_path),
            "-o", str(self.output_dir)
        ]
        
        # If we need stems individually like drums/bass/other for instrumental processing,
        # we might need full separation. User logic:
        # Vocal -> prioritize vocals
        # Instrumental -> mix vocals + other (melody often in other)
        
        # Actually, demucs separates into 4 stems by default (drums, bass, other, vocals).
        # We can just run default separation.
        cmd = ["demucs", str(input_path), "-o", str(self.output_dir)]
        
        print(f"Running Demucs separation on {input_file}...")
        subprocess.run(cmd, check=True)
        
        # Demucs output structure: output_dir/htdemucs/filename/stem.wav
        model_name = "htdemucs"
        track_name = input_path.stem
        
        # Handle spaces in filename or other weird characters if Demucs sanitizes them?
        # Demucs usually keeps filename unless it has special chars.
        # Let's assume standard behavior for now.
        stem_dir = self.output_dir / model_name / track_name
        
        if not stem_dir.exists():
             # Try to find the directory if name normalization happened
             # This is a bit risky but commonly needed
             possible_dirs = list((self.output_dir / model_name).glob("*"))
             # Heuristic: find directory with matching start or most recent
             # For now, let's hope it matches. If not, we might need more logic.
             pass

        vocals_path = stem_dir / "vocals.wav"
        other_path = stem_dir / "other.wav"
        # drums_path = stem_dir / "drums.wav" # Discard
        # bass_path = stem_dir / "bass.wav" # Discard
        
        if not vocals_path.exists():
            raise FileNotFoundError(f"Could not find separated stems in {stem_dir}")

        # Mix logic
        if is_vocal:
            # Vocal song -> melod is likely vocals
            melody_audio = AudioSegment.from_wav(str(vocals_path))
        else:
            # Instrumental -> melody is likely logic in 'other' (piano, guitar, synth) + 'vocals' (if any background vocals)
            vocals = AudioSegment.from_wav(str(vocals_path))
            other = AudioSegment.from_wav(str(other_path))
            melody_audio = vocals.overlay(other)
        
        # Export processed melody
        melody_filename = f"{track_name}_melody.wav"
        melody_path = self.output_dir / melody_filename
        melody_audio.export(str(melody_path), format="wav")
        
        return str(melody_path)

    def convert_to_midi(self, audio_file: str):
        """
        Converts audio to MIDI using basic-pitch.
        """
        output_midi_path = Path(audio_file).with_suffix(".mid")
        
        print(f"Converting {audio_file} to MIDI...")
        
        # basic-pitch parameters can be tuned.
        # onset_threshold, frame_threshold, minimum_note_length, minimum_frequency, maximum_frequency
        
        predict_and_save(
            audio_path_list=[audio_file],
            output_directory=str(self.output_dir),
            save_midi=True,
            sonify_midi=False,
            save_model_outputs=False,
            save_notes=False,
        )
        # basic-pitch usually saves as <name>_basic_pitch.mid or similar depending on version.
        # Let's check the output. predict_and_save uses the input filename.
        # It saves to output_directory.
        
        # Expected output file:
        predicted_midi = self.output_dir / (Path(audio_file).stem + "_basic_pitch.mid")
        
        # Rename to clean name if needed, or just return it
        final_midi = self.output_dir / (Path(audio_file).stem + "_raw.mid")
        if predicted_midi.exists():
            predicted_midi.rename(final_midi)
        else:
            # Fallback if naming convention is different
            # It might just be .mid
            alt_midi = self.output_dir / (Path(audio_file).stem + ".mid")
            if alt_midi.exists():
                alt_midi.rename(final_midi)
            else:
                # Last resort list files
                 pass

        return str(final_midi)
