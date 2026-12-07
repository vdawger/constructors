from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Sequence

try:
    import numpy as np
except ImportError:
    sys.stderr.write(
        "Error: required package 'numpy' is not installed. Install with: pip install vtk numpy\n"
    )
    sys.exit(1)

try:
    import vtkmodules.vtkRenderingFreeType
    import vtkmodules.vtkRenderingOpenGL2
    from vtkmodules.util.numpy_support import vtk_to_numpy
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkPolyDataNormals
    from vtkmodules.vtkIOGeometry import vtkSTLReader
    from vtkmodules.vtkIOImage import vtkPNGWriter
    from vtkmodules.vtkRenderingCore import (
        vtkActor,
        vtkActor2D,
        vtkLightKit,
        vtkPolyDataMapper,
        vtkPolyDataMapper2D,
        vtkRenderer,
        vtkRenderWindow,
        vtkTextActor,
        vtkWindowToImageFilter,
    )
except ImportError:
    sys.stderr.write(
        "Error: required package 'vtk' is not installed. Install with: pip install vtk numpy\n"
    )
    sys.exit(1)

_ = (vtkmodules.vtkRenderingFreeType, vtkmodules.vtkRenderingOpenGL2)

RGB = tuple[float, float, float]
Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class MaterialStyle:
    color_hex: str
    ambient: float
    diffuse: float
    specular: float
    specular_power: float


@dataclass(frozen=True)
class PartSpec:
    filename: str
    material: MaterialStyle
    exploded_offset: Vec3
    entry_offset: Vec3
    enter_start: float
    enter_end: float
    is_base_anchor: bool = False


@dataclass(frozen=True)
class GhostWindow:
    filename: str
    fade_in_start: float
    fade_in_end: float
    fade_out_start: float
    fade_out_end: float
    min_opacity: float


@dataclass(frozen=True)
class StepCaption:
    start_time: float
    end_time: float
    text: str


@dataclass(frozen=True)
class CameraKeyframe:
    time: float
    azimuth_deg: float
    elevation_deg: float
    distance: float
    focal_point: Vec3


@dataclass(frozen=True)
class ClipPlan:
    name: str
    title: str
    subtitle: str
    header_tag: str
    duration: float
    overview_fade_start: float
    overview_end: float
    parts: tuple[PartSpec, ...]
    ghost_windows: tuple[GhostWindow, ...]
    captions: tuple[StepCaption, ...]
    step_boundaries: tuple[float, ...]
    camera_keyframes: tuple[CameraKeyframe, ...]


MAT_ALU = MaterialStyle("#bfc5ce", 0.22, 0.72, 0.45, 38.0)
MAT_PLA_YELLOW = MaterialStyle("#f2b705", 0.24, 0.76, 0.26, 24.0)
MAT_PLA_GREY = MaterialStyle("#7d8590", 0.24, 0.76, 0.22, 20.0)
MAT_STEEL = MaterialStyle("#a8b1bc", 0.22, 0.70, 0.48, 42.0)
MAT_RUBBER = MaterialStyle("#2a2d32", 0.22, 0.78, 0.12, 12.0)
MAT_MOTOR_RED = MaterialStyle("#c0392b", 0.24, 0.74, 0.30, 28.0)
MAT_PCB_GREEN = MaterialStyle("#1e7a3c", 0.24, 0.74, 0.28, 26.0)
MAT_BATTERY = MaterialStyle("#39424e", 0.24, 0.74, 0.20, 18.0)
MAT_SHELL_BLUE = MaterialStyle("#2e86de", 0.24, 0.76, 0.28, 24.0)
MAT_MODULE_SILVER = MaterialStyle("#d7dce2", 0.24, 0.72, 0.38, 34.0)
MAT_CAP_RED = MaterialStyle("#d63a2f", 0.24, 0.76, 0.28, 24.0)

HIGHLIGHT_TINT: RGB = (0.45, 0.90, 1.0)


def hex_to_rgb(hex_color: str) -> RGB:
    cleaned = hex_color.lstrip("#")
    return (
        int(cleaned[0:2], 16) / 255.0,
        int(cleaned[2:4], 16) / 255.0,
        int(cleaned[4:6], 16) / 255.0,
    )


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def smootherstep(u: float) -> float:
    x = clamp(u, 0.0, 1.0)
    return x * x * x * (x * (6.0 * x - 15.0) + 10.0)


def mix_rgb(a: RGB, b: RGB, weight: float) -> RGB:
    w = clamp(weight, 0.0, 1.0)
    return (
        a[0] + (b[0] - a[0]) * w,
        a[1] + (b[1] - a[1]) * w,
        a[2] + (b[2] - a[2]) * w,
    )


