import queue
import re
import threading
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

import mido
import numpy as np


LOW_PITCH = 36
HIGH_PITCH = 96
STEP_BEATS = 0.25
CONTEXT_STEPS = 32
HIDDEN_SIZE = 128
ROLES = ("melody", "arpeggio", "chords")
ROLE_NOTE_LIMITS = (1, 1, 5)


def _role_from_filename(path):
    stem = Path(path).stem.casefold()
    compact = re.sub(r"[^a-z0-9]", "", stem)
    prefixes = {
        "arpeggiated": "arpeggio",
        "arpeggio": "arpeggio",
        "chords": "chords",
        "harmony": "chords",
        "harmonies": "chords",
        "accompaniment": "chords",
        "accomp": "chords",
        "chord": "chords",
        "melodic": "melody",
        "melody": "melody",
        "lead": "melody",
        "solo": "melody",
        "theme": "melody",
        "tune": "melody",
        "arp": "arpeggio",
    }

    for prefix in sorted(prefixes, key=len, reverse=True):
        if compact.startswith(prefix):
            suffix = compact[len(prefix):]
            if not suffix or suffix.isdigit():
                return prefixes[prefix], suffix

    tokens = re.findall(r"[a-z]+", stem)
    matches = {
        prefixes[token]
        for token in tokens
        if token in prefixes
    }
    if len(matches) == 1:
        return matches.pop(), ""
    return None, ""


def read_part(path, role):
    midi_file = mido.MidiFile(path)
    if midi_file.ticks_per_beat <= 0:
        raise ValueError(f"{path} does not use a supported MIDI timing format.")

    intervals = []
    ticks_per_beat = midi_file.ticks_per_beat
    role_index = ROLES.index(role)

    for track in midi_file.tracks:
        tick = 0
        active = {}
        track_intervals = []

        for message in track:
            tick += message.time
            if message.type not in ("note_on", "note_off"):
                continue
            if not LOW_PITCH <= message.note <= HIGH_PITCH:
                continue

            key = (message.channel, message.note)
            is_note_on = message.type == "note_on" and message.velocity > 0
            if is_note_on:
                active.setdefault(key, []).append(tick)
            elif active.get(key):
                start_tick = active[key].pop(0)
                track_intervals.append((start_tick, tick, message.note))

        for (_, pitch), starts in active.items():
            for start_tick in starts:
                track_intervals.append((start_tick, tick, pitch))

        if not track_intervals:
            continue

        intervals.extend(
            (start, end, pitch)
            for start, end, pitch in track_intervals
        )

    if not intervals:
        raise ValueError(f"{path} contains no notes between pitches {LOW_PITCH} and {HIGH_PITCH}.")

    ticks_per_step = ticks_per_beat * STEP_BEATS
    end_step = max(
        max(int(round(start / ticks_per_step)) + 1,
            int(round(end / ticks_per_step)))
        for start, end, _ in intervals
    )
    roll = np.zeros(
        (end_step, len(ROLES), HIGH_PITCH - LOW_PITCH + 1),
        dtype=np.float32,
    )

    for start_tick, end_tick, pitch in intervals:
        start_step = int(round(start_tick / ticks_per_step))
        end_step = max(start_step + 1, int(round(end_tick / ticks_per_step)))
        roll[start_step:end_step, role_index, pitch - LOW_PITCH] = 1.0

    return roll


def load_compositions(paths, skipped_groups=None):
    groups = {}
    for path in paths:
        role, composition_id = _role_from_filename(path)
        if role is None:
            raise ValueError(
                f"Can't identify the part in '{Path(path).name}'. Name files "
                "with melody, arp/arpeggio, or chords, optionally followed by "
                "a composition number (for example melody1.mid)."
            )

        folder = str(Path(path).resolve().parent).casefold()
        group_key = (folder, composition_id)
        parts = groups.setdefault(group_key, {})
        if role in parts:
            raise ValueError(
                f"Composition {composition_id or '(unnumbered)'} in "
                f"'{Path(path).parent}' has more than one {role} file."
            )
        parts[role] = path

    compositions = []
    skipped = []
    for (folder, composition_id), parts in groups.items():
        if len(parts) < 2:
            missing_roles = [role for role in ROLES if role not in parts]
            skipped.append(
                f"{Path(folder).name} #{composition_id or '(unnumbered)'} "
                f"has {', '.join(parts)}; missing {', '.join(missing_roles)}"
            )
            continue

        part_rolls = {
            role: read_part(path, role)
            for role, path in parts.items()
        }
        total_steps = max(len(roll) for roll in part_rolls.values())
        composition = np.zeros(
            (total_steps, len(ROLES), HIGH_PITCH - LOW_PITCH + 1),
            dtype=np.float32,
        )
        for role, roll in part_rolls.items():
            role_index = ROLES.index(role)
            composition[:len(roll), role_index] = roll[:, role_index]
        compositions.append(composition)

    if not compositions:
        details = "; ".join(skipped)
        raise ValueError(
            "No composition has at least two role files. "
            f"Incomplete groups: {details}"
        )
    if skipped_groups is not None:
        skipped_groups.extend(skipped)

    return compositions


