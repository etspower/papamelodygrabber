import pretty_midi
import numpy as np

class MidiCleaner:
    def __init__(self, min_duration=0.1, min_velocity=30, sampling_rate=20):
        """
        sampling_rate: Hz for the skyline algorithm (20Hz = 0.05s chunks)
        """
        self.min_duration = min_duration
        self.min_velocity = min_velocity
        self.fs = sampling_rate

    def clean_midi(self, input_midi_path: str, output_midi_path: str = None):
        """
        Applies Skyline algorithm to keep highest pitch and filter noise.
        """
        pm = pretty_midi.PrettyMIDI(input_midi_path)
        
        # Assume melody is in the first instrument or we process all and merge?
        # Basic Pitch usually outputs one instrument.
        # But if there are multiple, let's just take the first one or merge them.
        if not pm.instruments:
            raise ValueError("No instruments found in MIDI file.")
        
        # We'll create a new instrument for the clean melody
        clean_inst = pretty_midi.Instrument(program=0) # Acoustic Grand Piano default
        
        # Combine all notes from all instruments to find the global skyline
        # Or usually just one instrument from basic-pitch
        
        # Strategy: Use piano roll to implement Skyline
        # 1. Get piano roll (pitch x time) - max over all instruments if multiple
        total_piano_roll = None
        
        for inst in pm.instruments:
            # get_piano_roll returns (128, time_steps) matrix of velocities
            pr = inst.get_piano_roll(fs=self.fs)
            if total_piano_roll is None:
                total_piano_roll = pr
            else:
                # Handle different lengths if any
                if pr.shape[1] > total_piano_roll.shape[1]:
                    # Pad total
                    pad = np.zeros((128, pr.shape[1] - total_piano_roll.shape[1]))
                    total_piano_roll = np.hstack((total_piano_roll, pad))
                elif pr.shape[1] < total_piano_roll.shape[1]:
                    # Pad pr
                    pad = np.zeros((128, total_piano_roll.shape[1] - pr.shape[1]))
                    pr = np.hstack((pr, pad))
                
                # Take max velocity at each pixel
                total_piano_roll = np.maximum(total_piano_roll, pr)

        if total_piano_roll is None:
             return input_midi_path # Nothing to clean?

        # 2. Skyline: For each time step, zero out all but the highest pitch
        # total_piano_roll is (128, T)
        # We iterate over T
        
        cleaned_notes = []
        current_note_pitch = None
        current_note_start = None
        current_note_vel_sum = 0
        current_note_frames = 0

        T = total_piano_roll.shape[1]
        
        for t in range(T):
            col = total_piano_roll[:, t]
            # Find filtering condition: unwanted dominant low notes? 
            # The user wants "highest pitch".
            # Get indices where velocity > 0
            active_pitches = np.where(col > 0)[0]
            
            if len(active_pitches) > 0:
                # Skyline: highest pitch
                max_pitch = active_pitches[-1] # Indices are sorted, last is highest
                velocity = col[max_pitch]
                
                # Check for continuity
                if current_note_pitch is not None:
                    if  current_note_pitch == max_pitch:
                        # Continue note
                        current_note_vel_sum += velocity
                        current_note_frames += 1
                    else:
                        # Pitch changed, end previous note
                        self._add_note(cleaned_notes, current_note_pitch, current_note_start, t, current_note_vel_sum, current_note_frames)
                        # Start new note
                        current_note_pitch = max_pitch
                        current_note_start = t
                        current_note_vel_sum = velocity
                        current_note_frames = 1
                else:
                    # Start new note
                    current_note_pitch = max_pitch
                    current_note_start = t
                    current_note_vel_sum = velocity
                    current_note_frames = 1
            else:
                # Silence
                if current_note_pitch is not None:
                    # End previous note
                    self._add_note(cleaned_notes, current_note_pitch, current_note_start, t, current_note_vel_sum, current_note_frames)
                    current_note_pitch = None
                    current_note_start = None

        # Add last note if strictly ending
        if current_note_pitch is not None:
            self._add_note(cleaned_notes, current_note_pitch, current_note_start, T, current_note_vel_sum, current_note_frames)

        clean_inst.notes = cleaned_notes
        
        # Create new MIDI
        clean_pm = pretty_midi.PrettyMIDI()
        clean_pm.instruments.append(clean_inst)
        
        if output_midi_path is None:
            output_midi_path = input_midi_path.replace(".mid", "_clean.mid")
            
        clean_pm.write(output_midi_path)
        return output_midi_path

    def _add_note(self, note_list, pitch, start_frame, end_frame, vel_sum, frame_count):
        duration = (end_frame - start_frame) / self.fs
        
        # Filter: Duration
        if duration < self.min_duration:
            return

        # Calculate average velocity
        avg_velocity = int(vel_sum / frame_count)
        
        # Filter: Velocity
        if avg_velocity < self.min_velocity:
            return
            
        note = pretty_midi.Note(
            velocity=min(127, avg_velocity),
            pitch=pitch,
            start=start_frame / self.fs,
            end=end_frame / self.fs
        )
        note_list.append(note)
