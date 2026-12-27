# Procedural Music Generator

A Python script for generating procedural MIDI music. 

## Credits & Attribution
The base code for some parts of this project comes from **Doggy Styles'** YouTube tutorial: [Python Tutorial: How to create procedural generated music - 1 -](https://www.youtube.com/watch?v=kXEU9pgFOGg).

## About This Project
I am actively learning how to generate procedural music with Python, so I am modifying, expanding, and improving upon the original tutorial code as I go. I wrote a simple script to generate notes randomly,then added some chord generation. After that, I improved the chords and added more complex melody generation using motifs to create repeating segments. Now I am going to experiment with generating arpeggios instead of basic chords.
## Requirements
* Python 3
* NumPy (`pip install numpy`)
* Mido (`pip install mido`)
* `MIDIUtil` is still used by the earlier procedural generator scripts.

## MIDI neural-network trainer

Run `midi_trainer.py` to open a local window. Choose one or more MIDI files,
train a model, and save its checkpoint as an `.npz` file. Use **Generate MIDI**
to load that checkpoint and save a new MIDI file.
