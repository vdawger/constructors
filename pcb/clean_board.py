"""Remove autorouter stubs/duplicates, refill zones, open U4 silk at the antenna end. usage: python3 clean_board.py board.kicad_pcb"""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cleanup
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path)
    print("removed", cleanup.remove_dangling(b))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
