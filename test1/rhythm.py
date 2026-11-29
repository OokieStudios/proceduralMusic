import random

def generate_rhythm(beat = 4, bars = 0):
    rhythmList = []

    for bar in range(bars):
        barList = []
        while beat != 0:
            choice = random.randint(1, 4)  # Randomly choose a note duration (1/4, 1/2, 1/8, etc.)
            if choice == 1 and beat >= 0.25:
                barList.append(0.25)  # Eighth note
                beat -= 0.25
            elif choice == 2 and beat >= 0.5:
                barList.append(0.5)  # Quarter note
                beat -= 0.5
            elif choice == 3 and beat >= 1:
                barList.append(1)  # Half note
                beat -= 1
            elif choice == 4 and beat >= 1:
                barList.append(0.3333)
                barList.append(0.3333)
                barList.append(0.3334)  # Triplet
                beat -= 1
        
        rhythmList.append(barList)
        beat = 4  # Reset beat for the next bar

    return rhythmList