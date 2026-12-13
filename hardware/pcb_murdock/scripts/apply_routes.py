# Carga tracks.json en la placa, agrega los planos de GND (arriba y abajo) y los rellena.
# Correr con el Python de KiCad despues de build_board.py y route.py.
import json, os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
UNA_CARA = os.environ.get("MURDOCK_1CARA") == "1"
PCB = os.path.normpath(os.path.join(HERE, "..", "murdock_base_1cara.kicad_pcb" if UNA_CARA else "murdock_base.kicad_pcb"))
board = pcbnew.LoadBoard(PCB)
R = json.load(open(os.path.join(HERE, "tracks_1cara.json" if UNA_CARA else "tracks.json")))
mm = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I_MM(x, y)
nets = board.GetNetsByName()
LAY = {0: pcbnew.F_Cu, 1: pcbnew.B_Cu}

for t in list(board.GetTracks()):
    board.Remove(t)
for z in list(board.Zones()):
    board.Remove(z)

for s in R["tracks"]:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P(*s["a"])); t.SetEnd(P(*s["b"])); t.SetWidth(mm(s["w"]))
    t.SetLayer(LAY[s["layer"]]); t.SetNet(nets[s["net"]]); board.Add(t)
vd, vdr = R["via"]
for f in [f for f in board.GetFootprints() if f.GetReference().startswith("W")]:
    board.Remove(f)
if UNA_CARA:
    # Cada puente: un alambre aislado por arriba entre dos agujeros con pad abajo
    for k, jp in enumerate([j for j in R.get("jumpers", []) if j["a"] != j["b"]]):
        fp = pcbnew.FOOTPRINT(board); fp.SetReference("W%d" % (k + 1)); fp.SetValue("puente")
        fp.SetPosition(P(*jp["a"])); board.Add(fp)
        for at in (jp["a"], jp["b"]):
            pd = pcbnew.PAD(fp); pd.SetNumber("1"); pd.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pd.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pd.SetSize(P(vd, vd)); pd.SetDrillSize(P(vdr, vdr))
            pd.SetLayerSet(pd.PTHMask()); pd.SetPosition(P(*at)); pd.SetNet(nets[jp["net"]]); fp.Add(pd)
        fp.SetDuplicatePadNumbersAreJumpers(True)
        ln = pcbnew.PCB_SHAPE(fp); ln.SetShape(pcbnew.SHAPE_T_SEGMENT); ln.SetStart(P(*jp["a"])); ln.SetEnd(P(*jp["b"]))
        # en una placa casera no hay serigrafia: el puente se dibuja en Dwgs.User (guia de montaje)
        ln.SetLayer(pcbnew.Dwgs_User); ln.SetWidth(mm(0.4)); fp.Add(ln)
        fp.Reference().SetLayer(pcbnew.Dwgs_User)
        fp.Reference().SetTextSize(P(1.0, 1.0)); fp.Reference().SetTextThickness(mm(0.15))
        mx, my = (jp["a"][0] + jp["b"][0]) / 2, (jp["a"][1] + jp["b"][1]) / 2
        fp.Reference().SetPosition(P(mx, my - 1.0)); fp.Value().SetVisible(False)
for v in ([] if UNA_CARA else R["vias"]) + R.get("gnd_vias", []):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(P(*v["at"])); via.SetWidth(mm(vd)); via.SetDrill(mm(vdr))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(nets[v["net"]]); board.Add(via)

# Reglas basicas (JLCPCB las cumple de sobra)
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.2)); nc.SetTrackWidth(mm(0.3)); nc.SetViaDiameter(mm(0.8)); nc.SetViaDrill(mm(0.4))
ds.m_TrackMinWidth = mm(0.2); ds.m_MinClearance = mm(0.2); ds.m_CopperEdgeClearance = mm(0.4)
if UNA_CARA:
    nc.SetClearance(mm(0.3)); ds.m_MinClearance = mm(0.3); ds.m_TrackMinWidth = mm(0.6)
ds.m_HoleToHoleMin = mm(0.25)

# Planos de GND en las dos capas
X0, Y0, X1, Y1 = 100, 100, 200, 177
for layer in ((pcbnew.B_Cu,) if UNA_CARA else (pcbnew.F_Cu, pcbnew.B_Cu)):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"])
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]:
        ol.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.6 if UNA_CARA else 0.3)); z.SetMinThickness(mm(0.5 if UNA_CARA else 0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if UNA_CARA else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("ok", len(R["tracks"]), "tramos,", len(R["vias"]), "vias")
