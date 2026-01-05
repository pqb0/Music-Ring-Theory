import pygame
import numpy as np
import random

# -------------------------------
# Audio helpers
# -------------------------------
def pitch_to_freq(pc, octave=4):
    C4 = 261.63
    semitone_ratio = 2 ** (1/12)
    n = (octave - 4) * 12 + pc
    return C4 * semitone_ratio ** n

def chord_to_wave(chord, duration=0.8, fs=44100):
    t = np.linspace(0, duration, int(fs*duration), endpoint=False)
    wave = np.zeros_like(t)
    for pc in chord:
        freq = pitch_to_freq(pc)
        env = np.sin(np.pi*t/duration)
        wave += 0.2*np.sin(2*np.pi*freq*t)*env
    wave /= len(chord)
    return np.int16(wave*32767)

def play_chord(chord):
    wave = chord_to_wave(chord)
    stereo_wave = np.column_stack((wave, wave))
    sound = pygame.sndarray.make_sound(stereo_wave)
    sound.play()

# -------------------------------
# Dissonance metric
# -------------------------------
def dissonance(chord1, chord2):
    return len(set(chord1).symmetric_difference(set(chord2)))

# -------------------------------
# Initialize Pygame and mixer
# -------------------------------
pygame.init()
pygame.mixer.quit()
pygame.mixer.init(frequency=44100, size=-16, channels=2)  # stereo

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Random Synthetic Cadences")
clock = pygame.time.Clock()

# -------------------------------
# Define chords and nodes
# -------------------------------
nodes = {
    "Dim1": [3,6,9],
    "Dim2": [1,4,7],
    "Synthetic Tonic": [0,1,4,6,8,9]
}

positions = {
    "Dim1": np.array([300, 400], dtype=float),
    "Dim2": np.array([500, 400], dtype=float),
    "Synthetic Tonic": np.array([400, 150], dtype=float)
}

NODE_COLOR = (135,206,250)
TONIC_COLOR = (144,238,144)
CLUSTER_COLOR = (200,200,200)
ARROW_COLOR = (255,0,0)

# -------------------------------
# Generate random starting chord
# -------------------------------
def random_chord():
    # Pick 3-6 random pitch classes for a starting chord
    size = random.randint(3,6)
    return random.sample(range(12), size)

arrow_pos = np.array([random.randint(50, WIDTH-50), random.randint(50, HEIGHT-50)], dtype=float)
current_chord = random_chord()
play_chord(current_chord)

# Flow computation: generate next step toward synthetic tonic via clusters
def compute_next_chord(current):
    candidates = list(nodes.values()) + [nodes["Synthetic Tonic"]]
    return min(candidates, key=lambda c: dissonance(c, nodes["Synthetic Tonic"]))

target_chord = compute_next_chord(current_chord)
for name, chord in nodes.items():
    if chord == target_chord:
        target_pos = positions[name]
        break
else:
    target_pos = np.array([WIDTH//2, HEIGHT//2], dtype=float)

# -------------------------------
# Main loop
# -------------------------------
running = True
speed = 2.0

while running:
    screen.fill((30,30,30))
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            # Random new starting chord on click
            current_chord = random_chord()
            arrow_pos = np.array(event.pos, dtype=float)
            play_chord(current_chord)
            target_chord = compute_next_chord(current_chord)
            for name, chord in nodes.items():
                if chord == target_chord:
                    target_pos = positions[name]
                    break
            else:
                target_pos = np.array([WIDTH//2, HEIGHT//2], dtype=float)

    # -------------------------------
    # Draw nodes and basins
    # -------------------------------
    for name, pos in positions.items():
        color = TONIC_COLOR if name=="Synthetic Tonic" else CLUSTER_COLOR
        radius = 60 if name=="Synthetic Tonic" else 40
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(s, color+(50,), pos.astype(int))
        screen.blit(s, (0,0))

    for name, pos in positions.items():
        color = NODE_COLOR
        if name=="Synthetic Tonic":
            color = TONIC_COLOR
        elif name.startswith("Dim"):
            color = CLUSTER_COLOR
        pygame.draw.circle(screen, color, pos.astype(int), 25)
        font = pygame.font.SysFont(None, 24)
        label = font.render(f"{name}", True, (0,0,0))
        screen.blit(label, (pos[0]-30,pos[1]-35))
        pc_label = font.render(f"{nodes[name]}", True, (0,0,0))
        screen.blit(pc_label, (pos[0]-30,pos[1]+30))

    # -------------------------------
    # Animate arrow toward target chord
    # -------------------------------
    if target_pos is not None:
        direction = target_pos - arrow_pos
        distance = np.linalg.norm(direction)
        if distance < speed:
            arrow_pos = target_pos.copy()
            current_chord = target_chord
            # Play chord when reached
            play_chord(current_chord)
            # Compute next target if not tonic
            if current_chord != nodes["Synthetic Tonic"]:
                target_chord = compute_next_chord(current_chord)
                for name, chord in nodes.items():
                    if chord == target_chord:
                        target_pos = positions[name]
                        break
                else:
                    target_pos = np.array([WIDTH//2, HEIGHT//2], dtype=float)
            else:
                target_pos = None
        else:
            arrow_pos += speed * direction / distance

        pygame.draw.circle(screen, ARROW_COLOR, arrow_pos.astype(int), 10)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