def build_vehicle_clip() -> ClipPlan:
    parts = (
        PartSpec(
            "chassis_formed.stl",
            MAT_ALU,
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 24.0),
            6.5,
            8.4,
            is_base_anchor=True,
        ),
        PartSpec(
            "drive_pod_left.stl",
            MAT_PLA_GREY,
            (-12.0, 22.0, -34.0),
            (0.0, 0.0, -40.0),
            12.0,
            13.7,
        ),
        PartSpec(
            "drive_pod_right.stl",
            MAT_PLA_GREY,
            (-12.0, -22.0, -34.0),
            (0.0, 0.0, -40.0),
            12.4,
            14.1,
        ),
        PartSpec(
            "_ref_n20_1.stl",
            MAT_MOTOR_RED,
            (-4.0, 10.0, -56.0),
            (0.0, 0.0, -42.0),
            13.7,
            15.3,
        ),
        PartSpec(
            "_ref_n20_-1.stl",
            MAT_MOTOR_RED,
            (-20.0, -10.0, -56.0),
            (0.0, 0.0, -42.0),
            14.1,
            15.7,
        ),
        PartSpec(
            "_ref_pinion_1.stl",
            MAT_PLA_YELLOW,
            (-4.0, 30.0, -54.0),
            (0.0, 0.0, -40.0),
            15.2,
            16.8,
        ),
        PartSpec(
            "_ref_pinion_-1.stl",
            MAT_PLA_YELLOW,
            (-20.0, -30.0, -54.0),
            (0.0, 0.0, -40.0),
            15.6,
            17.2,
        ),
        PartSpec(
            "_ref_gear_1.stl",
            MAT_PLA_YELLOW,
            (-22.0, 34.0, -32.0),
            (0.0, 0.0, -42.0),
            18.5,
            20.6,
        ),
        PartSpec(
            "_ref_gear_-1.stl",
            MAT_PLA_YELLOW,
            (-22.0, -34.0, -32.0),
            (0.0, 0.0, -42.0),
            19.1,
            21.2,
        ),
        PartSpec(
            "front_bearing_block_left.stl",
            MAT_PLA_GREY,
            (22.0, 22.0, -34.0),
            (0.0, 0.0, -40.0),
            23.4,
            25.1,
        ),
        PartSpec(
            "front_bearing_block_right.stl",
            MAT_PLA_GREY,
            (22.0, -22.0, -34.0),
            (0.0, 0.0, -40.0),
            23.9,
            25.6,
        ),
        PartSpec(
            "_ref_pulley_1_-32.0.stl",
            MAT_PLA_YELLOW,
            (-16.0, 42.0, -6.0),
            (0.0, 56.0, 0.0),
            28.0,
            29.6,
        ),
        PartSpec(
            "_ref_pulley_-1_-32.0.stl",
            MAT_PLA_YELLOW,
            (-16.0, -42.0, -6.0),
            (0.0, -56.0, 0.0),
            28.3,
            29.9,
        ),
        PartSpec(
            "_ref_pulley_1_48.0.stl",
            MAT_PLA_YELLOW,
            (18.0, 42.0, -6.0),
            (0.0, 56.0, 0.0),
            29.0,
            30.6,
        ),
        PartSpec(
            "_ref_pulley_-1_48.0.stl",
            MAT_PLA_YELLOW,
            (18.0, -42.0, -6.0),
            (0.0, -56.0, 0.0),
            29.3,
            30.9,
        ),
        PartSpec(
            "_ref_belt_1.stl",
            MAT_RUBBER,
            (0.0, 58.0, -6.0),
            (0.0, 68.0, 0.0),
            30.8,
            32.6,
        ),
        PartSpec(
            "_ref_belt_-1.stl",
            MAT_RUBBER,
            (0.0, -58.0, -6.0),
            (0.0, -68.0, 0.0),
            31.1,
            32.9,
        ),
        PartSpec(
            "belt_tensioner_arm_left.stl",
            MAT_PLA_GREY,
            (10.0, 32.0, -28.0),
            (0.0, 8.0, -42.0),
            32.8,
            34.4,
        ),
        PartSpec(
            "belt_tensioner_arm_right.stl",
            MAT_PLA_GREY,
            (10.0, -32.0, -28.0),
            (0.0, -8.0, -42.0),
            33.1,
            34.7,
        ),
        PartSpec(
            "_ref_bearing623_1.stl",
            MAT_STEEL,
            (10.0, 56.0, -28.0),
            (0.0, 48.0, -10.0),
            34.3,
            35.9,
        ),
        PartSpec(
            "_ref_bearing623_-1.stl",
            MAT_STEEL,
            (10.0, -56.0, -28.0),
            (0.0, -48.0, -10.0),
            34.6,
            36.2,
        ),
        PartSpec(
            "_ref_wheel_-1_-32.0.stl",
            MAT_RUBBER,
            (-18.0, -72.0, -4.0),
            (0.0, -42.0, 0.0),
            37.4,
            39.2,
        ),
        PartSpec(
            "_ref_wheel_1_-32.0.stl",
            MAT_RUBBER,
            (-18.0, 72.0, -4.0),
            (0.0, 42.0, 0.0),
            37.8,
            39.6,
        ),
        PartSpec(
            "_ref_wheel_-1_48.0.stl",
            MAT_RUBBER,
            (18.0, -72.0, -4.0),
            (0.0, -42.0, 0.0),
            38.8,
            40.6,
        ),
        PartSpec(
            "_ref_wheel_1_48.0.stl",
            MAT_RUBBER,
            (18.0, 72.0, -4.0),
            (0.0, 42.0, 0.0),
            39.2,
            41.0,
        ),
        PartSpec(
            "_ref_pcb.stl",
            MAT_PCB_GREEN,
            (-12.0, 0.0, 30.0),
            (0.0, 0.0, 56.0),
            43.0,
            45.1,
        ),
        PartSpec(
            "_ref_battery.stl",
            MAT_BATTERY,
            (16.0, 0.0, 28.0),
            (0.0, 0.0, 56.0),
            45.3,
            47.4,
        ),
        PartSpec(
            "deck_14x9.stl",
            MAT_PLA_YELLOW,
            (0.0, 0.0, 56.0),
            (0.0, 0.0, 62.0),
            49.5,
            52.8,
        ),
    )

    ghost_windows = (
        GhostWindow("chassis_formed.stl", 11.4, 12.1, 26.3, 27.2, 0.48),
    )

    captions = (
        StepCaption(6.5, 11.5, "1/8   Bent 5052 aluminium chassis"),
        StepCaption(11.5, 18.0, "2/8   Drive pods, N20 motors & 10T pinions"),
        StepCaption(18.0, 23.0, "3/8   20T rear gears mesh with pinions"),
        StepCaption(23.0, 27.5, "4/8   Front bearing blocks"),
        StepCaption(27.5, 37.0, "5/8   GT2 pulleys, belts & tensioners"),
        StepCaption(37.0, 42.5, "6/8   LEGO 56145 wheels"),
        StepCaption(42.5, 49.0, "7/8   Vehicle PCB & 4xAA battery pack"),
        StepCaption(49.0, 53.8, "8/8   Printed 14x9 stud deck"),
        StepCaption(53.8, 60.1, "Rokenbox v0.3   —   Assembly complete"),
    )

    step_boundaries = (6.5, 11.5, 18.0, 23.0, 27.5, 37.0, 42.5, 49.0, 60.0)

    camera_keyframes = (
        CameraKeyframe(0.0, -42.0, 24.0, 485.0, (0.0, 0.0, 26.0)),
        CameraKeyframe(5.2, 8.0, 20.0, 455.0, (0.0, 0.0, 24.0)),
        CameraKeyframe(6.8, -32.0, 28.0, 250.0, (0.0, 0.0, 18.0)),
        CameraKeyframe(9.4, -46.0, 8.0, 240.0, (0.0, 0.0, 16.0)),
        CameraKeyframe(11.5, -52.0, -34.0, 250.0, (-16.0, 0.0, 10.0)),
        CameraKeyframe(14.8, -88.0, -40.0, 240.0, (-26.0, 0.0, 8.0)),
        CameraKeyframe(18.0, -124.0, -38.0, 230.0, (-28.0, 0.0, 8.0)),
        CameraKeyframe(20.6, -104.0, -34.0, 220.0, (-30.0, 0.0, 9.0)),
        CameraKeyframe(23.0, -56.0, -32.0, 225.0, (22.0, 0.0, 12.0)),
        CameraKeyframe(25.8, -28.0, -30.0, 220.0, (34.0, 0.0, 13.0)),
        CameraKeyframe(27.5, -62.0, 8.0, 235.0, (8.0, -14.0, 16.0)),
        CameraKeyframe(31.8, -74.0, 12.0, 225.0, (8.0, -14.0, 16.0)),
        CameraKeyframe(35.8, -56.0, 14.0, 220.0, (14.0, -14.0, 16.0)),
        CameraKeyframe(37.4, -48.0, 22.0, 345.0, (4.0, 0.0, 12.0)),
        CameraKeyframe(41.8, -28.0, 28.0, 330.0, (4.0, 0.0, 16.0)),
        CameraKeyframe(43.2, 22.0, 38.0, 310.0, (2.0, 0.0, 26.0)),
        CameraKeyframe(48.2, 46.0, 34.0, 310.0, (2.0, 0.0, 26.0)),
        CameraKeyframe(49.8, -32.0, 28.0, 355.0, (2.0, 0.0, 34.0)),
        CameraKeyframe(53.4, -22.0, 24.0, 295.0, (2.0, 0.0, 24.0)),
        CameraKeyframe(60.0, 108.0, 24.0, 275.0, (2.0, 0.0, 24.0)),
    )

    return ClipPlan(
        name="vehicle",
        title="Rokenbox v0.3 — Assembly",
        subtitle="4WD GT2 Belt-Drive RC Vehicle  ·  28 Components",
        header_tag="ROKENBOX v0.3   ·   VEHICLE ASSEMBLY",
        duration=60.0,
        overview_fade_start=5.1,
        overview_end=6.5,
        parts=parts,
        ghost_windows=ghost_windows,
        captions=captions,
        step_boundaries=step_boundaries,
        camera_keyframes=camera_keyframes,
    )


