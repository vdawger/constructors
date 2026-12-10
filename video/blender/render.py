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
FPS = 24
MAIN = (1, 1609)
LOOP = (1633, 1729)
SHEET_TIMES = [0.5, 2.4, 4.5, 6.5, 9.0, 11.0, 12.3, 14.0, 16.0, 18.5, 20.5, 23.0, 25.0, 28.0, 29.5, 33.0, 35.5, 37.5, 39.0, 42.5, 44.5, 47.0, 52.0,
               54.0, 56.5, 60.0, 63.0, 66.9]


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def blender(frames, out, engine, samples, pct):
    run([BLENDER, "-b", "-P", os.path.join(HERE, "scene.py"), "--", "--engine", engine, "--samples", str(samples), "--pct", str(pct), "--frames", frames,
         "--out", out])


def encode(frames_dir, mp4, start, crf=18, extra=()):
    run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(start), "-i", os.path.join(frames_dir, "f_%04d.png"),
         *extra, "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])


def stage_cad():
    run([VENV_PY, os.path.join(ROOT, "cad", "solidcraft", "build.py"), "designs"])
    run([VENV_PY, os.path.join(HERE, "cad_export.py")])


def stage_sheet(engine, samples, pct):
    d = os.path.join(OUT, "sheet_frames")
    frames = ",".join(str(int(round(t * FPS)) + 1) for t in SHEET_TIMES)
    blender(frames, d, engine, samples, pct)
    run([FFMPEG, "-y", "-loglevel", "error", "-pattern_type", "glob", "-i", os.path.join(d, "f_*.png"), "-vf", "scale=640:-1,tile=4x7:padding=4",
         "-frames:v", "1", os.path.join(OUT, "constructors_sheet.png")])
    shutil.rmtree(d)


def stage_movie(name, engine, samples, pct, crf):
    d = os.path.join(OUT, f"{name}_frames")
    blender(f"{MAIN[0]}-{MAIN[1]}", d, engine, samples, pct)
    encode(d, os.path.join(OUT, f"constructors_{name}.mp4"), MAIN[0], crf)
    shutil.rmtree(d)


def stage_loop(engine, samples, pct):
    d = os.path.join(OUT, "loop_frames")
    blender(f"{LOOP[0]}-{LOOP[1]}", d, engine, samples, pct)
    shutil.copy(os.path.join(d, f"f_{LOOP[0]:04d}.png"), os.path.join(OUT, "constructors_poster.png"))
    run([FFMPEG, "-y", "-loglevel", "error", "-i", os.path.join(OUT, "constructors_poster.png"), "-q:v", "2", os.path.join(OUT, "constructors_poster.jpg")])
    filt = "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[v]"
    run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(LOOP[0]), "-i", os.path.join(d, "f_%04d.png"),
         "-filter_complex", filt, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         os.path.join(OUT, "constructors_loop.mp4")])
    run([FFMPEG, "-y", "-loglevel", "error", "-i", os.path.join(OUT, "constructors_loop.mp4"), "-c:v", "libvpx-vp9", "-crf", "34", "-b:v", "0", "-an",
         os.path.join(OUT, "constructors_loop.webm")])
    shutil.rmtree(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stages", nargs="*", default=["cad", "sheet", "final", "loop", "clean"])
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for st in a.stages:
        if st == "cad":
            stage_cad()
        elif st == "sheet":
            stage_sheet("BLENDER_EEVEE", 16, 33)
        elif st == "animatic":
            stage_movie("animatic", "BLENDER_EEVEE", 8, 50, 26)
        elif st == "final":
            stage_movie("opening", "CYCLES", a.samples, 100, 18)
        elif st == "loop":
            stage_loop("CYCLES", a.samples, 100)
        elif st == "clean":
            shutil.rmtree(CACHE, ignore_errors=True)
        else:
            sys.exit(f"unknown stage {st}")


if __name__ == "__main__":
    main()
