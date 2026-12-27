import random
from midiutil import MIDIFile
import chords
import rhythm
from melody import generate_melody

MF = MIDIFile(1)  # One track

TRACK = 0
CHANNEL = 0
CHORD_CHANNEL = 1
TIME = 0  # Start time
DURATION = 1 # Duration of each note in beats

VOLUME = 100  # 0-127, as per the MIDI standard
TEMPO = random.choice([90, 100, 110, 120, 130])  # Randomly choose a tempo between 90 and 130 BPM

C_MAJOR = [60, 62, 64, 65, 67, 69, 71, 72]
C_MINOR = [60, 62, 63, 65, 67, 68, 70, 72]
F_MINOR = [65, 67, 68, 70, 72, 73, 75, 77]
B_MAJOR = [71, 73, 75, 76, 78, 80, 82, 83]

MF.addTempo(TRACK, TIME, TEMPO)

SCALE = random.choice([C_MAJOR, C_MINOR, F_MINOR, B_MAJOR])  # Randomly choose a scale

chordProgression = chords.generate_chord_progression(SCALE, length=32)  # Generate chord progression for 32 bars

TIME = generate_melody(MF, SCALE, TRACK, CHANNEL, VOLUME, TIME)
TIME = generate_melody(MF, SCALE, TRACK, CHANNEL, VOLUME, TIME)

TIME = 0  # Reset time for chord progression
CHORD_DURATION = 4

for chord_events in chordProgression:
    for pitch, offset, duration in chord_events:
        MF.addNote(
            TRACK,
            CHORD_CHANNEL,
            pitch,
            TIME + offset,
            duration,
            int(VOLUME / 1.5),
        )

    TIME += CHORD_DURATION

with open("output.mid", "wb") as output_file:
    MF.writeFile(output_file)
    print("MIDI file 'output.mid' has been generated successfully.")