def build_remote_clip() -> ClipPlan:
    parts = (
        PartSpec(
            "remote_shell_bottom.stl",
            MAT_SHELL_BLUE,
            (0.0, 0.0, 0.0),
            (0.0, 0.0, -14.0),
            3.5,
            4.8,
            is_base_anchor=True,
        ),
        PartSpec(
            "_rref_battery.stl",
            MAT_BATTERY,
            (0.0, 0.0, 14.0),
            (0.0, 0.0, 42.0),
            6.3,
            8.1,
        ),
        PartSpec(
            "_rref_pcb.stl",
            MAT_PCB_GREEN,
            (0.0, 0.0, 28.0),
            (0.0, 0.0, 42.0),
            9.3,
            10.9,
        ),
        PartSpec(
            "_rref_module.stl",
            MAT_MODULE_SILVER,
            (0.0, 4.0, 38.0),
            (0.0, 0.0, 38.0),
            10.3,
            11.7,
        ),
        PartSpec(
            "_rref_switches.stl",
            MAT_RUBBER,
            (0.0, -3.0, 38.0),
            (0.0, 0.0, 38.0),
            10.9,
            12.3,
        ),
        PartSpec(
            "_rcap_dpad.stl",
            MAT_CAP_RED,
            (-8.0, 0.0, 50.0),
            (0.0, 0.0, 38.0),
            13.2,
            14.5,
        ),
        PartSpec(
            "_rcap_slider.stl",
            MAT_CAP_RED,
            (-4.0, 6.0, 50.0),
            (0.0, 0.0, 38.0),
            13.6,
            14.9,
        ),
        PartSpec(
            "_rcap_SW8.stl",
            MAT_CAP_RED,
            (-3.0, -6.0, 50.0),
            (0.0, 0.0, 38.0),
            14.0,
            15.3,
        ),
        PartSpec(
            "_rcap_SW9.stl",
            MAT_CAP_RED,
            (3.0, -6.0, 50.0),
            (0.0, 0.0, 38.0),
            14.2,
            15.5,
        ),
        PartSpec(
            "_rcap_SW6.stl",
            MAT_CAP_RED,
            (8.0, 4.0, 50.0),
            (0.0, 0.0, 38.0),
            14.6,
            15.9,
        ),
        PartSpec(
            "_rcap_SW7.stl",
            MAT_CAP_RED,
            (8.0, -4.0, 50.0),
            (0.0, 0.0, 38.0),
            14.8,
            16.1,
        ),
        PartSpec(
            "remote_shell_top.stl",
            MAT_PLA_YELLOW,
            (0.0, 0.0, 72.0),
            (0.0, 0.0, 48.0),
            17.4,
            19.8,
        ),
    )

    captions = (
        StepCaption(3.5, 6.0, "1/5   Bottom printed shell"),
        StepCaption(6.0, 9.0, "2/5   2xAA battery pack"),
        StepCaption(9.0, 13.0, "3/5   Main PCB, radio module & switches"),
        StepCaption(13.0, 17.0, "4/5   D-pad, slider & button caps"),
        StepCaption(17.0, 20.3, "5/5   Top printed shell"),
        StepCaption(20.3, 24.1, "Rokenbox v0.3 Remote   —   Assembly complete"),
    )

    step_boundaries = (3.5, 6.0, 9.0, 13.0, 17.0, 24.0)

    camera_keyframes = (
        CameraKeyframe(0.0, -116.0, 28.0, 355.0, (0.0, 0.0, 38.0)),
        CameraKeyframe(2.8, -76.0, 28.0, 340.0, (0.0, 0.0, 36.0)),
        CameraKeyframe(3.8, -108.0, 42.0, 245.0, (0.0, 0.0, 12.0)),
        CameraKeyframe(6.2, -104.0, 46.0, 245.0, (0.0, 0.0, 16.0)),
        CameraKeyframe(9.2, -92.0, 46.0, 245.0, (0.0, 0.0, 20.0)),
        CameraKeyframe(13.0, -76.0, 44.0, 245.0, (0.0, 0.0, 22.0)),
        CameraKeyframe(17.0, -104.0, 38.0, 270.0, (0.0, 0.0, 26.0)),
        CameraKeyframe(20.2, -106.0, 38.0, 240.0, (0.0, 0.0, 16.0)),
        CameraKeyframe(24.0, -56.0, 34.0, 230.0, (0.0, 0.0, 16.0)),
    )

    return ClipPlan(
        name="remote",
        title="Rokenbox v0.3 — Remote",
        subtitle="Handheld RC Controller  ·  12 Components",
        header_tag="ROKENBOX v0.3   ·   REMOTE ASSEMBLY",
        duration=24.0,
        overview_fade_start=2.6,
        overview_end=3.5,
        parts=parts,
        ghost_windows=(),
        captions=captions,
        step_boundaries=step_boundaries,
        camera_keyframes=camera_keyframes,
    )


