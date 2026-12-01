# Procedural Music Generator

A Python script for generating procedural MIDI music. 

## Credits & Attribution
The base code for some parts of this project comes from **Doggy Styles'** YouTube tutorial: [Python Tutorial: How to create procedural generated music - 1 -](https://www.youtube.com/watch?v=kXEU9pgFOGg).

## About This Project
I am actively learning how to generate procedural music with Python, so I am modifying, expanding, and improving upon the original tutorial code as I go. So far, I wrote a simple script to generate notes randomly, now I am going to ecperiment with using a neural network for better results, and because it is more challenging and interesting.

## Requirements
* Python 3
* NumPy (`pip install numpy`)
* Mido (`pip install mido`)
* `MIDIUtil` is still used by the earlier procedural generator scripts.

## MIDI neural-network trainer

Run `midi_trainer.py` to open a local window. Choose one or more MIDI files,
train a model, and save its checkpoint as an `.npz` file. Use **Generate MIDI**
to load that checkpoint and save a new MIDI file.

The trainer uses a quarter-beat grid and learns relationships between
melodies, arpeggios, and chords from separate MIDI files. Name files with a
part followed by a composition number, such as `melody1.mid`, `arp1.mid`, and
`chords1.mid`. Matching numbers are grouped as one composition, so `melody2`,
`arp2`, and `chords2` form another. Files can be in the same folder. Select at
least two aligned parts for each number; the parts should share the same
musical start point and tempo grid. Incomplete numbered groups are skipped
and reported after training; training stops with an error if no complete
groups remain.

The model uses two bars of context and limits generated melody and arpeggio
tracks to one note at a time, and chord tracks to five notes at a time.
Generated files contain separate tracks for those parts and use a fixed 120
BPM tempo.

This is still a small next-step model, not a full composition system. It can
learn local relationships between the parts, but limited or inconsistent
training material may still produce weak musical structure.
