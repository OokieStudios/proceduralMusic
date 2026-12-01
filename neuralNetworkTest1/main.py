import random
import numpy as np
from midiutil import MIDIFile

notes = [
    60, 62, 64, 67, 65, 64, 62, 60,
    60, 62, 64, 67, 65, 64, 62, 60,
    64, 65, 67, 69, 67, 65, 64, 62,
]

LOW_PITCH = 48
HIGH_PITCH = 72
vocabSize = HIGH_PITCH - LOW_PITCH + 1

encoded = np.array(notes) - LOW_PITCH  # Encode notes to a range starting from 0

contextSize = 4  # Number of previous notes to consider for prediction

contexts = [
    encoded[i:i + contextSize]
    for i in range(len(encoded) - contextSize)
]

targets = [
    encoded[i + contextSize]
    for i in range(len(encoded) - contextSize)
]

X = np.eye(vocabSize)[contexts]
X = X.reshape(len(contexts), -1)
y = np.array(targets)

rng = np.random.default_rng(1)  # Random number generator for reproducibility
inputSize = contextSize * vocabSize
hiddenSize = 128

W1 = rng.normal(0, 0.1, (inputSize, hiddenSize))
b1 = np.zeros(hiddenSize)
W2 = rng.normal(0, 0.1, (hiddenSize, vocabSize))
b2 = np.zeros(vocabSize)

hidden = np.tanh(X @ W1 + b1)
logits = hidden @ W2 + b2

scores = logits - logits.max(axis=1, keepdims=True)
probabilities = np.exp(scores)
probabilities /= probabilities.sum(axis=1, keepdims=True)

learningRate = 0.1

for epoch in range(1500):
    hidden = np.tanh(X @ W1 + b1)
    logits = hidden @ W2 + b2

    scores = logits - logits.max(axis=1, keepdims=True)
    probabilities = np.exp(scores)
    probabilities /= probabilities.sum(axis=1, keepdims=True)

    loss = -np.log(probabilities[np.arange(len(y)), y]).mean()

    dLogits = probabilities.copy()
    dLogits[np.arange(len(y)), y] -= 1
    dLogits /= len(y)

    dW2 = hidden.T @ dLogits
    db2 = dLogits.sum(axis=0)

    dHidden = dLogits @ W2.T
    dHidden *= 1 - hidden ** 2
    dW1 = X.T @ dHidden
    db1 = dHidden.sum(axis=0)

    W1 -= learningRate * dW1
    b1 -= learningRate * db1
    W2 -= learningRate * dW2
    b2 -= learningRate * db2

    if epoch % 300 == 0:
        print(f"Epoch {epoch}, Loss: {loss:.4f}")

generated = list(encoded[:contextSize])

for _ in range(32):
    recent = generated[-contextSize:]
    inputRow = np.eye(vocabSize)[recent].reshape(1, -1)

    hidden = np.tanh(inputRow @ W1 + b1)
    logits = hidden @ W2 + b2

    scores = logits[0] - logits[0].max()
    probabilities = np.exp(scores)
    probabilities /= probabilities.sum()

    nextNote = np.random.choice(vocabSize, p=probabilities)
    generated.append(int(nextNote))


midi = MIDIFile(1)
midi.addTempo(0, 0, 120)

for step, note in enumerate(generated):
    pitch = LOW_PITCH + note
    startTime = step * 0.5
    duration = 0.5

    midi.addNote(0, 0, pitch, startTime, duration, 90)

with open("output.mid", "wb") as output_file:
    midi.writeFile(output_file)