class MonotoneCubicTrack:
    def __init__(self, times: Sequence[float], values: Sequence[float]) -> None:
        self.times = [float(t) for t in times]
        self.values = [float(v) for v in values]
        n = len(self.times)
        if n < 2:
            self.slopes = [0.0] * n
            return
        dx = [self.times[i + 1] - self.times[i] for i in range(n - 1)]
        secants = [
            (self.values[i + 1] - self.values[i]) / dx[i] for i in range(n - 1)
        ]
        slopes = [0.0] * n
        slopes[0] = secants[0]
        slopes[-1] = secants[-1]
        for i in range(1, n - 1):
            if secants[i - 1] * secants[i] <= 0.0:
                slopes[i] = 0.0
            else:
                w1 = 2.0 * dx[i] + dx[i - 1]
                w2 = dx[i] + 2.0 * dx[i - 1]
                slopes[i] = (w1 + w2) / (w1 / secants[i - 1] + w2 / secants[i])
        self.slopes = slopes

    def evaluate(self, t: float) -> float:
        if t <= self.times[0]:
            return self.values[0]
        if t >= self.times[-1]:
            return self.values[-1]
        idx = 0
        for i in range(len(self.times) - 1):
            if self.times[i] <= t <= self.times[i + 1]:
                idx = i
                break
        h = self.times[idx + 1] - self.times[idx]
        s = (t - self.times[idx]) / h
        h00 = (2.0 * s * s * s) - (3.0 * s * s) + 1.0
        h10 = (s * s * s) - (2.0 * s * s) + s
        h01 = (-2.0 * s * s * s) + (3.0 * s * s)
        h11 = (s * s * s) - (s * s)
        return (
            h00 * self.values[idx]
            + h10 * h * self.slopes[idx]
            + h01 * self.values[idx + 1]
            + h11 * h * self.slopes[idx + 1]
        )


