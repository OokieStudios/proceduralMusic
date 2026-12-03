import random
import rhythm

def generate_melody():
    motif1 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate a motif rhythm for 4 bars
    motif2 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate another motif rhythm for 4 bars
    motif3 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate a third motif rhythm for 4 bars

    combinedMelody = motif1 + motif2 + motif1 + motif3
    return combinedMelody