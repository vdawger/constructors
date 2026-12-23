"""Compare the netlist KiCad reads from each drawn schematic with the pin maps in gen.py."""
import os, subprocess, sys, tempfile
from typing import Dict, Tuple
from kigen import KICAD_CLI, board_net
from sexpr import parse, find, find1
def drawn(sch: str) -> Dict[Tuple[str, str], str]:
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "x.net")
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", "-o", out, sch], check=True, capture_output=True)
        nets = find(find1(parse(open(out).read()), "nets"), "net")
    return {(find1(n, "ref")[1], find1(n, "pin")[1]): find1(net, "name")[1] for net in nets for n in find(net, "node")}
def main() -> int:
    import gen
    failed = False
    for name, make in gen.BOARDS.items():
        want = {(p.ref, num): board_net(net) for p in make()["parts"] if p.on_board for num, net in p.pinmap.items() if net}
        got = {k: v for k, v in drawn(os.path.join(gen.HERE, name, name + ".kicad_sch")).items() if not v.startswith("unconnected-")}
        bad = 0
        for k in sorted(set(want) | set(got)):
            if want.get(k) != got.get(k):
                bad += 1
                print(f"{name} {k[0]}.{k[1]}: gen.py says {want.get(k)}, the drawing says {got.get(k)}")
        print(f"{name}: {len(want)} connected pins, drawing matches gen.py" if not bad else f"{name}: drawing does not match gen.py")
        failed = failed or bad > 0
    return 1 if failed else 0
if __name__ == "__main__":
    sys.exit(main())