class CameraRig:
    def __init__(self, keyframes: Sequence[CameraKeyframe]) -> None:
        times = [k.time for k in keyframes]
        self.az_track = MonotoneCubicTrack(times, [k.azimuth_deg for k in keyframes])
        self.el_track = MonotoneCubicTrack(times, [k.elevation_deg for k in keyframes])
        self.dist_track = MonotoneCubicTrack(times, [k.distance for k in keyframes])
        self.fx_track = MonotoneCubicTrack(times, [k.focal_point[0] for k in keyframes])
        self.fy_track = MonotoneCubicTrack(times, [k.focal_point[1] for k in keyframes])
        self.fz_track = MonotoneCubicTrack(times, [k.focal_point[2] for k in keyframes])

    def apply(self, renderer: vtkRenderer, t: float) -> None:
        az = math.radians(self.az_track.evaluate(t))
        el = math.radians(self.el_track.evaluate(t))
        dist = self.dist_track.evaluate(t)
        fx = self.fx_track.evaluate(t)
        fy = self.fy_track.evaluate(t)
        fz = self.fz_track.evaluate(t)

        cx = fx + dist * math.cos(el) * math.cos(az)
        cy = fy + dist * math.cos(el) * math.sin(az)
        cz = fz + dist * math.sin(el)

        cam = renderer.GetActiveCamera()
        cam.SetViewAngle(32.0)
        cam.SetViewUp(0.0, 0.0, 1.0)
        cam.SetFocalPoint(fx, fy, fz)
        cam.SetPosition(cx, cy, cz)
        cam.OrthogonalizeViewUp()
        renderer.ResetCameraClippingRange()


def make_rect_actor(
    x0: float, y0: float, x1: float, y1: float, color: RGB, opacity: float = 1.0
) -> tuple[vtkActor2D, vtkPoints]:
    pts = vtkPoints()
    pts.InsertNextPoint(x0, y0, 0.0)
    pts.InsertNextPoint(x1, y0, 0.0)
    pts.InsertNextPoint(x1, y1, 0.0)
    pts.InsertNextPoint(x0, y1, 0.0)

    cells = vtkCellArray()
    cells.InsertNextCell(4)
    cells.InsertCellPoint(0)
    cells.InsertCellPoint(1)
    cells.InsertCellPoint(2)
    cells.InsertCellPoint(3)

    poly = vtkPolyData()
    poly.SetPoints(pts)
    poly.SetPolys(cells)

    mapper = vtkPolyDataMapper2D()
    mapper.SetInputData(poly)

    actor = vtkActor2D()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    return actor, pts


def update_rect_points(
    pts: vtkPoints, x0: float, y0: float, x1: float, y1: float
) -> None:
    pts.SetPoint(0, x0, y0, 0.0)
    pts.SetPoint(1, x1, y0, 0.0)
    pts.SetPoint(2, x1, y1, 0.0)
    pts.SetPoint(3, x0, y1, 0.0)
    pts.Modified()


