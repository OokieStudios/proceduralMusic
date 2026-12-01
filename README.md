# Procedural Music Generator

A Python script for generating procedural MIDI music. 

## Credits & Attribution
The base code for some parts of this project comes from **Doggy Styles'** YouTube tutorial: [Python Tutorial: How to create procedural generated music - 1 -](https://www.youtube.com/watch?v=kXEU9pgFOGg).

## About This Project
I am actively learning how to generate procedural music with Python, so I am modifying, expanding, and improving upon the original tutorial code as I go. So far, I wrote a simple script to generate notes randomly, now I am going to experiment with using a neural network for better results, and because it is more challenging and interesting.

## Requirements
* Python 3
* NumPy (`pip install numpy`)
* Mido (`pip install mido`)
* `MIDIUtil` is still used by the earlier procedural generator scripts.

## MIDI neural-network trainer

Run `midi_trainer.py` to open a local window. Choose one or more MIDI files,
train a model, and save its checkpoint as an `.npz` file. Use **Generate MIDI**
to load that checkpoint and save a new MIDI file.
