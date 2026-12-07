import json
import os
import sys

import vtkmodules.vtkInteractionStyle as vtk_style
import vtkmodules.vtkRenderingFreeType as vtk_freetype
import vtkmodules.vtkRenderingOpenGL2 as vtk_opengl
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
from vtkmodules.vtkFiltersSources import vtkCubeSource
from vtkmodules.vtkIOGeometry import vtkSTLReader
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingCore import (vtkActor, vtkLight, vtkPolyDataMapper, vtkRenderer, vtkRenderWindow,
                                         vtkTextActor, vtkWindowToImageFilter)


VTK_BACKENDS = (vtk_style, vtk_freetype, vtk_opengl)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def actor_for(path, color, opacity=1.0):
    r = vtkSTLReader()
    r.SetFileName(path)
    n = vtkPolyDataNormals()
    n.SetInputConnection(r.GetOutputPort())
    n.SetFeatureAngle(35)
    n.SplittingOn()
    m = vtkPolyDataMapper()
    m.SetInputConnection(n.GetOutputPort())
    a = vtkActor()
    a.SetMapper(m)
    p = a.GetProperty()
    p.SetColor(*hexrgb(color))
    p.SetAmbient(0.28)
    p.SetDiffuse(0.75)
    p.SetSpecular(0.18)
    p.SetSpecularPower(20)
    p.SetOpacity(opacity)
    return a


def ground(bounds):
    xmin, xmax, ymin, ymax = bounds
    c = vtkCubeSource()
    c.SetBounds(xmin, xmax, ymin, ymax, -1.2, -0.2)
    m = vtkPolyDataMapper()
    m.SetInputConnection(c.GetOutputPort())
    a = vtkActor()
    a.SetMapper(m)
    a.GetProperty().SetColor(0.93, 0.94, 0.95)
    a.GetProperty().SetAmbient(0.6)
    a.GetProperty().SetDiffuse(0.4)
    return a


def render(scene):
    w, h = scene.get("size", (1600, 1100))
    ren = vtkRenderer()
    ren.SetBackground(1, 1, 1)
    ren.SetBackground2(0.84, 0.88, 0.93)
    ren.GradientBackgroundOn()
    for path, color, opacity in scene["items"]:
        ren.AddActor(actor_for(path, color, opacity))
    if scene.get("ground"):
        ren.AddActor(ground(scene["ground"]))
    ren.RemoveAllLights()
    for pos, inten in (((1, -1, 1.4), 0.75), ((-1, 0.6, 0.8), 0.35), ((0.2, 1, 0.3), 0.25)):
        lt = vtkLight()
        lt.SetLightTypeToCameraLight()
        lt.SetPosition(*pos)
        lt.SetFocalPoint(0, 0, 0)
        lt.SetIntensity(inten)
        ren.AddLight(lt)
    if scene.get("title"):
        t = vtkTextActor()
        t.SetInput(scene["title"])
        tp = t.GetTextProperty()
        tp.SetFontSize(28)
        tp.SetColor(0.12, 0.12, 0.14)
        tp.BoldOn()
        t.SetPosition(28, h - 56)
        ren.AddViewProp(t)
    if scene.get("subtitle"):
        t = vtkTextActor()
        t.SetInput(scene["subtitle"])
        tp = t.GetTextProperty()
        tp.SetFontSize(20)
        tp.SetColor(0.25, 0.27, 0.3)
        t.SetPosition(28, h - 92)
        ren.AddViewProp(t)
    win = vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.AddRenderer(ren)
    win.SetSize(w, h)
    win.SetMultiSamples(8)
    cam = ren.GetActiveCamera()
    cam.SetViewUp(0, 0, 1)
    cam.SetPosition(*scene.get("pos", (1, -1, 0.6)))
    cam.SetFocalPoint(0, 0, 0)
    ren.ResetCamera()
    cam.Azimuth(scene.get("az", 0))
    cam.Elevation(scene.get("el", 0))
    cam.OrthogonalizeViewUp()
    ren.ResetCamera()
    cam.Zoom(scene.get("zoom", 1.0))
    if scene.get("parallel"):
        cam.ParallelProjectionOn()
        ren.ResetCamera()
        cam.Zoom(scene.get("zoom", 1.0))
    win.Render()
    f = vtkWindowToImageFilter()
    f.SetInput(win)
    f.Update()
    os.makedirs(os.path.dirname(scene["out"]), exist_ok=True)
    wr = vtkPNGWriter()
    wr.SetFileName(scene["out"])
    wr.SetInputConnection(f.GetOutputPort())
    wr.Write()
    print("wrote", scene["out"])


def main(manifest):
    with open(manifest) as fh:
        scenes = json.load(fh)
    for s in scenes:
        render(s)


if __name__ == "__main__":
    main(sys.argv[1])
