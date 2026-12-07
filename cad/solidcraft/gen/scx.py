import json
import subprocess
import sys
from typing import Optional

CLI = "/Users/willviana/code/solidcraft/target/release/solidcraft-cli"


def exec_cmd(design: str, command: str, params: dict, save: Optional[str] = None, timeout: int = 3000) -> dict:
    args = [CLI, "exec", "--in", design]
    if save:
        args += ["--save", save]
    args += [command, json.dumps(params)]
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{command} failed: {r.stderr.strip()[-2000:]}")
    return json.loads(r.stdout)


def run_script(script: str, design_in: Optional[str] = None, save: Optional[str] = None, results: bool = True, timeout: int = 3000):
    args = [CLI, "run", script]
    if design_in:
        args += ["--in", design_in]
    if save:
        args += ["--save", save]
    if results:
        args += ["--results"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"run {script} failed: {r.stderr.strip()[-3000:]}\n{r.stdout[-3000:]}")
    return json.loads(r.stdout) if results and r.stdout.strip() else None


def snapshot(design: str, out: str, width: int = 1600, height: int = 1100, view: Optional[str] = None, camera: Optional[dict] = None,
             extra=(), timeout: int = 1200) -> dict:
    args = [CLI, "snapshot", design, "--out", out, "--width", str(width), "--height", str(height)]
    if camera:
        args += ["--camera", json.dumps(camera)]
    elif view:
        args += ["--view", view]
    args += list(extra)
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"snapshot failed: {r.stderr.strip()[-2000:]}")
    return json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}


if __name__ == "__main__":
    out = exec_cmd(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
    print(json.dumps(out)[:4000])
