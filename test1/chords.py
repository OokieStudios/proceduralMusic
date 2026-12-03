import random

def generate_chord_progression(scale, length=4):
    chords = []
    scale_degrees = scale[:-1]
    extended_scale = scale_degrees + [note + 12 for note in scale_degrees]

    for _ in range(length):
        seventh = random.choice([True, False])  # Randomly decide if the chord has a seventh
        root_index = random.randrange(len(scale_degrees))
        bass_note = extended_scale[root_index] - 12
        if seventh:
            chord = [extended_scale[root_index + 2 * degree] for degree in range(4)]
        else:
            chord = [extended_scale[root_index + 2 * degree] for degree in range(3)]
        chord.append(bass_note)
        chords.append(chord)
    return chords