class AssemblyScene:
    def __init__(
        self, plan: ClipPlan, parts_dir: str, width: int, height: int
    ) -> None:
        self.plan = plan
        self.width = width
        self.height = height
        self.validate_part_files(parts_dir)

        self.renderer = vtkRenderer()
        self.renderer.SetBackground(0.98, 0.99, 1.0)
        self.renderer.SetBackground2(0.84, 0.88, 0.94)
        self.renderer.GradientBackgroundOn()
        self.renderer.UseFXAAOn()
        self.renderer.SetUseDepthPeeling(0)
        self.renderer.SetMaximumNumberOfPeels(4)
        self.renderer.SetOcclusionRatio(0.05)

        light_kit = vtkLightKit()
        light_kit.SetKeyLightIntensity(0.85)
        light_kit.SetKeyToFillRatio(2.8)
        light_kit.SetKeyToHeadRatio(3.2)
        light_kit.SetKeyToBackRatio(3.4)
        light_kit.AddLightsToRenderer(self.renderer)

        self.part_actors: dict[str, tuple[PartSpec, vtkActor, RGB]] = {}
        self.load_parts(parts_dir)
        self.camera_rig = CameraRig(plan.camera_keyframes)
        self.setup_hud()

        self.window = vtkRenderWindow()
        self.window.SetOffScreenRendering(1)
        self.window.SetAlphaBitPlanes(1)
        self.window.SetMultiSamples(0)
        self.window.AddRenderer(self.renderer)
        self.window.SetSize(width, height)

        self.window_to_image = vtkWindowToImageFilter()
        self.window_to_image.SetInput(self.window)
        self.window_to_image.SetInputBufferTypeToRGB()

    def validate_part_files(self, parts_dir: str) -> None:
        missing = [
            os.path.join(parts_dir, spec.filename)
            for spec in self.plan.parts
            if not os.path.isfile(os.path.join(parts_dir, spec.filename))
        ]
        if missing:
            lines = "\n".join(f"  - {path}" for path in missing)
            sys.stderr.write(
                f"Error: missing required STL part file(s) for clip '{self.plan.name}':\n{lines}\n"
            )
            sys.exit(1)

    def load_parts(self, parts_dir: str) -> None:
        for spec in self.plan.parts:
            reader = vtkSTLReader()
            reader.SetFileName(os.path.join(parts_dir, spec.filename))

            normals = vtkPolyDataNormals()
            normals.SetInputConnection(reader.GetOutputPort())
            normals.SetFeatureAngle(35.0)
            normals.SplittingOn()

            mapper = vtkPolyDataMapper()
            mapper.SetInputConnection(normals.GetOutputPort())

            actor = vtkActor()
            actor.SetMapper(mapper)
            base_rgb = hex_to_rgb(spec.material.color_hex)
            prop = actor.GetProperty()
            prop.SetColor(*base_rgb)
            prop.SetAmbient(spec.material.ambient)
            prop.SetDiffuse(spec.material.diffuse)
            prop.SetSpecular(spec.material.specular)
            prop.SetSpecularPower(spec.material.specular_power)

            self.renderer.AddActor(actor)
            self.part_actors[spec.filename] = (spec, actor, base_rgb)

    def setup_hud(self) -> None:
        margin_x = round(self.width * 0.032)
        bar_y0 = round(self.height * 0.028)
        bar_h = max(4, round(self.height * 0.008))
        self.bar_x0 = float(margin_x)
        self.bar_x1 = float(self.width - margin_x)
        self.bar_y0 = float(bar_y0)
        self.bar_y1 = float(bar_y0 + bar_h)

        self.bar_track_actor, _ = make_rect_actor(
            self.bar_x0,
            self.bar_y0,
            self.bar_x1,
            self.bar_y1,
            (0.78, 0.82, 0.88),
            0.9,
        )
        self.renderer.AddViewProp(self.bar_track_actor)

        self.bar_fill_actor, self.bar_fill_pts = make_rect_actor(
            self.bar_x0,
            self.bar_y0,
            self.bar_x0,
            self.bar_y1,
            (0.14, 0.45, 0.78),
            1.0,
        )
        self.renderer.AddViewProp(self.bar_fill_actor)

        self.tick_actors: list[vtkActor2D] = []
        bar_span = self.bar_x1 - self.bar_x0
        for boundary in self.plan.step_boundaries[:-1]:
            tx = self.bar_x0 + bar_span * clamp(boundary / self.plan.duration, 0.0, 1.0)
            tick_actor, _ = make_rect_actor(
                tx - 1.0,
                self.bar_y0,
                tx + 1.0,
                self.bar_y1,
                (0.98, 0.99, 1.0),
                0.95,
            )
            self.renderer.AddViewProp(tick_actor)
            self.tick_actors.append(tick_actor)

        self.caption_actor = vtkTextActor()
        cap_prop = self.caption_actor.GetTextProperty()
        cap_prop.SetFontFamilyToArial()
        cap_prop.BoldOn()
        cap_prop.SetFontSize(max(14, round(self.height * 0.036)))
        cap_prop.SetColor(0.10, 0.13, 0.19)
        self.caption_actor.SetPosition(margin_x, round(self.bar_y1 + self.height * 0.018))
        self.renderer.AddViewProp(self.caption_actor)

        self.header_actor = vtkTextActor()
        hdr_prop = self.header_actor.GetTextProperty()
        hdr_prop.SetFontFamilyToArial()
        hdr_prop.BoldOn()
        hdr_prop.SetFontSize(max(11, round(self.height * 0.020)))
        hdr_prop.SetColor(0.32, 0.39, 0.48)
        self.header_actor.SetInput(self.plan.header_tag)
        self.header_actor.SetPosition(margin_x, round(self.height * 0.94))
        self.renderer.AddViewProp(self.header_actor)

        self.title_actor = vtkTextActor()
        title_prop = self.title_actor.GetTextProperty()
        title_prop.SetFontFamilyToArial()
        title_prop.BoldOn()
        title_prop.SetFontSize(max(22, round(self.height * 0.062)))
        title_prop.SetColor(0.08, 0.11, 0.17)
        self.title_actor.SetInput(self.plan.title)
        self.title_actor.SetPosition(margin_x, round(self.height * 0.89))
        self.renderer.AddViewProp(self.title_actor)

        self.subtitle_actor = vtkTextActor()
        sub_prop = self.subtitle_actor.GetTextProperty()
        sub_prop.SetFontFamilyToArial()
        sub_prop.SetFontSize(max(13, round(self.height * 0.027)))
        sub_prop.SetColor(0.28, 0.35, 0.44)
        self.subtitle_actor.SetInput(self.plan.subtitle)
        self.subtitle_actor.SetPosition(margin_x, round(self.height * 0.845))
        self.renderer.AddViewProp(self.subtitle_actor)

        rule_y0 = round(self.height * 0.828)
        rule_h = max(3, round(self.height * 0.005))
        self.title_rule_actor, _ = make_rect_actor(
            float(margin_x),
            float(rule_y0),
            float(margin_x + round(self.width * 0.24)),
            float(rule_y0 + rule_h),
            (0.92, 0.68, 0.02),
            1.0,
        )
        self.renderer.AddViewProp(self.title_rule_actor)

    def compute_ghost_opacity(self, filename: str, t: float) -> float:
        opacity = 1.0
        for gw in self.plan.ghost_windows:
            if gw.filename != filename:
                continue
            if gw.fade_in_start <= t <= gw.fade_out_end:
                if t < gw.fade_in_end:
                    u = smootherstep(
                        (t - gw.fade_in_start) / (gw.fade_in_end - gw.fade_in_start)
                    )
                    factor = 1.0 - (1.0 - gw.min_opacity) * u
                elif t > gw.fade_out_start:
                    u = smootherstep(
                        (t - gw.fade_out_start) / (gw.fade_out_end - gw.fade_out_start)
                    )
                    factor = gw.min_opacity + (1.0 - gw.min_opacity) * u
                else:
                    factor = gw.min_opacity
                opacity = min(opacity, factor)
        return opacity

    def update_parts(self, t: float) -> bool:
        overview_fade_start = self.plan.overview_fade_start
        overview_end = self.plan.overview_end
        has_translucent = False

        for spec, actor, base_rgb in self.part_actors.values():
            prop = actor.GetProperty()
            if t < overview_end:
                actor.VisibilityOn()
                ex, ey, ez = spec.exploded_offset
                if spec.is_base_anchor:
                    actor.SetPosition(ex, ey, ez)
                    prop.SetOpacity(1.0)
                elif t <= overview_fade_start:
                    actor.SetPosition(ex, ey, ez)
                    prop.SetOpacity(1.0)
                else:
                    u = smootherstep(
                        (t - overview_fade_start) / (overview_end - overview_fade_start)
                    )
                    scale = 1.0 + 0.18 * u
                    actor.SetPosition(ex * scale, ey * scale, ez * scale)
                    op = max(0.0, 1.0 - u)
                    prop.SetOpacity(op)
                    if 0.0 < op < 0.99:
                        has_translucent = True
                prop.SetColor(*base_rgb)
                prop.SetAmbient(spec.material.ambient)
                continue

            if spec.is_base_anchor:
                actor.VisibilityOn()
                actor.SetPosition(0.0, 0.0, 0.0)
                ghost_op = self.compute_ghost_opacity(spec.filename, t)
                prop.SetOpacity(ghost_op)
                if ghost_op < 0.99:
                    has_translucent = True
                highlight = 0.0
                if spec.enter_start <= t < spec.enter_end:
                    u = (t - spec.enter_start) / (spec.enter_end - spec.enter_start)
                    highlight = 0.65 * math.sin(math.pi * u)
                prop.SetColor(*mix_rgb(base_rgb, HIGHLIGHT_TINT, 0.36 * highlight))
                prop.SetAmbient(spec.material.ambient + 0.14 * highlight)
                continue

            if t < spec.enter_start:
                actor.VisibilityOff()
                continue

            actor.VisibilityOn()
            if t < spec.enter_end:
                u = smootherstep(
                    (t - spec.enter_start) / (spec.enter_end - spec.enter_start)
                )
                rem = 1.0 - u
                ox, oy, oz = spec.entry_offset
                actor.SetPosition(ox * rem, oy * rem, oz * rem)
                fade_in = clamp((t - spec.enter_start) / 0.25, 0.0, 1.0)
                prop.SetOpacity(fade_in)
                if fade_in < 0.99:
                    has_translucent = True
                highlight = 1.0
            else:
                actor.SetPosition(0.0, 0.0, 0.0)
                op = self.compute_ghost_opacity(spec.filename, t)
                prop.SetOpacity(op)
                if op < 0.99:
                    has_translucent = True
                decay = (t - spec.enter_end) / 0.65
                highlight = 1.0 - smootherstep(decay) if decay < 1.0 else 0.0

            prop.SetColor(*mix_rgb(base_rgb, HIGHLIGHT_TINT, 0.42 * highlight))
            prop.SetAmbient(spec.material.ambient + 0.18 * highlight)

        return has_translucent

    def update_hud(self, t: float) -> None:
        fade_start = self.plan.overview_fade_start
        fade_end = self.plan.overview_end

        if t < fade_end:
            title_op = (
                1.0
                if t <= fade_start
                else 1.0 - smootherstep((t - fade_start) / (fade_end - fade_start))
            )
            self.title_actor.VisibilityOn()
            self.subtitle_actor.VisibilityOn()
            self.title_rule_actor.VisibilityOn()
            self.title_actor.GetTextProperty().SetOpacity(title_op)
            self.subtitle_actor.GetTextProperty().SetOpacity(title_op)
            self.title_rule_actor.GetProperty().SetOpacity(title_op)
            self.header_actor.VisibilityOff()
        else:
            self.title_actor.VisibilityOff()
            self.subtitle_actor.VisibilityOff()
            self.title_rule_actor.VisibilityOff()
            header_op = smootherstep((t - fade_end) / 0.6)
            self.header_actor.VisibilityOn()
            self.header_actor.GetTextProperty().SetOpacity(header_op)

        active_caption = ""
        cap_opacity = 0.0
        for cap in self.plan.captions:
            if cap.start_time <= t < cap.end_time:
                active_caption = cap.text
                fade_in = clamp((t - cap.start_time) / 0.3, 0.0, 1.0)
                fade_out = clamp((cap.end_time - t) / 0.25, 0.0, 1.0)
                cap_opacity = min(fade_in, fade_out)
                break

        if active_caption:
            self.caption_actor.SetInput(active_caption)
            self.caption_actor.GetTextProperty().SetOpacity(cap_opacity)
            self.caption_actor.VisibilityOn()
        else:
            self.caption_actor.VisibilityOff()

        progress = clamp(t / self.plan.duration, 0.0, 1.0)
        fill_x1 = self.bar_x0 + (self.bar_x1 - self.bar_x0) * progress
        update_rect_points(
            self.bar_fill_pts, self.bar_x0, self.bar_y0, fill_x1, self.bar_y1
        )

    def render_at(self, t: float) -> None:
        clamped_t = clamp(t, 0.0, self.plan.duration)
        has_translucent = self.update_parts(clamped_t)
        self.renderer.SetUseDepthPeeling(1 if has_translucent else 0)
        self.update_hud(clamped_t)
        self.camera_rig.apply(self.renderer, clamped_t)
        self.window.Render()

    def write_png(self, out_path: str) -> None:
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self.window_to_image.Modified()
        self.window_to_image.Update()
        writer = vtkPNGWriter()
        writer.SetFileName(out_path)
        writer.SetInputConnection(self.window_to_image.GetOutputPort())
        writer.Write()

    def capture_rgb_bytes(self) -> bytes:
        self.window_to_image.Modified()
        self.window_to_image.Update()
        img = self.window_to_image.GetOutput()
        scalars = img.GetPointData().GetScalars()
        frame = vtk_to_numpy(scalars).reshape(self.height, self.width, 3)
        return np.ascontiguousarray(frame[::-1]).tobytes()


