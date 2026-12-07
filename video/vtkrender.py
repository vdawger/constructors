"""VTK offscreen renders of STL sets (run under xvfb-run)."""
import os, sys, glob, json
import vtk
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, "exports"); REN = os.path.join(HERE, "renders")
def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
def render(items, out, az=-35, el=28, title=None, w=1400, h=1000, zoom=1.0, pos=(1, -1, 0.6)):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1); ren.SetBackground2(0.86, 0.89, 0.94); ren.GradientBackgroundOn()
    for path, color in items:
        r = vtk.vtkSTLReader(); r.SetFileName(path)
        n = vtk.vtkPolyDataNormals(); n.SetInputConnection(r.GetOutputPort()); n.SetFeatureAngle(35); n.SplittingOn()
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
        a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*hexrgb(color))
        p.SetAmbient(0.25); p.SetDiffuse(0.75); p.SetSpecular(0.25); p.SetSpecularPower(25)
        ren.AddActor(a)
    if title:
        t = vtk.vtkTextActor(); t.SetInput(title); t.GetTextProperty().SetFontSize(26); t.GetTextProperty().SetColor(0.1, 0.1, 0.1)
        t.SetPosition(20, h - 50); ren.AddActor2D(t)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(w, h); win.SetMultiSamples(8)
    cam = ren.GetActiveCamera(); cam.SetViewUp(0, 0, 1); cam.SetPosition(*pos); cam.SetFocalPoint(0, 0, 0)
    ren.ResetCamera(); cam.Azimuth(az); cam.Elevation(el); cam.OrthogonalizeViewUp(); ren.ResetCamera(); cam.Zoom(zoom)
    win.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(win); f.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(out); wr.SetInputConnection(f.GetOutputPort()); wr.Write(); print("wrote", out)
E = lambda n: os.path.join(EXP, n)
ALU, PLA, GRY, BLK, RED, GRN, BAT, BLU = "#b9bec6", "#f2b705", "#7d8590", "#2b2b2b", "#c0392b", "#1e7a3c", "#39424e", "#2e86de"
def vehicle():
    base = [(E("chassis_formed.stl"), ALU)] + [(E(n + ".stl"), GRY) for n in ("drive_pod_left", "drive_pod_right", "front_bearing_block_left", "front_bearing_block_right", "belt_tensioner_arm_left", "belt_tensioner_arm_right")]
    for p in glob.glob(E("_ref_*.stl")):
        k = os.path.basename(p)
        base.append((p, BLK if ("wheel" in k or "belt" in k) else GRY if "bearing" in k else RED if "n20" in k else GRN if "pcb" in k else BAT if "battery" in k else PLA))
    render(base + [(E("deck_14x9.stl"), PLA)], os.path.join(REN, "vehicle_assembly_iso.png"), az=-20, el=25, title="Vehicle v0.3: 5052 chassis, 4WD via GT2 belt per side, LEGO 56145 wheels")
    render(base, os.path.join(REN, "vehicle_no_deck_iso.png"), az=160, el=30, title="Deck removed: PCB (green) + 4xAA envelope")
    render(base, os.path.join(REN, "vehicle_underside.png"), az=-25, el=-40, title="Underside: N20 motors, 10T:20T m1 stage, GT2 belts to front axle")
    render([b for b in base if "wheel_-1" not in b[0]], os.path.join(REN, "vehicle_belt_side.png"), az=0, el=0, pos=(0.05, -1, 0.05), title="Right side: rear 20T pulley -> 200 mm GT2 belt -> front 20T pulley, swing-arm tensioner", zoom=1.3)
    render([(E("chassis_formed.stl"), ALU)], os.path.join(REN, "chassis_formed.png"), az=-25, el=30, title="Formed chassis (bends drawn sharp)")
    render([(E("deck_14x9.stl"), PLA)], os.path.join(REN, "deck.png"), az=-25, el=40, title="Printed deck 14x9 studs")
    for n, c in (("gear_20T_m1", PLA), ("pinion_10T_m1", PLA), ("coupler_n20_to_cross", PLA), ("drive_pod_left", GRY), ("front_bearing_block_left", GRY),
                 ("gt2_pulley_20T_lego_cross", PLA), ("belt_tensioner_arm_left", GRY)):
        render([(E(n + ".stl"), c)], os.path.join(REN, "part_" + n + ".png"), az=-30, el=35, title=n, w=700, h=600)
def remote():
    refs = [(p, GRN if "pcb" in p else "#dddddd" if "module" in p else BLK if "switch" in p else BAT) for p in glob.glob(E("_rref_*.stl"))]
    caps = [(p, RED) for p in glob.glob(E("_rcap_*.stl"))]
    render([(E("remote_shell_bottom.stl"), BLU), (E("remote_shell_top.stl"), PLA)] + caps, os.path.join(REN, "remote_shell_iso.png"), az=-15, el=40, title="Remote v0: 2-part printed shell")
    render([(E("remote_shell_bottom.stl"), BLU)] + refs, os.path.join(REN, "remote_open.png"), az=-15, el=45, title="Top shell removed: PCB over 2xAA bay")
    render([(E("remote_shell_bottom.stl"), BLU)] + [r for r in refs if "battery" in r[0]], os.path.join(REN, "remote_bottom_shell.png"), az=-15, el=55, title="Bottom shell: battery ribs + screw bosses")
    render([(E("remote_shell_top_print.stl"), PLA)], os.path.join(REN, "remote_top_shell_inside.png"), az=-15, el=55, title="Top shell (print orientation, inside view)")
if __name__ == "__main__":
    for w in sys.argv[1:] or ["vehicle"]: globals()[w]()
