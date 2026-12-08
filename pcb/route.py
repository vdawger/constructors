"""Autoroute with Freerouting v2.1 (headless, time-boxed): board -> DSN -> freerouting -> SES -> board.
The placement-only board is kept as <name>_placed.kicad_pcb; the routed + zone-filled board replaces <name>.kicad_pcb.
usage: python3 route.py <board.kicad_pcb> [timeout_s] [max_passes]"""
import sys, os, shutil, subprocess, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from netclasses import setup_classes
JAR = os.environ.get("FR_JAR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "freerouting.jar")
POUR = "--pour-gnd" in sys.argv; sys.argv = [a for a in sys.argv if a != "--pour-gnd"]   # GND left to pours + stitch.py
KEEP = "--keep" in sys.argv; sys.argv = [a for a in sys.argv if a != "--keep"]   # --keep: keep existing tracks (repair pass)
path = sys.argv[1]; tmo = int(sys.argv[2]) if len(sys.argv) > 2 else 600; mp = sys.argv[3] if len(sys.argv) > 3 else "30"
base = path[:-len(".kicad_pcb")]
placed = base + "_placed.kicad_pcb"
shutil.copy(path, placed)
b = pcbnew.LoadBoard(placed); setup_classes(b)
if not KEEP:
    for t in list(b.GetTracks()):
        b.Delete(t)
for z in [z for z in b.Zones() if not z.GetIsRuleArea()]:
    b.Delete(z)
if POUR:
    for p in b.GetPads():
        if p.GetNetname() == "/GND":
            p.SetNetCode(0)
dsn, ses = base + ".dsn", base + ".ses"
if os.path.exists(ses): os.remove(ses)
pcbnew.ExportSpecctraDSN(b, dsn)
cmd = ["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", mp, "-mt", "1"] + ([] if "1.9" in JAR else ["--gui.enabled=false"])
if "1.9" in JAR: cmd = ["xvfb-run", "-a"] + cmd
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=tmo)
    print(r.stdout[-3000:], r.stderr[-800:])
except subprocess.TimeoutExpired as e:
    print("FREEROUTING TIMEOUT after", tmo, "s"); print((e.stdout or b"")[-2000:])
if not os.path.exists(ses):
    print("NO SES produced"); sys.exit(2)
# import in a fresh process (a second LoadBoard in the same process returns a dead SwigPyObject)
imp = ("import sys, pcbnew; sys.path.insert(0, %r); from netclasses import setup_classes; b = pcbnew.LoadBoard(%r); setup_classes(b); "
       "print('SES import', pcbnew.ImportSpecctraSES(b, %r)); import cleanup; print('dangling removed', cleanup.remove_dangling(b)); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(%r, b); print('saved', %r)"
       % (os.path.dirname(os.path.abspath(__file__)), placed, ses, path, path))
print(subprocess.run([sys.executable, "-c", imp], capture_output=True, text=True).stdout)
