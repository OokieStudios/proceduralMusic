import random
import rhythm
from midiutil import MIDIFile

MF = MIDIFile(1)

DURATION = 1

def generate_motif():
    motif1 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate a motif rhythm for 4 bars
    motif2 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate another motif rhythm for 4 bars
    motif3 = rhythm.generate_rhythm(beat=4, bars=1)  # Generate a third motif rhythm for 4 bars

    combinedMelody = motif1 + motif2 + motif1 + motif3
    return combinedMelody

def generate_melody(midiFile, scale, TRACK=0, CHANNEL=0, VOLUME=100, TIME=0):
    melodyList1 = generate_motif()
    melodyList2 = generate_motif()
    melodyList3 = generate_motif()

    melodyPitches1 = []

    for bar in melodyList1:
        for note in bar:
            if note == 0:
                TIME += 0.5  # Rest length chosen in rhythm.py
                continue

            pitch = random.choice(scale)
            melodyPitches1.append(pitch)
            midiFile.addNote(TRACK, CHANNEL, pitch, TIME, note, VOLUME)
            TIME += note

    for bar in melodyList2:
        for note in bar:
            if note == 0:
                TIME += 0.5  # Rest length chosen in rhythm.py
                continue

            pitch = random.choice(scale)
            midiFile.addNote(TRACK, CHANNEL, pitch, TIME, note, VOLUME)
            TIME += note

    pitch_index = 0
    for bar in melodyList1:
        for note in bar:
            if note == 0:
                TIME += 0.5
                continue

            pitch = melodyPitches1[pitch_index]
            midiFile.addNote(TRACK, CHANNEL, pitch, TIME, note, VOLUME)
            TIME += note
            pitch_index += 1

    for bar in melodyList3:
        for note in bar:
            if note == 0:
                TIME += 0.5  # Rest length chosen in rhythm.py
                continue

            pitch = random.choice(scale)
            midiFile.addNote(TRACK, CHANNEL, pitch, TIME, note, VOLUME)
            TIME += note

    return TIME
