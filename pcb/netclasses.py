"""Net classes for JLCPCB two-layer boards, 1 oz copper."""
import pcbnew
from kigen import BATTERY_NETS, POWER_NETS, board_net
mm = pcbnew.FromMM
EDGE_CLEARANCE = 0.3
def setup_classes(b, power_clearance=0.15):
    ds = b.GetDesignSettings()
    ns = ds.m_NetSettings
    power, battery = pcbnew.NETCLASS("Power"), pcbnew.NETCLASS("Battery")
    battery.SetPriority(0)
    power.SetPriority(1)
    for nc, width, clearance in ((ns.GetDefaultNetclass(), 0.2, 0.13), (power, 0.4, power_clearance), (battery, 0.8, power_clearance)):
        nc.SetTrackWidth(mm(width))
        nc.SetClearance(mm(clearance))
        nc.SetViaDiameter(mm(0.5))
        nc.SetViaDrill(mm(0.3))
    for nc, nets in ((power, POWER_NETS), (battery, BATTERY_NETS)):
        ns.SetNetclass(nc.GetName(), nc)
        for net in nets:
            ns.SetNetclassPatternAssignment(board_net(net), nc.GetName())
    ds.m_CopperEdgeClearance = mm(EDGE_CLEARANCE)
    ds.m_MinClearance = mm(0.127)
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_ViasMinAnnularWidth = mm(0.1)
    ds.m_HoleClearance = mm(0.2)
    ds.m_MinResolvedSpokes = 1
    ds.m_MinThroughDrill = mm(0.3)
    ns.RecomputeEffectiveNetclasses()
    b.SynchronizeNetsAndNetClasses(True)
