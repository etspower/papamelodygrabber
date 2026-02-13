from enum import Enum
import music21
from pathlib import Path

class TargetInstrument(Enum):
    FLUTE_C = ("C Flute", "C", 60) # Middle C
    DIZI_G = ("Dizi (G Key)", "G", 62) # D4 - lowest valid note for G Dizi
    DIZI_D = ("Dizi (D Key)", "D", 57) # A3 - lowest valid note for D Dizi

    def __init__(self, display_name, key_tonic, min_pitch):
        self.display_name = display_name
        self.key_tonic = key_tonic
        self.min_pitch = min_pitch

class Transposer:
    def transpose_midi(self, input_midi_path: str, instrument_name: str, output_midi_path: str = None):
        """
        Transposes MIDI to the target instrument's key and ensures range.
        instrument_name: One of 'FLUTE_C', 'DIZI_G', 'DIZI_D'
        """
        try:
             target_inst = TargetInstrument[instrument_name]
        except KeyError:
             raise ValueError(f"Unknown instrument: {instrument_name}")

        # Load MIDI
        score = music21.converter.parse(input_midi_path)
        
        # Analyze Key
        key = score.analyze('key')
        print(f"Detected Key: {key.tonic.name} {key.mode}")
        
        # Calculate Interval
        # Target tonic
        target_tonic = music21.pitch.Pitch(target_inst.key_tonic + "4") # e.g. G4
        # Note: We want to match the tonic class (e.g. C to G).
        
        # We need to find the interval from current tonic to target tonic.
        # e.g. Song in Bb (tonic Bb). Target G. Interval: Bb -> G (down minor 3rd or up major 6th).
        # We prefer the closest one usually, or just mapping tonic to tonic.
        
        # music21 interval
        i = music21.interval.Interval(noteStart=key.tonic, noteEnd=target_tonic)
        
        # If the interval is too large, we might want to bring it closer to 0 octaves
        # to avoid huge jumps before range check.
        # But range check handles octaves.
        
        # Transpose
        new_score = score.transpose(i)
        
        # Range Check
        # Iterate all pitches to find min
        min_pitch = 128
        for n in new_score.flatten().notes:
            if n.isNote:
                if n.pitch.midi < min_pitch:
                    min_pitch = n.pitch.midi
            elif n.isChord:
                for p in n.pitches:
                    if p.midi < min_pitch:
                        min_pitch = p.midi
                        
        print(f"Lowest note after transposition: {min_pitch}")
        
        # Adjust Octave if needed
        # If lowest note is below instrument min_pitch, transpose up
        octave_shift = 0
        while min_pitch < target_inst.min_pitch:
            octave_shift += 1
            min_pitch += 12
            
        # Also check clearly too high? (Optional, skipping for now)
        
        if octave_shift != 0:
            print(f"Transposing up {octave_shift} octave(s) to fit range.")
            new_score = new_score.transpose(12 * octave_shift)
            
        # Save
        if output_midi_path is None:
            output_midi_path = input_midi_path.replace(".mid", f"_{target_inst.name}.mid")
            
        new_score.write('midi', fp=output_midi_path)
        
        return output_midi_path
