import json
import subprocess
import sys

CLI = "/Users/willviana/code/solidcraft/target/release/solidcraft-cli"

for name in sys.argv[1:]:
    out = subprocess.run([CLI, "commands", name], capture_output=True, text=True).stdout
    d = json.loads(out)
    cmds = d if isinstance(d, list) else d.get("commands", d)
    for c in cmds:
        if c["id"] == name:
            print("##", c["id"], "|", c.get("params", ""))
            print()
