#!/usr/bin/env python3
"""Rastert die SVGs aus out/ zu PNGs – ganz ohne Zusatzpakete.

Nutzt librsvg + cairo direkt über ctypes, weil auf manchen Systemen die
PyGObject-Typelibs für Rsvg/GdkPixbuf fehlen.

Aufruf:  python3 tools/svg2png.py
"""
import ctypes
import pathlib

WIDTH, HEIGHT = 640, 680

root = pathlib.Path(__file__).resolve().parent.parent
out_dir = root / "out"

rsvg = ctypes.CDLL("librsvg-2.so.2")
cairo = ctypes.CDLL("libcairo.so.2")

rsvg.rsvg_handle_new_from_data.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
rsvg.rsvg_handle_new_from_data.restype = ctypes.c_void_p
rsvg.rsvg_handle_render_cairo.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
rsvg.rsvg_handle_render_cairo.restype = ctypes.c_int

cairo.cairo_image_surface_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
cairo.cairo_image_surface_create.restype = ctypes.c_void_p
cairo.cairo_create.argtypes = [ctypes.c_void_p]
cairo.cairo_create.restype = ctypes.c_void_p
cairo.cairo_set_source_rgb.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double, ctypes.c_double]
cairo.cairo_paint.argtypes = [ctypes.c_void_p]
cairo.cairo_surface_write_to_png.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
cairo.cairo_destroy.argtypes = [ctypes.c_void_p]
cairo.cairo_surface_destroy.argtypes = [ctypes.c_void_p]


def render(svg_path: pathlib.Path, png_path: pathlib.Path) -> None:
    data = svg_path.read_bytes()
    err = ctypes.c_void_p()
    handle = rsvg.rsvg_handle_new_from_data(data, len(data), ctypes.byref(err))
    if not handle:
        raise RuntimeError(f"SVG konnte nicht gelesen werden: {svg_path}")

    surface = cairo.cairo_image_surface_create(0, WIDTH, HEIGHT)  # CAIRO_FORMAT_ARGB32
    ctx = cairo.cairo_create(surface)
    cairo.cairo_set_source_rgb(ctx, 1.0, 0.96, 0.98)
    cairo.cairo_paint(ctx)
    ok = rsvg.rsvg_handle_render_cairo(handle, ctx)
    cairo.cairo_surface_write_to_png(surface, str(png_path).encode())
    cairo.cairo_destroy(ctx)
    cairo.cairo_surface_destroy(surface)
    print(f"{png_path.name:18} render_ok={ok}")


def main() -> None:
    svgs = sorted(out_dir.glob("*.svg"))
    if not svgs:
        raise SystemExit("Keine SVGs in out/ – zuerst 'node tools/capture.js' ausführen.")
    for svg in svgs:
        render(svg, svg.with_suffix(".png"))


if __name__ == "__main__":
    main()
