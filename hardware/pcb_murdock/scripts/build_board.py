# Genera la PCB base de MURDOCK (AI-Thinker ESP32-CAM) sin pistas.
# Correr con el Python de KiCad:  "<KiCad>/bin/python.exe" build_board.py
# Coordenadas en mm (KiCad, Y hacia abajo). Placa: X 100..200, Y 100..177.
# Relacion con la carcasa (frente.stl): x_caja = X - 73.2 ; y_caja = 221.8 - Y
import json, os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, ".."))
LIB = os.path.join(os.path.dirname(pcbnew.__file__), "..", "..", "share", "kicad", "footprints")
if not os.path.isdir(LIB):
    LIB = "C:/Users/famil/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints"

mm = pcbnew.FromMM
# MURDOCK_1CARA=1: version de una sola cara para hacer en casa (planchado): cobre solo abajo,
# U2 (SMD) pasa a la cara de abajo y los pads se agrandan para taladrar a mano.
UNA_CARA = os.environ.get("MURDOCK_1CARA") == "1"
NAME = "murdock_base_1cara" if UNA_CARA else "murdock_base"
P = lambda x, y: pcbnew.VECTOR2I_MM(x, y)

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
nets = {}

def net(name):
    if name is None:
        return None
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

def place(lib, name, ref, value, x, y, rot=0, pads=None, bottom=False):
    fp = pcbnew.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in fp.Pads():
        n = (pads or {}).get(p.GetNumber())
        if n:
            p.SetNet(net(n))
    fp.Reference().SetTextSize(P(1.0, 1.0))
    fp.Reference().SetTextThickness(mm(0.15))
    fp.Value().SetVisible(False)
    return fp

def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(P(size, size))
    t.SetTextThickness(mm(size * 0.15))
    t.SetTextAngleDegrees(rot)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Cu):
        t.SetMirrored(True)
    board.Add(t)

def rect(x1, y1, x2, y2, layer, width=0.12):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(P(x1, y1))
    s.SetEnd(P(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)

# ---------------- Contorno ----------------
X0, Y0, X1, Y1 = 100, 100, 200, 177
r = 3.0
def seg(a, b, layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(layer); s.SetWidth(mm(0.1)); board.Add(s)
def arc(c, start, mid, end):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*start), P(*mid), P(*end)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
k = r * (1 - 0.70710678)
seg((X0 + r, Y0), (X1 - r, Y0)); seg((X1, Y0 + r), (X1, Y1 - r))
seg((X1 - r, Y1), (X0 + r, Y1)); seg((X0, Y1 - r), (X0, Y0 + r))
arc(None, (X1 - r, Y0), (X1 - k, Y0 + k), (X1, Y0 + r))
arc(None, (X1, Y1 - r), (X1 - k, Y1 - k), (X1 - r, Y1))
arc(None, (X0 + r, Y1), (X0 + k, Y1 - k), (X0, Y1 - r))
arc(None, (X0, Y0 + r), (X0 + k, Y0 + k), (X0 + r, Y0))
# Ventana sobre la antena de la ESP32-CAM (sin cobre ni FR4 encima de la antena)
CUT = (135.2, 137.6, 164.2, 145.2)
rect(CUT[0], CUT[1], CUT[2], CUT[3], pcbnew.Edge_Cuts, 0.1)

# ---------------- Agujeros a los postes de la caja ----------------
for i, (x, y) in enumerate([(108, 104), (108, 169), (192, 169)]):
    place("MountingHole", "MountingHole_2.7mm_M2.5", "H%d" % (i + 1), "M2.5", x, y)
# El 4.o poste esta ~1 mm corrido en el STL: agujero ovalado
h4 = pcbnew.FOOTPRINT(board); h4.SetReference("H4"); h4.SetValue("M2.5 ovalado")
h4.SetPosition(P(192, 104.6)); board.Add(h4)
pad = pcbnew.PAD(h4); pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
pad.SetShape(pcbnew.PAD_SHAPE_OVAL); pad.SetSize(P(2.7, 3.9)); pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
pad.SetDrillSize(P(2.7, 3.9)); pad.SetLayerSet(pad.UnplatedHoleMask()); pad.SetPosition(P(192, 104.6))
h4.Add(pad); h4.Reference().SetVisible(False); h4.Value().SetVisible(False)
if UNA_CARA:
    # anillo de cobre alrededor de cada agujero de montaje, para verlo claro en la hoja de planchado
    import math as _m
    for (x, y, hy) in [(108, 104, 0), (108, 169, 0), (192, 169, 0), (192, 104.6, 0.6)]:
        R = 1.95; pts = []
        for k in range(49):
            t = 2 * _m.pi * k / 48
            cy = y + (hy if _m.sin(t) > 0 else -hy)      # ovalado: semicirculos separados 2*hy
            pts.append((x + R * _m.cos(t), cy + R * _m.sin(t)))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(ax, ay)); s.SetEnd(P(bx, by)); s.SetLayer(pcbnew.B_Cu); s.SetWidth(mm(0.2)); board.Add(s)

