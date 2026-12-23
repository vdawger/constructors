"""Net classes for JLC 2-layer (5/5 mil capable): Default 0.15/0.127, Power 0.25/0.127 (0.6 A motor current; ~1 A capacity at 1 oz outer, IPC-2221 est.). Saved into .kicad_pro by SaveBoard."""
import pcbnew
from kigen import POWER_NETS, board_net
def setup_classes(b):
    ds = b.GetDesignSettings(); ns = ds.m_NetSettings
    d = ns.GetDefaultNetclass(); d.SetTrackWidth(pcbnew.FromMM(0.15)); d.SetClearance(pcbnew.FromMM(0.127))
    d.SetViaDiameter(pcbnew.FromMM(0.6)); d.SetViaDrill(pcbnew.FromMM(0.3))
    nc = pcbnew.NETCLASS("Power"); nc.SetTrackWidth(pcbnew.FromMM(0.25)); nc.SetClearance(pcbnew.FromMM(0.127))
    nc.SetViaDiameter(pcbnew.FromMM(0.6)); nc.SetViaDrill(pcbnew.FromMM(0.3)); nc.SetPriority(0)
    ns.SetNetclass("Power", nc)
    for n in POWER_NETS:
        ns.SetNetclassPatternAssignment(board_net(n), "Power")
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3); ds.m_MinClearance = pcbnew.FromMM(0.127)
    ds.m_TrackMinWidth = pcbnew.FromMM(0.127); ds.m_ViasMinSize = pcbnew.FromMM(0.45); ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
    ds.m_ViasMinAnnularWidth = pcbnew.FromMM(0.13)
    try:
        ns.RecomputeEffectiveNetclasses()
    except Exception:
        pass
    b.SynchronizeNetsAndNetClasses(True)
