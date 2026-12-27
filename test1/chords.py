import random

def generate_chord_progression(scale, length=4, arpeggio=True):
    chords = []
    scale_degrees = scale[:-1]
    extended_scale = scale_degrees + [note - 12 for note in scale_degrees]

    for _ in range(length):
        seventh = random.choice([True, False])  # Randomly decide if the chord has a seventh
        root_index = random.randrange(len(scale_degrees))

        bass_note = extended_scale[root_index] - 12

        if seventh:
            chord_tones = [
                extended_scale[root_index + 2 * degree]
                for degree in range(4)
            ]
        else:
            chord_tones = [
                extended_scale[root_index + 2 * degree]
                for degree in range(3)
            ]

        if arpeggio:
            # 0, 1, 2, 1 are chord-tone positions for 1, 3, 5, 3.
            arp_positions = [0, 1, 2, 1]
            arp_step = 1
            chord_duration = 4

            chord_events = [
                (
                    chord_tones[position],
                    step * arp_step,
                    chord_duration - step * arp_step,
                )
                for step, position in enumerate(arp_positions)
            ]
        else:
            chord_events = [
                (pitch, 0, 4)
                for pitch in chord_tones
            ]

        chord_events.append((bass_note, 0, 4))
        chords.append(chord_events)

    return chords