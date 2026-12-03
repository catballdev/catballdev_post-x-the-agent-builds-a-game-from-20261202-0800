import wave
import numpy as np

SR = 44100
DURATION = 38.0
BPM = 120.0
STEP_S = 60.0 / BPM / 4.0  # 0.125s per 16th note


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def synth_music(out_path: str = "video/music.wav") -> None:
    n_samples = int(DURATION * SR)
    t = np.arange(n_samples, dtype=np.float64) / SR
    rng = np.random.default_rng(20261202)

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    # 4-bar chord progression (Am - F - C - G), each chord lasts 16 steps (2.0s)
    chords = [
        [57, 60, 64, 67],  # Am7
        [53, 57, 60, 64],  # Fmaj7
        [60, 64, 67, 71],  # Cmaj7
        [55, 59, 62, 67],  # G6
    ]
    bass_roots = [45, 41, 48, 43]  # A2, F2, C3, G2
    arp_pattern = [0, 1, 2, 3, 2, 1, 2, 3]

    total_steps = int(DURATION / STEP_S)
    for step in range(total_steps):
        start_idx = int(step * STEP_S * SR)
        if start_idx >= n_samples:
            break
        bar_idx = (step // 16) % len(chords)
        chord = chords[bar_idx]
        step_in_bar = step % 16

        # Soft kick on every quarter beat (steps 0, 4, 8, 12)
        if step_in_bar % 4 == 0:
            k_len = min(int(0.18 * SR), n_samples - start_idx)
            kt = np.arange(k_len, dtype=np.float64) / SR
            freq_env = 46.0 + 95.0 * np.exp(-kt * 28.0)
            phase = 2.0 * np.pi * np.cumsum(freq_env) / SR
            kick = np.sin(phase) * np.exp(-kt * 16.0) * 0.42
            left[start_idx:start_idx + k_len] += kick
            right[start_idx:start_idx + k_len] += kick

        # Soft hat on off-beats and subtle 16ths
        if step_in_bar % 2 == 1:
            h_len = min(int(0.055 * SR), n_samples - start_idx)
            ht = np.arange(h_len, dtype=np.float64) / SR
            noise = rng.standard_normal(h_len)
            hp = np.diff(noise, prepend=noise[0])
            amp = 0.085 if step_in_bar % 4 == 2 else 0.04
            hat = hp * np.exp(-ht * 65.0) * amp
            left[start_idx:start_idx + h_len] += hat * 0.9
            right[start_idx:start_idx + h_len] += hat * 1.1

        # Warm triangle bass on 8th notes
        if step_in_bar % 2 == 0:
            b_len = min(int(0.22 * SR), n_samples - start_idx)
            bt = np.arange(b_len, dtype=np.float64) / SR
            note = bass_roots[bar_idx] + (12 if step_in_bar % 4 == 2 else 0)
            f = midi_to_hz(note)
            tri = (2.0 / np.pi) * np.arcsin(np.sin(2.0 * np.pi * f * bt))
            env = np.minimum(bt / 0.008, 1.0) * np.exp(-bt * 7.5)
            bass = tri * env * 0.24
            left[start_idx:start_idx + b_len] += bass
            right[start_idx:start_idx + b_len] += bass

        # Upbeat chiptune arpeggio on every 16th note
        a_len = min(int(0.14 * SR), n_samples - start_idx)
        at = np.arange(a_len, dtype=np.float64) / SR
        arp_note = chord[arp_pattern[step % len(arp_pattern)]] + (12 if (step // 8) % 2 == 1 else 0)
        fa = midi_to_hz(arp_note)
        pulse = np.where((at * fa) % 1.0 < 0.32, 1.0, -1.0)
        sine = np.sin(2.0 * np.pi * fa * at)
        tone = 0.45 * pulse + 0.55 * sine
        a_env = np.minimum(at / 0.005, 1.0) * np.exp(-at * 15.0)
        arp_sig = tone * a_env * 0.16
        pan = 0.42 + 0.16 * np.sin(step * 0.5)
        left[start_idx:start_idx + a_len] += arp_sig * (1.0 - pan * 0.35)
        right[start_idx:start_idx + a_len] += arp_sig * (0.65 + pan * 0.35)

    # Smooth fade-in and gentle ending fade
    fade_in = int(0.08 * SR)
    fade_out = int(0.8 * SR)
    left[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    right[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    left[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    right[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    stereo = np.stack([left, right], axis=1)
    stereo = np.tanh(stereo * 1.15) * 0.82
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


if __name__ == "__main__":
    synth_music()
    print("Wrote video/music.wav")
