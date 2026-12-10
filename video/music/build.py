import argparse
import ast
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SONG = os.path.join(HERE, "constructors-opening.music.js")
SCENE = os.path.join(os.path.dirname(HERE), "blender", "scene.py")
OUT = os.path.join(HERE, "out")
WAV = os.path.join(OUT, "constructors_opening_music.wav")
FFMPEG = os.environ.get("FFMPEG", "/opt/homebrew/bin/ffmpeg")
VM = os.environ.get("MUSIC_VM", "music-vm")
VM_WALZER = "~/code/walzer"
VM_SONGS = "walzer-songs"
SEC_PER_BAR = 2.0
TRUE_PEAK_DB = -1.0
FADE_S = 0.5
FPS = 24


def run(cmd, capture=False):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, capture_output=capture, text=True)


def scene_constant(name):
    tree = ast.parse(open(SCENE).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    sys.exit(f"{name} is missing from {SCENE}")


def song_presses(text):
    block = re.search(r"const PRESSES = \[(.*?)\];", text, re.S)
    if not block:
        sys.exit(f"const PRESSES is missing from {SONG}")
    return [float(t) for t in re.findall(r"\[\s*([0-9.]+)\s*,", block.group(1))]


def check_sync(text):
    film = [t for t, _ in scene_constant("PRESSES")]
    song = song_presses(text)
    if film != song:
        sys.exit(f"Remote presses differ. scene.py PRESSES times {film}, song PRESSES {song}: update the song's PRESSES "
                 f"and move its sections to the new shot times, then rebuild.")
    bars = int(re.search(r"const BARS = (\d+);", text).group(1))
    length = (round(scene_constant("DURATION") * FPS) + 1) / FPS
    if bars * SEC_PER_BAR < length:
        sys.exit(f"The song is {bars * SEC_PER_BAR:.1f} s but the film is {length:.3f} s: add bars to the song.")
    return length


def true_peak(path):
    log = run([FFMPEG, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture=True).stderr
    return float(re.findall(r"True peak:\s+Peak:\s+(-?[0-9.]+|-inf) dBFS", log)[-1])


def render(raw):
    name = os.path.basename(SONG)
    run(["scp", "-q", SONG, f"{VM}:{VM_SONGS}/{name}"])
    run(["ssh", VM, f"cd {VM_WALZER} && npm run render -- ~/{VM_SONGS}/{name} --wasm"])
    run(["scp", "-q", f"{VM}:{VM_WALZER}/artifacts/{name.replace('.music.js', '')}-wasm.wav", raw])


def finish(raw, length):
    gain = TRUE_PEAK_DB - 0.1 - true_peak(raw)
    fade = f"afade=t=out:st={length - FADE_S:.4f}:d={FADE_S}"
    run([FFMPEG, "-y", "-loglevel", "error", "-i", raw, "-af", f"volume={min(gain, 0.0):.2f}dB,{fade}", "-t", f"{length:.4f}",
         "-c:a", "pcm_s24le", WAV])
    peak = true_peak(WAV)
    if peak > TRUE_PEAK_DB:
        sys.exit(f"True peak {peak} dBTP is over {TRUE_PEAK_DB}.")
    print(f"{WAV}: {length:.3f} s, true peak {peak} dBTP")


def main():
    argparse.ArgumentParser(description="Render the opening film's music in Walzer on the music VM").parse_args()
    length = check_sync(open(SONG).read())
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    raw = os.path.join(OUT, "walzer_render.wav")
    render(raw)
    finish(raw, length)
    os.remove(raw)


if __name__ == "__main__":
    main()