def _sigmoid(values):
    return 1.0 / (1.0 + np.exp(-np.clip(values, -30.0, 30.0)))


def train_model(paths, checkpoint_path, progress=None, epochs=80):
    skipped_groups = []
    rolls = load_compositions(paths, skipped_groups)
    pitch_count = HIGH_PITCH - LOW_PITCH + 1
    sample_locations = [
        (roll_index, step)
        for roll_index, roll in enumerate(rolls)
        for step in range(CONTEXT_STEPS, len(roll))
    ]
    if not sample_locations:
        raise ValueError(
            f"Each MIDI needs at least {CONTEXT_STEPS + 1} time steps "
            f"to train this model."
        )

    rng = np.random.default_rng()
    input_size = CONTEXT_STEPS * len(ROLES) * pitch_count
    W1 = rng.normal(0, 1 / np.sqrt(input_size), (input_size, HIDDEN_SIZE)).astype(np.float32)
    b1 = np.zeros(HIDDEN_SIZE, dtype=np.float32)
    output_size = len(ROLES) * pitch_count
    W2 = rng.normal(0, 1 / np.sqrt(HIDDEN_SIZE), (HIDDEN_SIZE, output_size)).astype(np.float32)
    b2 = np.zeros(output_size, dtype=np.float32)

    batch_size = 128
    learning_rate = 0.03
    sample_count = len(sample_locations)
    if progress:
        progress(
            f"Loaded {len(rolls)} composition(s), aligning {', '.join(ROLES)} "
            f"parts; training on {sample_count} aligned steps."
        )

    for epoch in range(epochs):
        order = rng.permutation(sample_count)
        epoch_loss = 0.0
        batches = 0

        for offset in range(0, sample_count, batch_size):
            batch_ids = order[offset:offset + batch_size]
            batch_x = np.stack([
                rolls[roll_index][step - CONTEXT_STEPS:step].reshape(-1)
                for roll_index, step in (sample_locations[index] for index in batch_ids)
            ]).astype(np.float32, copy=False)
            batch_y = np.stack([
                rolls[roll_index][step].reshape(-1)
                for roll_index, step in (sample_locations[index] for index in batch_ids)
            ]).astype(np.float32, copy=False)

            hidden = np.tanh(batch_x @ W1 + b1)
            probabilities = _sigmoid(hidden @ W2 + b2)
            epsilon = 1e-7
            loss = -(
                batch_y * np.log(probabilities + epsilon)
                + (1.0 - batch_y) * np.log(1.0 - probabilities + epsilon)
            ).mean()
            epoch_loss += float(loss)
            batches += 1

            d_logits = (probabilities - batch_y) / batch_y.size
            dW2 = hidden.T @ d_logits
            db2 = d_logits.sum(axis=0)
            d_hidden = (d_logits @ W2.T) * (1.0 - hidden ** 2)
            dW1 = batch_x.T @ d_hidden
            db1 = d_hidden.sum(axis=0)

            W1 -= learning_rate * dW1
            b1 -= learning_rate * db1
            W2 -= learning_rate * dW2
            b2 -= learning_rate * db2

        if progress and (epoch == 0 or (epoch + 1) % 10 == 0):
            progress(f"Training epoch {epoch + 1}/{epochs} — loss {epoch_loss / batches:.4f}")

    seed_count = min(512, sample_count)
    seed_ids = rng.choice(sample_count, size=seed_count, replace=False)
    seed_contexts = np.stack([
        rolls[roll_index][step - CONTEXT_STEPS:step]
        for roll_index, step in (sample_locations[index] for index in seed_ids)
    ]).astype(np.float32)

    np.savez_compressed(
        checkpoint_path,
        W1=W1,
        b1=b1,
        W2=W2,
        b2=b2,
        seed_contexts=seed_contexts,
        low_pitch=np.array(LOW_PITCH),
        high_pitch=np.array(HIGH_PITCH),
        step_beats=np.array(STEP_BEATS),
        context_steps=np.array(CONTEXT_STEPS),
        role_names=np.array(ROLES),
    )
    result = f"Training complete. Model saved to {checkpoint_path}"
    if skipped_groups:
        result += "\n\nSkipped incomplete compositions:\n- " + "\n- ".join(skipped_groups)
    return result


