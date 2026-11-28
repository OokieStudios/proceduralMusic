import random
from midiutil import MIDIFile

MF = MIDIFile(1)  # One track

TRACK = 0
CHANNEL = 0
TIME = 0  # Start time
DURATION = 1 # Duration of each note in beats

VOLUME = 100  # 0-127, as per the MIDI standard
TEMPO = 128

NOTES = [60, 62, 64, 67, 69] # C Major pentatonic scale

MF.addTempo(TRACK, TIME, TEMPO)

for note in range(16):  # Create a sequence of 16 notes
    MF.addNote(TRACK, CHANNEL, random.choice(NOTES), TIME, DURATION, VOLUME)
    TIME += random.choice([DURATION, DURATION * 2])  # Move to the next time step

with open("output.mid", "wb") as output_file:
    MF.writeFile(output_file)