# ---------------- ESP32-CAM (por debajo, camara hacia el piso) ----------------
JX_L, JX_R, JY = 138.27, 161.13, 108.42
place("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical", "J1", "ESP32-CAM fila 3V3",
      JX_L, JY, 0, {"1": None, "2": None, "3": "IO0", "4": "GND", "5": None, "6": "U0R", "7": "U0T", "8": "GND"}, bottom=True)
place("Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical", "J2", "ESP32-CAM fila 5V",
      JX_R, JY, 0, {"1": "+5V", "2": "GND", "3": "IO12", "4": "IO13", "5": "IO15", "6": "IO14", "7": "IO2", "8": "IO4"}, bottom=True)

# ---------------- Alimentacion ----------------
place("Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J3", "BAT 7.4V", 110.5, 124, 270, {"1": "VBAT", "2": "GND"})
place("Fuse", "Fuse_Bourns_MF-RG300", "F1", "PTC 1.1A", 108, 132, 0, {"1": "VBAT", "2": "VF"})
place("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "D1", "1N5819", 110, 139, 0, {"1": "VIN", "2": "VF"})
# Modulo LM2596 (43x21 mm) sobre 4 pines en sus esquinas
lm = pcbnew.FOOTPRINT(board); lm.SetReference("U1"); lm.SetValue("LM2596 modulo")
LMX, LMY = 133.5, 161.0
lm.SetPosition(P(LMX, LMY)); board.Add(lm)
for name, dx, dy, n in [("1", -19, -7.5, "VIN"), ("2", -19, 7.5, "GND"), ("3", 19, -7.5, "+5V"), ("4", 19, 7.5, "GND")]:
    pd = pcbnew.PAD(lm); pd.SetNumber(name); pd.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pd.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pd.SetSize(P(2.8, 2.8)); pd.SetDrillSize(P(1.4, 1.4))
    pd.SetLayerSet(pd.PTHMask()); pd.SetPosition(P(LMX + dx, LMY + dy)); pd.SetNet(net(n)); lm.Add(pd)
lm.Reference().SetTextSize(P(1, 1))
for (x1, y1, x2, y2) in [(-21.5, -10.5, 21.5, 10.5)]:
    for lay in (pcbnew.F_SilkS, pcbnew.F_CrtYd):
        s = pcbnew.PCB_SHAPE(lm); s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(P(LMX + x1, LMY + y1)); s.SetEnd(P(LMX + x2, LMY + y2)); s.SetLayer(lay); s.SetWidth(mm(0.12)); lm.Add(s)
place("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", "C1", "1000uF 10V", 159, 151, 0, {"1": "+5V", "2": "GND"})
place("Package_TO_SOT_SMD", "SOT-223-3_TabPin2", "U2", "AMS1117-3.3", 186, 126, 0, {"1": "GND", "2": "+3V3", "3": "+5V"}, bottom=UNA_CARA)
place("Capacitor_THT", "CP_Radial_D5.0mm_P2.50mm", "C4", "10uF", 173.5, 133.5, 0, {"1": "+5V", "2": "GND"})
place("Capacitor_THT", "CP_Radial_D5.0mm_P2.50mm", "C5", "100uF 6.3V", 182.5, 133, 0, {"1": "+3V3", "2": "GND"})

# ---------------- Audio ----------------
place("Connector_PinSocket_2.54mm", "PinSocket_1x07_P2.54mm_Vertical", "J4", "MAX98357A", 172, 112, 0,
      {"1": "IO13", "2": "IO12", "3": "IO2", "4": None, "5": None, "6": "GND", "7": "+5V"})
place("Connector_JST", "JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", "J5", "MIC INMP441", 174, 105, 0,
      {"1": "+3V3", "2": "GND", "3": "GND", "4": "IO13", "5": "IO14", "6": "IO2"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R5", "10k", 143, 131, 0, {"1": "IO12", "2": "GND"})

# ---------------- GPS y programacion ----------------
place("Connector_JST", "JST_XH_S3B-XH-A_1x03_P2.50mm_Horizontal", "J6", "GPS", 110.5, 110.5, 270, {"1": "+5V", "2": "GND", "3": "GPS_TX"})
place("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "JP1", "GPS-RX", 131, 121, 0, {"1": "U0R", "2": "GPS_TX"})
place("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "J7", "PROG", 131, 109, 0,
      {"1": "GND", "2": "U0T", "3": "U0R", "4": "IO0"})

# ---------------- Hapticos (PCF8574 + 2 PNP) y boton ----------------
place("Package_DIP", "DIP-16_W7.62mm_Socket", "U3", "PCF8574P", 177, 138, 0,
      {"1": "GND", "2": "GND", "3": "GND", "4": "P0", "5": "P1", "6": "P2", "7": "P3", "8": "GND",
       "14": "IO4", "15": "IO15", "16": "+3V3"})
place("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "C3", "100nF", 188.5, 140, 90, {"1": "+3V3", "2": "GND"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R1", "10k", 176, 120, 90, {"1": "+3V3", "2": "IO15"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R2", "10k", 179.5, 120, 90, {"1": "+3V3", "2": "IO4"})
place("Package_TO_SOT_THT", "TO-92_Inline_Wide", "Q1", "S8550", 160, 162, 0, {"1": "+3V3", "2": "B1", "3": "M1P"})
place("Package_TO_SOT_THT", "TO-92_Inline_Wide", "Q2", "S8550", 169, 162, 0, {"1": "+3V3", "2": "B2", "3": "M2P"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R3", "470", 177, 160, 0, {"1": "P0", "2": "B1"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R4", "470", 177, 164, 0, {"1": "P2", "2": "B2"})
place("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal", "D2", "1N4148", 159, 167.5, 0, {"1": "M1P", "2": "GND"})
place("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal", "D3", "1N4148", 168, 171, 0, {"1": "M2P", "2": "GND"})
place("Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J8", "MOTOR IZQ", 110.5, 143.8, 270, {"1": "M1P", "2": "GND"})
place("Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J11", "MOTOR CENTRO", 190, 147.5, 90, {"1": "M3P", "2": "GND"})
# Tercer motor (centro, P1 del PCF8574)
place("Package_TO_SOT_THT", "TO-92_Inline_Wide", "Q3", "S8550", 178.5, 170, 0, {"1": "+3V3", "2": "B3", "3": "M3P"})
place("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "R6", "470", 158, 175, 0, {"1": "P1", "2": "B3"})
place("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal", "D4", "1N4148", 169, 175, 0, {"1": "M3P", "2": "GND"})
place("Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J9", "MOTOR DER", 190, 157.5, 90, {"1": "M2P", "2": "GND"})
place("Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J10", "BOTON", 190, 117, 90, {"1": "P3", "2": "GND"})

# ---------------- Puntos de prueba ----------------
place("TestPoint", "TestPoint_THTPad_D2.0mm_Drill1.0mm", "TP1", "+5V", 124, 147, 0, {"1": "+5V"})
place("TestPoint", "TestPoint_THTPad_D2.0mm_Drill1.0mm", "TP2", "+3V3", 196, 131, 0, {"1": "+3V3"})
place("TestPoint", "TestPoint_THTPad_D2.0mm_Drill1.0mm", "TP3", "GND", 128, 147, 0, {"1": "GND"})

# ---------------- Serigrafia: referencias y rotulos ----------------
fps = {f.GetReference(): f for f in board.GetFootprints()}
for ref, num in (("J6", "2"), ("J4", "6"), ("U3", "8")):   # pads con un solo radio termico: conexion solida
    for p in fps[ref].Pads():
        if p.GetNumber() == num:
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for ref in ("H1", "H2", "H3", "J8", "J9", "J11", "J1", "J2"):
    fps[ref].Reference().SetVisible(False)
for ref, x, y, rot in [("C1", 168.0, 151, 0), ("J7", 133.6, 106.4, 0),
                       ("D2", 156.0, 167.5, 90), ("R3", 186.6, 160, 0), ("R4", 186.6, 164, 0), ("R1", 176, 122.7, 0), ("R2", 179.5, 122.7, 0),
                       ("J4", 172, 129.9, 0), ("C3", 191.2, 137.5, 90), ("C5", 188.0, 131.0, 0), ("J6", 106, 107.2, 0), ("J3", 115.2, 121.4, 0), ("J10", 194, 110.3, 0), ("JP1", 128.2, 122.3, 0)]:
    t = fps[ref].Reference(); t.SetPosition(P(x, y)); t.SetTextAngleDegrees(rot)

text("MURDOCK v1 - base ESP32-CAM", 150, 102.2, 1.2)
for lbl, y in [("5V", 111), ("GND", 113.5), ("TX", 116)]:
    text(lbl, 114.6, y - 0.5, 0.8)
text("GPS", 104.5, 120.0, 0.8)
for lbl, y in [("BAT+", 124), ("GND", 126.5)]:
    text(lbl, 115.2, y, 0.8)
for lbl, y in [("GND", 109), ("TX", 111.54), ("RX", 114.08), ("IO0", 116.62)]:
    text(lbl, 127.4, y, 0.8)
text("PROG", 129.6, 106.4, 0.8)
text("JP1: quitar", 124.2, 125.8, 0.8)
text("para grabar", 124.2, 127.1, 0.8)
for i, lbl in enumerate(["3V3", "GND", "L/R", "WS", "SCK", "SD"]):
    text(lbl, 174 + 2.5 * i, 109.6, 0.8)
for i, lbl in enumerate(["LRC", "BCLK", "DIN", "GAIN", "SD", "GND", "VIN"]):
    text(lbl, 168.2, 112 + 2.54 * i, 0.8)
text("MAX98357A", 162, 129.9, 0.8)
for lbl, x, y in [("IN+", 118.2, 153.5), ("IN-", 118.2, 168.5), ("OUT+", 148.3, 153.5), ("OUT-", 148.3, 168.5)]:
    text(lbl, x, y, 1.0)
text("ajustar a 5.0 V antes de conectar", 133.5, 165.5, 0.9)
text("ANTENA ESP32 (sin cobre)", 149.7, 136.3, 0.8)
text("BTN", 197.5, 110.3, 0.8)
text("IZQ", 116.0, 145.05, 0.8)
text("CEN", 186.7, 146.25, 0.8, rot=90)
text("DER", 186.7, 156.25, 0.8, rot=90)
text("E B C", 162.54, 165.0, 0.8)
text("E B C", 171.54, 165.0, 0.8)
text("E B C", 181.04, 173.0, 0.8)
# Cara de abajo: silueta de la ESP32-CAM y del lente
for lay in (pcbnew.B_Fab,):
    rect(136.2, 103.7, 163.2, 144.2, lay)
s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(P(149.0, 115.8))
s.SetEnd(P(153.0, 115.8)); s.SetLayer(pcbnew.B_SilkS); s.SetWidth(mm(0.15)); board.Add(s)
text("LENTE", 149.0, 121.5, 1.0, pcbnew.B_SilkS)
text("ESP32-CAM aqui, camara hacia el piso", 149.0, 133.5, 0.9, pcbnew.B_SilkS)
text("J1 3V3", 138.27, 105.6, 0.8, pcbnew.B_SilkS)
text("J2 5V", 161.13, 105.6, 0.8, pcbnew.B_SilkS)
rect(172.0, 110.4, 191.4, 128.6, pcbnew.F_Fab)

if UNA_CARA:
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                s = p.GetSize(pcbnew.F_Cu)
                w, h = max(pcbnew.ToMM(s.x), 2.0), max(pcbnew.ToMM(s.y), 2.0)
                p.SetSize(pcbnew.F_Cu, P(w, h))
    text("MURDOCK", 130, 175.3, 1.5, pcbnew.B_Cu)   # en espejo: se lee al derecho en el cobre ya planchado
pcbnew.SaveBoard(os.path.join(OUT, NAME + ".kicad_pcb"), board)

# Exporta cobre y obstaculos para el ruteador
data = {"board": [X0, Y0, X1, Y1], "cut": CUT, "pads": [], "holes": [], "courtyards": []}
if UNA_CARA:
    data["holes"].append([123.5, 174.0, 136.5, 176.6])   # texto de cobre
board.BuildConnectivity()
for fp in board.GetFootprints():
    fp.BuildCourtyardCaches()
    for L in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        cy = fp.GetCourtyard(L)
        if cy.OutlineCount():
            bb = cy.BBox()
            data["courtyards"].append({"ref": fp.GetReference(), "box": [pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())]})
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        box = [pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())]
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            data["holes"].append(box)
            continue
        lay = [l for l, L in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(L)]
        shp = p.GetShape(pcbnew.F_Cu if 0 in lay else pcbnew.B_Cu)
        circ = shp == pcbnew.PAD_SHAPE_CIRCLE
        oval = shp == pcbnew.PAD_SHAPE_OVAL
        data["pads"].append({"ref": fp.GetReference(), "num": p.GetNumber(), "net": p.GetNetname(),
                             "x": pcbnew.ToMM(p.GetPosition().x), "y": pcbnew.ToMM(p.GetPosition().y),
                             "box": box, "layers": lay, "circle": bool(circ), "oval": bool(oval)})
json.dump(data, open(os.path.join(HERE, "pads_1cara.json" if UNA_CARA else "pads.json"), "w"), indent=1)
print("ok", len(data["pads"]), "pads,", len(nets), "nets")
