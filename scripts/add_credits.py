"""Write the designer and supervisor lines under every BRACU Duburi logo on the silkscreen.

usage: python3 add_credits.py board.kicad_pcb [more boards ...]     (KiCad 7's python)

The board's file name picks the layout below. Run it last, after add_logo.py / add_logo_pix.py.
Safe to run again: the old lines are replaced. Only the two silkscreen layers change.

Front of v1 / v2.1 / v2.2: TFT1 covers everything below y = 54.5 mm, so the logo is 12.3 mm wide there
to leave room for the lines between the board edge (47 mm) and the TFT.
v1 had no logo. It got one with:
  python3 add_logo_pix.py duburi_dashboard_v1.kicad_pcb ../docs/duburi_logo.png 12.5 30.5 41.0 30.2 7.9 18.0"""
import os, sys, pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

NAME = "Md. Jarif Alam"
SUPERVISOR = "Supervised by Dr. Md. Khalilur Rahman"
SUPERVISOR_1, SUPERVISOR_2 = "Supervised by", "Dr. Md. Khalilur Rahman"      # the same on two lines, where one line is too wide
F, B = pcbnew.F_SilkS, pcbnew.B_SilkS

# layer: (logo box: left x, top y, width, or None = leave the logo where it is,
#         [(text, height, centre y), ...])                                          all in sheet mm
TOP_EDGE = ((132.65, 47.35, 12.3), [(NAME, 0.8, 52.6), (SUPERVISOR, 0.8, 53.8)])      # a GND via (140, 52) falls in the gap after "Jarif"
UNDER_TFT1 = (None, [(NAME, 1.5, 87.2), (SUPERVISOR, 1.2, 90.0)])
LAYOUT = {
    "duburi_dashboard_v1": {F: TOP_EDGE, B: UNDER_TFT1},
    "duburi_dashboard_v2_1": {F: TOP_EDGE, B: UNDER_TFT1},
    "duburi_dashboard_v2_2": {F: TOP_EDGE, B: UNDER_TFT1},
    "duburi_dashboard_pixhawk": {
        F: (None, [(NAME, 1.0, 165.4), (SUPERVISOR_1, 0.9, 166.95), (SUPERVISOR_2, 0.9, 168.45)]),
        B: (None, [(NAME, 1.5, 74.1), (SUPERVISOR, 1.1, 77.3)])},
    "duburi_dashboard_c3": {
        F: ((101.5, 172.9, 18.0), [(NAME, 1.0, 180.75), (SUPERVISOR_1, 0.9, 182.3), (SUPERVISOR_2, 0.9, 183.8)]),
        B: (None, [(NAME, 1.6, 155.4), (SUPERVISOR, 1.2, 157.7)])},
}


def logo_shapes(drawings, layer):
    return [d for d in drawings if d.GetClass() == "PCB_SHAPE"
            and d.GetShape() == pcbnew.SHAPE_T_POLY and d.GetLayer() == layer]


def box(shapes):
    pts = [s.GetPolyShape().Outline(i).CPoint(j) for s in shapes for i in range(s.GetPolyShape().OutlineCount())
           for j in range(s.GetPolyShape().Outline(i).PointCount())]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def fit_logo(shapes, left, top, width):
    x0, y0, x1, _ = box(shapes)
    k = FromMM(width) / (x1 - x0)
    for s in shapes:
        old, new = s.GetPolyShape(), pcbnew.SHAPE_POLY_SET()
        for i in range(old.OutlineCount()):
            new.NewOutline()
            for j in range(old.Outline(i).PointCount()):
                p = old.Outline(i).CPoint(j)
                new.Append(int(round(FromMM(left) + (p.x - x0) * k)), int(round(FromMM(top) + (p.y - y0) * k)))
        s.SetPolyShape(new)


def add_text(board, layer, text, x, y, size):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(layer)
    t.SetMirrored(layer == B)
    t.SetPosition(VECTOR2I(int(x), FromMM(y)))
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(max(0.15, round(0.15 * size, 3))))       # JLCPCB: at least 0.8 mm high, 0.15 mm stroke
    board.Add(t)


def credit(path):
    layout = LAYOUT[os.path.splitext(os.path.basename(path))[0]]
    board = pcbnew.LoadBoard(path)
    drawings = list(board.GetDrawings())
    old_lines = [d for d in drawings if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (F, B)
                 and (d.GetText() in (NAME, SUPERVISOR_1) or "Khalilur" in d.GetText())]
    for layer, (logo_box, lines) in layout.items():
        shapes = logo_shapes(drawings, layer)
        if not shapes:
            raise SystemExit(f"{path}: no logo on {board.GetLayerName(layer)}, run add_logo.py first")
        if logo_box:
            fit_logo(shapes, *logo_box)
        x0, y0, x1, bottom = box(shapes)
        for text, height, y in lines:
            add_text(board, layer, text, (x0 + x1) / 2, y, height)
        print(os.path.basename(path), board.GetLayerName(layer),
              "logo", [round(ToMM(int(v)), 2) for v in (x0, y0, x1, bottom)], "lines at y", [y for _, _, y in lines])
    for d in old_lines:             # last: KiCad 7's python cannot list the drawings again after a Remove
        board.Remove(d)
    pcbnew.SaveBoard(path, board)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        credit(p)
