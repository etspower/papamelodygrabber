import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import pygame
from pathlib import Path
import os
import shutil

# Backend Imports
from backend.audio_processor import AudioProcessor
from backend.midi_cleaner import MidiCleaner
from backend.transposer import Transposer, TargetInstrument

class MelodyGrabberApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MelodyGrabber - 爸爸的扒谱神器")
        self.root.geometry("600x550")
        
        # Variables
        self.file_path_var = tk.StringVar()
        self.instrument_var = tk.StringVar(value="Standard C Flute")
        self.is_vocal_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Ready")
        self.progress_var = tk.DoubleVar(value=0)
        self.melody_audio_path = None
        self.midi_output_path = None
        
        # Initialize Services
        self.audio_processor = AudioProcessor(output_dir="output")
        self.midi_cleaner = MidiCleaner()
        self.transposer = Transposer()
        
        # Setup UI
        self._setup_ui()
        
        # Audio Player Init
        pygame.mixer.init()

    def _setup_ui(self):
        # 1. File Selection Frame
        file_frame = ttk.LabelFrame(self.root, text="Step 1: Select File")
        file_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Entry(file_frame, textvariable=self.file_path_var, state="readonly", width=50).pack(side="left", padx=5, pady=5, fill="x", expand=True)
        ttk.Button(file_frame, text="Browse...", command=self.browse_file).pack(side="right", padx=5, pady=5)

        # 2. Options Frame
        options_frame = ttk.LabelFrame(self.root, text="Step 2: Settings")
        options_frame.pack(fill="x", padx=10, pady=5)
        
        # Instrument Selection
        inst_label = ttk.Label(options_frame, text="Target Instrument:")
        inst_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        self.instrument_options = {
            "Standard C Flute": "FLUTE_C",
            "G Key Dizi (Bang Di)": "DIZI_G",
            "D Key Dizi (Qu Di)": "DIZI_D"
        }
        inst_combo = ttk.Combobox(options_frame, textvariable=self.instrument_var, values=list(self.instrument_options.keys()), state="readonly")
        inst_combo.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        # Vocal Checkbox
        vocal_check = ttk.Checkbutton(options_frame, text="Vocal Song (Prioritize Vocals)", variable=self.is_vocal_var)
        vocal_check.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="w")
        
        options_frame.columnconfigure(1, weight=1)

        # 3. Process Button
        action_frame = ttk.Frame(self.root)
        action_frame.pack(fill="x", padx=10, pady=10)
        
        self.process_btn = ttk.Button(action_frame, text="Start Processing", command=self.start_processing)
        self.process_btn.pack(fill="x", ipady=5)

        # 4. Progress & Log Area
        log_frame = ttk.LabelFrame(self.root, text="Process Log")
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.progress_bar = ttk.Progressbar(log_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", padx=5, pady=5)
        
        self.log_text = tk.Text(log_frame, height=10, state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 5. Result Actions
        result_frame = ttk.Frame(self.root)
        result_frame.pack(fill="x", padx=10, pady=10)
        
        self.play_btn = ttk.Button(result_frame, text="Play Melody", command=self.play_audio, state="disabled")
        self.play_btn.pack(side="left", padx=5)
        
        self.stop_btn = ttk.Button(result_frame, text="Stop Audio", command=self.stop_audio, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        # Open Folder Button
        ttk.Button(result_frame, text="Open Output Folder", command=self.open_output_folder).pack(side="right", padx=5)

    def log(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def browse_file(self):
        filetypes = (("Audio files", "*.mp3 *.wav"), ("All files", "*.*"))
        filename = filedialog.askopenfilename(title="Select Audio File", filetypes=filetypes)
        if filename:
            self.file_path_var.set(filename)

    def start_processing(self):
        if not self.file_path_var.get():
            messagebox.showerror("Error", "Please select a file first!")
            return
            
        self.process_btn.config(state="disabled")
        self.play_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.progress_var.set(0)
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, "end")
        self.log_text.config(state="disabled")
        
        # Start Thread
        t = threading.Thread(target=self.process_thread)
        t.daemon = True
        t.start()

    def process_thread(self):
        try:
            input_path = self.file_path_var.get()
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            # Step 1: Separate Audio
            self.update_log_safe("Separating Audio stems using Demucs... This takes time.")
            processor = AudioProcessor(output_dir="output")
            is_vocal = self.is_vocal_var.get()
            
            melody_audio_path = processor.separate_audio(input_path, is_vocal=is_vocal)
            self.melody_audio_path = melody_audio_path
            self.update_progress_safe(33)
            self.update_log_safe(f"Separation complete. Melody saved to: {Path(melody_audio_path).name}")

            # Step 2: Transcribe
            self.update_log_safe("Transcribing audio to MIDI using Basic Pitch...")
            raw_midi_path = processor.convert_to_midi(melody_audio_path)
            self.update_progress_safe(66)
            self.update_log_safe("Transcription complete.")

            # Step 3: Clean MIDI
            self.update_log_safe("Cleaning MIDI with Skyline Algorithm...")
            clean_midi_path = raw_midi_path.replace(".mid", "_clean.mid")
            self.midi_cleaner.clean_midi(raw_midi_path, clean_midi_path)
            self.update_log_safe("Cleaning complete.")

            # Step 4: Transpose
            target_inst_name = self.instrument_var.get()
            target_key = self.instrument_options[target_inst_name]
            self.update_log_safe(f"Transposing for {target_inst_name}...")
            
            final_midi_path = clean_midi_path.replace(".mid", "_final.mid")
            result_path = self.transposer.transpose_midi(clean_midi_path, target_key, final_midi_path)
            self.midi_output_path = result_path
            
            self.update_progress_safe(100)
            self.update_log_safe("Processing Complete! Check 'output' folder.")
            self.root.after(0, lambda: messagebox.showinfo("Success", "Processing Finished!"))

            # Enable Playback
            self.root.after(0, lambda: self.play_btn.config(state="normal"))

        except Exception as e:
            self.update_log_safe(f"Error: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.process_btn.config(state="normal"))

    def update_log_safe(self, message):
        self.root.after(0, lambda: self.log(message))
        
    def update_progress_safe(self, val):
        self.root.after(0, lambda: self.progress_var.set(val))

    def play_audio(self):
        if self.melody_audio_path and os.path.exists(self.melody_audio_path):
            try:
                pygame.mixer.music.load(self.melody_audio_path)
                pygame.mixer.music.play()
                self.play_btn.config(state="disabled")
                self.stop_btn.config(state="normal")
                self.log("Playing audio...")
            except Exception as e:
                messagebox.showerror("Audio Error", str(e))

    def stop_audio(self):
        pygame.mixer.music.stop()
        self.stop_btn.config(state="disabled")
        self.play_btn.config(state="normal")
        self.log("Audio stopped.")

    def open_output_folder(self):
        path = os.path.abspath("output")
        if not os.path.exists(path):
            os.makedirs(path)
        
        # Open folder logic based on OS
        try:
            if os.name == 'nt': # Windows
                os.startfile(path)
            elif os.name == 'posix': # Linux/Mac
                subprocess.Popen(['xdg-open', path])
        except Exception:
             messagebox.showinfo("Wait", f"Output folder is at: {path}")

if __name__ == "__main__":
    import subprocess # Re-importing locally as user import logic is scoped
    
    root = tk.Tk()
    app = MelodyGrabberApp(root)
    root.mainloop()