def _write_roll(roll, output_path, step_beats, tempo):
    ticks_per_beat = 480
    midi_file = mido.MidiFile(ticks_per_beat=ticks_per_beat)
    for role_index, role in enumerate(ROLES):
        track = mido.MidiTrack()
        midi_file.tracks.append(track)
        channel = role_index
        track.append(mido.MetaMessage("track_name", name=role.title(), time=0))
        track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(tempo), time=0))
        track.append(mido.Message("program_change", channel=channel, program=0, time=0))

        events = []
        for pitch_index in range(roll.shape[2]):
            start_step = None
            for step in range(roll.shape[0] + 1):
                is_active = step < roll.shape[0] and roll[step, role_index, pitch_index] > 0
                if is_active and start_step is None:
                    start_step = step
                elif not is_active and start_step is not None:
                    start_tick = int(round(start_step * step_beats * ticks_per_beat))
                    end_tick = int(round(step * step_beats * ticks_per_beat))
                    pitch = LOW_PITCH + pitch_index
                    events.append((start_tick, 1, mido.Message(
                        "note_on", channel=channel, note=pitch, velocity=85
                    )))
                    events.append((end_tick, 0, mido.Message(
                        "note_off", channel=channel, note=pitch, velocity=0
                    )))
                    start_step = None

        events.sort(key=lambda event: (event[0], event[1]))
        previous_tick = 0
        for tick, _, message in events:
            message.time = tick - previous_tick
            track.append(message)
            previous_tick = tick

    midi_file.save(output_path)


def generate_midi(checkpoint_path, output_path, bars=8, tempo=120, progress=None):
    with np.load(checkpoint_path, allow_pickle=False) as model:
        W1 = model["W1"]
        b1 = model["b1"]
        W2 = model["W2"]
        b2 = model["b2"]
        seed_contexts = model["seed_contexts"]
        low_pitch = int(model["low_pitch"])
        high_pitch = int(model["high_pitch"])
        step_beats = float(model["step_beats"])
        context_steps = int(model["context_steps"])
        if "role_names" not in model:
            raise ValueError("This is an older model. Train a new model with the labeled-track trainer.")
        role_names = tuple(str(name) for name in model["role_names"])

    if low_pitch != LOW_PITCH or high_pitch != HIGH_PITCH:
        raise ValueError("This checkpoint uses an unsupported pitch range.")
    if role_names != ROLES:
        raise ValueError("This checkpoint uses unsupported part labels. Train a new model.")

    rng = np.random.default_rng()
    history = seed_contexts[rng.integers(len(seed_contexts))].copy()
    pitch_count = high_pitch - low_pitch + 1
    steps_per_bar = int(round(4 / step_beats))
    generated = np.zeros((bars * steps_per_bar, len(ROLES), pitch_count), dtype=np.float32)

    for step in range(len(generated)):
        features = history.reshape(1, -1)
        hidden = np.tanh(features @ W1 + b1)
        logits = (hidden @ W2 + b2)[0].reshape(len(ROLES), pitch_count) / 0.9
        probabilities = _sigmoid(logits)
        frame = np.zeros((len(ROLES), pitch_count), dtype=np.float32)
        for role_index, note_limit in enumerate(ROLE_NOTE_LIMITS):
            role_probabilities = probabilities[role_index]
            selected = np.flatnonzero(
                rng.random(pitch_count) < role_probabilities
            )
            if len(selected) > note_limit:
                strongest = np.argsort(role_probabilities[selected])[-note_limit:]
                selected = selected[strongest]
            if len(selected) == 0 and role_probabilities.max() >= 0.25:
                selected = np.array([int(np.argmax(role_probabilities))])
            frame[role_index, selected] = 1.0

        generated[step] = frame
        history = np.concatenate((history[1:], frame.reshape(1, len(ROLES), -1)), axis=0)

    _write_roll(generated, output_path, step_beats, tempo)
    if progress:
        progress(f"Generated MIDI saved to {output_path}")
    return f"Generated MIDI saved to {output_path}"


class MidiTrainerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MIDI Music Trainer")
        self.root.geometry("560x260")
        self.selected_files = []
        self.messages = queue.Queue()
        self.buttons = []

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text=(
                "Name parts melody1.mid, arp1.mid, chords1.mid; matching numbers "
                "are grouped as one composition. Select at least two aligned "
                "parts per number. Files may be in the same folder."
            ),
            wraplength=500,
        ).pack(anchor="w", pady=(0, 12))

        self.files_label = ttk.Label(frame, text="No MIDI files selected.", wraplength=500)
        self.files_label.pack(anchor="w", pady=(0, 10))

        choose_button = ttk.Button(frame, text="Add MIDI parts", command=self.choose_files)
        clear_button = ttk.Button(frame, text="Clear selection", command=self.clear_files)
        train_button = ttk.Button(frame, text="Train and save model", command=self.train)
        generate_button = ttk.Button(frame, text="Generate MIDI", command=self.generate)
        for button in (choose_button, clear_button, train_button, generate_button):
            button.pack(anchor="w", pady=4)
            self.buttons.append(button)

        self.status = tk.StringVar(value="Ready")
        ttk.Label(frame, textvariable=self.status, wraplength=500).pack(anchor="w", pady=(12, 0))
        self.root.after(100, self.poll_messages)

    def choose_files(self):
        paths = filedialog.askopenfilenames(
            title="Select MIDI training files",
            filetypes=[("MIDI files", "*.mid *.midi"), ("All files", "*.*")],
        )
        if paths:
            known_paths = {str(Path(path).resolve()).casefold() for path in self.selected_files}
            for path in paths:
                resolved = str(Path(path).resolve())
                if resolved.casefold() not in known_paths:
                    self.selected_files.append(resolved)
                    known_paths.add(resolved.casefold())
            self.files_label.config(
                text=f"{len(self.selected_files)} MIDI part file(s) selected."
            )

    def clear_files(self):
        self.selected_files.clear()
        self.files_label.config(text="No MIDI files selected.")

    def train(self):
        if not self.selected_files:
            messagebox.showwarning("No training files", "Choose one or more MIDI files first.")
            return

        checkpoint = filedialog.asksaveasfilename(
            title="Save trained model",
            defaultextension=".npz",
            initialfile="music_model.npz",
            filetypes=[("NumPy model", "*.npz")],
        )
        if checkpoint:
            self.start_worker(train_model, self.selected_files.copy(), checkpoint)

    def generate(self):
        checkpoint = filedialog.askopenfilename(
            title="Choose a trained model",
            filetypes=[("NumPy model", "*.npz"), ("All files", "*.*")],
        )
        if not checkpoint:
            return

        output_path = filedialog.asksaveasfilename(
            title="Save generated MIDI",
            defaultextension=".mid",
            initialfile="generated_music.mid",
            filetypes=[("MIDI files", "*.mid")],
        )
        if output_path:
            self.start_worker(generate_midi, checkpoint, output_path)

    def start_worker(self, operation, *args):
        for button in self.buttons:
            button.configure(state="disabled")
        self.status.set("Working…")
        threading.Thread(
            target=self.run_worker,
            args=(operation, args),
            daemon=True,
        ).start()

    def run_worker(self, operation, args):
        try:
            result = operation(
                *args,
                progress=lambda text: self.messages.put(("status", text)),
            )
        except Exception as error:
            self.messages.put(("error", str(error)))
        else:
            self.messages.put(("done", result))

    def poll_messages(self):
        while True:
            try:
                kind, text = self.messages.get_nowait()
            except queue.Empty:
                break

            self.status.set(text)
            if kind in ("done", "error"):
                for button in self.buttons:
                    button.configure(state="normal")
            if kind == "error":
                messagebox.showerror("MIDI trainer error", text)
            elif kind == "done" and "\n\nSkipped incomplete compositions:" in text:
                messagebox.showwarning("Training completed with skipped parts", text)

        self.root.after(100, self.poll_messages)


if __name__ == "__main__":
    root = tk.Tk()
    MidiTrainerApp(root)
    root.mainloop()