def parse_size(size_str: str) -> tuple[int, int]:
    parts = size_str.lower().split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"Invalid size '{size_str}'; expected WxH")
    try:
        w, h = int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid size '{size_str}'; expected integer WxH"
        ) from exc
    if w <= 0 or h <= 0 or w % 2 != 0 or h % 2 != 0:
        raise argparse.ArgumentTypeError(
            f"Size '{size_str}' must have positive even width and height for yuv420p"
        )
    return w, h


def require_ffmpeg() -> str:
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        sys.stderr.write(
            "Error: 'ffmpeg' was not found on PATH. Install ffmpeg to encode MP4 video.\n"
        )
        sys.exit(1)
    return ffmpeg_path


def encode_from_frames_dir(
    ffmpeg_path: str, frames_dir: str, fps: int, out_path: str
) -> None:
    pattern = os.path.join(frames_dir, "frame_%06d.png")
    cmd = [
        ffmpeg_path,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        pattern,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-preset",
        "medium",
        "-movflags",
        "+faststart",
        out_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        sys.stderr.write(f"Error: ffmpeg failed ({result.returncode}):\n{result.stderr}\n")
        sys.exit(result.returncode)


def render_video(
    scene: AssemblyScene,
    fps: int,
    out_path: str,
    frames_dir: str | None,
) -> None:
    ffmpeg_path = require_ffmpeg()
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    total_frames = int(round(scene.plan.duration * fps))
    t_start = time.monotonic()
    report_interval = max(1, total_frames // 10)

    if frames_dir is not None:
        os.makedirs(frames_dir, exist_ok=True)
        for idx in range(total_frames):
            scene.render_at(idx / fps)
            scene.write_png(os.path.join(frames_dir, f"frame_{idx:06d}.png"))
            if (idx + 1) % report_interval == 0 or idx + 1 == total_frames:
                elapsed = time.monotonic() - t_start
                pct = 100.0 * (idx + 1) / total_frames
                print(
                    f"[{scene.plan.name}] rendered {idx + 1}/{total_frames} frames ({pct:.0f}%) in {elapsed:.1f}s",
                    flush=True,
                )
        encode_from_frames_dir(ffmpeg_path, frames_dir, fps, out_path)
    else:
        cmd = [
            ffmpeg_path,
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{scene.width}x{scene.height}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-preset",
            "medium",
            "-movflags",
            "+faststart",
            out_path,
        ]
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None
        assert proc.stderr is not None
        try:
            for idx in range(total_frames):
                scene.render_at(idx / fps)
                proc.stdin.write(scene.capture_rgb_bytes())
                if (idx + 1) % report_interval == 0 or idx + 1 == total_frames:
                    elapsed = time.monotonic() - t_start
                    pct = 100.0 * (idx + 1) / total_frames
                    print(
                        f"[{scene.plan.name}] encoded {idx + 1}/{total_frames} frames ({pct:.0f}%) in {elapsed:.1f}s",
                        flush=True,
                    )
        finally:
            proc.stdin.close()
        stderr_bytes = proc.stderr.read()
        ret = proc.wait()
        if ret != 0:
            sys.stderr.write(
                f"Error: ffmpeg failed ({ret}):\n{stderr_bytes.decode('utf-8', errors='replace')}\n"
            )
            sys.exit(ret)

    total_elapsed = time.monotonic() - t_start
    print(
        f"Wrote {out_path} ({scene.plan.duration:.1f}s, {total_frames} frames @ {fps} fps, {scene.width}x{scene.height}) in {total_elapsed:.1f}s",
        flush=True,
    )


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render Rokenbox v0.3 assembly animation videos or preview stills."
    )
    parser.add_argument(
        "--clip",
        choices=("vehicle", "remote"),
        default="vehicle",
        help="Assembly clip to render (default: vehicle).",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output file path (.mp4 for video, .png for --still).",
    )
    parser.add_argument(
        "--size",
        type=parse_size,
        default=(1280, 720),
        help="Frame dimensions WxH (default: 1280x720).",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Frames per second for video output (default: 30).",
    )
    parser.add_argument(
        "--frames-dir",
        default=None,
        help="Optional directory to write PNG frames before invoking ffmpeg.",
    )
    parser.add_argument(
        "--still",
        type=float,
        default=None,
        help="Render a single PNG frame at time T seconds and exit.",
    )
    parser.add_argument(
        "--parts-dir",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"),
        help="Directory containing the STL files (default: ./parts).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.fps <= 0:
        sys.stderr.write("Error: --fps must be a positive integer.\n")
        return 1

    plan = build_vehicle_clip() if args.clip == "vehicle" else build_remote_clip()
    width, height = args.size
    scene = AssemblyScene(plan, args.parts_dir, width, height)

    if args.still is not None:
        out_path = args.out or f"{args.clip}_still_{args.still:.2f}s.png"
        if args.still < 0.0 or args.still > plan.duration:
            sys.stderr.write(
                f"Warning: --still {args.still}s clamped to clip range [0.0, {plan.duration:.1f}]s.\n"
            )
        scene.render_at(args.still)
        scene.write_png(out_path)
        print(f"Wrote {out_path} (t={clamp(args.still, 0.0, plan.duration):.2f}s)", flush=True)
        return 0

    out_path = args.out or f"{args.clip}_assembly.mp4"
    render_video(scene, args.fps, out_path, args.frames_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
