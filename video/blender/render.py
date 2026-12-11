import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
CACHE = os.path.join(HERE, "cache")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
FFMPEG = os.environ.get("FFMPEG", "/opt/homebrew/bin/ffmpeg")
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")
MUSIC = os.path.join(ROOT, "video", "music", "out", "constructors_opening_music.wav")
FPS = 24


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def blender(frames, out, engine, samples, pct, aspect="landscape", redo=""):
    run([BLENDER, "-b", "-P", os.path.join(HERE, "scene.py"), "--", "--engine", engine, "--samples", str(samples), "--pct", str(pct), "--frames", frames,
         "--out", out, "--aspect", aspect, "--redo", redo])


def frames_in(d):
    return ["-framerate", str(FPS), "-pattern_type", "glob", "-i", os.path.join(d, "f_*.png")]


def encode(frames_dir, mp4, crf=18, extra=()):
    run([FFMPEG, "-y", "-loglevel", "error", *frames_in(frames_dir), *extra, "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])


def stage_cad():
    run([VENV_PY, os.path.join(ROOT, "cad", "solidcraft", "build.py"), "designs"])
    run([VENV_PY, os.path.join(HERE, "cad_export.py")])


def stage_sheet(engine, samples, pct):
    d = os.path.join(OUT, "sheet_frames")
    blender("sheet", d, engine, samples, pct, redo="sheet")
    run([FFMPEG, "-y", "-loglevel", "error", "-pattern_type", "glob", "-i", os.path.join(d, "f_*.png"), "-vf", "scale=640:-1,tile=4x7:padding=4",
         "-frames:v", "1", os.path.join(OUT, "constructors_sheet.png")])
    shutil.rmtree(d)


def stage_movie(name, engine, samples, pct, crf, aspect, redo):
    if not os.path.exists(MUSIC):
        sys.exit(f"missing {MUSIC}: run python3 video/music/build.py first")
    d = os.path.join(OUT, f"{name}_frames")
    blender("main", d, engine, samples, pct, aspect, redo)
    music = ("-i", MUSIC, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest")
    encode(d, os.path.join(OUT, f"constructors_{name}.mp4"), crf, music)


def stage_loop(engine, samples, pct, redo):
    d = os.path.join(OUT, "loop_frames")
    blender("loop", d, engine, samples, pct, redo=redo)
    shutil.copy(os.path.join(d, sorted(os.listdir(d))[0]), os.path.join(OUT, "constructors_poster.png"))
    run([FFMPEG, "-y", "-loglevel", "error", "-i", os.path.join(OUT, "constructors_poster.png"), "-q:v", "2", os.path.join(OUT, "constructors_poster.jpg")])
    filt = "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[v]"
    run([FFMPEG, "-y", "-loglevel", "error", *frames_in(d), "-filter_complex", filt, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         os.path.join(OUT, "constructors_loop.mp4")])
    run([FFMPEG, "-y", "-loglevel", "error", "-i", os.path.join(OUT, "constructors_loop.mp4"), "-c:v", "libvpx-vp9", "-crf", "34", "-b:v", "0", "-an",
         os.path.join(OUT, "constructors_loop.webm")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stages", nargs="*", default=["cad", "sheet", "final", "loop", "clean"])
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--redo", default="", help="frames to render again even if their PNG exists, e.g. 1055-1116,1151-1315 or main")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for st in a.stages:
        if st == "cad":
            stage_cad()
        elif st == "sheet":
            stage_sheet("BLENDER_EEVEE", 16, 33)
        elif st == "animatic":
            stage_movie("animatic", "BLENDER_EEVEE", 8, 50, 26, "landscape", a.redo)
        elif st == "animatic_portrait":
            stage_movie("animatic_portrait", "BLENDER_EEVEE", 8, 50, 26, "portrait", a.redo)
        elif st == "final":
            stage_movie("opening", "CYCLES", a.samples, 100, 18, "landscape", a.redo)
        elif st == "final_portrait":
            stage_movie("opening_portrait", "CYCLES", a.samples, 100, 18, "portrait", a.redo)
        elif st == "loop":
            stage_loop("CYCLES", a.samples, 100, a.redo)
        elif st == "clean":
            shutil.rmtree(CACHE, ignore_errors=True)
        else:
            sys.exit(f"unknown stage {st}")


if __name__ == "__main__":
    main()
