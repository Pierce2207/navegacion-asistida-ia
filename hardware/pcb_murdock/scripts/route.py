# Ruteador de grilla (A*, 2 capas) para la PCB de MURDOCK.
# Lee pads.json (de build_board.py) y escribe tracks.json. Necesita numpy.
# GND no se rutea: va por planos de cobre en las dos capas.
import json, heapq, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UNA_CARA = os.environ.get("MURDOCK_1CARA") == "1"
D = json.load(open(os.path.join(HERE, "pads_1cara.json" if UNA_CARA else "pads.json")))
G = 0.2                      # paso de la grilla (mm)
CLR = 0.2 + 0.16             # separacion de diseno + margen por la grilla
EDGE = 0.5                   # cobre a no menos de 0.5 mm del borde
VIA_D, VIA_DRILL = 0.8, 0.4
VIA_COST = 30
TOP_COST = 1.0
if UNA_CARA:   # planchado: pistas y separaciones gruesas; la capa de arriba son puentes de alambre
    CLR = 0.3 + 0.22
    VIA_D, VIA_DRILL = 2.0, 0.9
    VIA_COST = 200
    TOP_COST = 1.5
WIDTH = {"GND": 0.5, "VBAT": 1.0, "VF": 1.0, "VIN": 1.0, "+5V": 1.0, "+3V3": 0.6, "M1P": 0.5, "M2P": 0.5, "M3P": 0.5}
DEFAULT_W = 0.3
if UNA_CARA:
    WIDTH = {"GND": 0.9, "VBAT": 1.3, "VF": 1.3, "VIN": 1.3, "+5V": 1.3, "+3V3": 1.0, "M1P": 0.9, "M2P": 0.9, "M3P": 0.9}
    DEFAULT_W = 0.6
SKIP = {"GND", ""}   # GND se rutea al final como respaldo de los planos

X0, Y0, X1, Y1 = D["board"]
NX, NY = int(round((X1 - X0) / G)) + 1, int(round((Y1 - Y0) / G)) + 1
xs = X0 + np.arange(NX) * G
ys = Y0 + np.arange(NY) * G
XX, YY = np.meshgrid(xs, ys)          # [y, x]

FREE, KEEP = -1, -2
owner = np.full((2, NY, NX), FREE, dtype=np.int32)

# Zonas prohibidas: fuera de la placa, borde, ventana de antena, agujeros
r = 3.0
inside = (XX >= X0 + EDGE) & (XX <= X1 - EDGE) & (YY >= Y0 + EDGE) & (YY <= Y1 - EDGE)
for cx, cy, sx, sy in [(X0 + r, Y0 + r, -1, -1), (X1 - r, Y0 + r, 1, -1), (X0 + r, Y1 - r, -1, 1), (X1 - r, Y1 - r, 1, 1)]:
    corner = ((XX - cx) * sx > 0) & ((YY - cy) * sy > 0)
    inside &= ~(corner & (np.hypot(XX - cx, YY - cy) > r - EDGE))
c = D["cut"]
inside &= ~((XX > c[0] - EDGE) & (XX < c[2] + EDGE) & (YY > c[1] - EDGE) & (YY < c[3] + EDGE))
for b in D["holes"]:
    inside &= ~((XX > b[0] - EDGE) & (XX < b[2] + EDGE) & (YY > b[1] - EDGE) & (YY < b[3] + EDGE))
owner[:, ~inside] = KEEP

netnames = sorted({p["net"] for p in D["pads"] if p["net"]})
NID = {n: i for i, n in enumerate(netnames)}
nc_id = 10000

def pad_mask(p):
    b = p["box"]
    if p["circle"]:
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        return np.hypot(XX - cx, YY - cy) <= (b[2] - b[0]) / 2
    if p.get("oval"):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        w, h = b[2] - b[0], b[3] - b[1]
        rad = min(w, h) / 2
        hx, hy = max(0, w / 2 - rad), max(0, h / 2 - rad)
        dx = np.maximum(np.abs(XX - cx) - hx, 0); dy = np.maximum(np.abs(YY - cy) - hy, 0)
        return np.hypot(dx, dy) <= rad
    return (XX >= b[0]) & (XX <= b[2]) & (YY >= b[1]) & (YY <= b[3])

pad_cells = []
for p in D["pads"]:
    m = pad_mask(p)
    if p["net"]:
        nid = NID[p["net"]]
    else:
        nid = nc_id; nc_id += 1
    for l in ([1] if UNA_CARA else p["layers"]):   # una cara: solo hay cobre abajo
        owner[l][m & (owner[l] != KEEP)] = nid
    pad_cells.append(m)

def disk(rad_mm):
    rc = int(math.ceil(rad_mm / G))
    return [(dy, dx) for dy in range(-rc, rc + 1) for dx in range(-rc, rc + 1) if math.hypot(dx, dy) * G <= rad_mm + 1e-9]

def dilate(mask, rad_mm):
    out = np.zeros_like(mask)
    for dy, dx in disk(rad_mm):
        ys0, ys1 = max(0, dy), NY + min(0, dy)
        xs0, xs1 = max(0, dx), NX + min(0, dx)
        out[ys0:ys1, xs0:xs1] |= mask[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out

def paint_seg(l, nid, a, b, w):
    (x0, y0), (x1, y1) = a, b
    bx0, bx1 = min(x0, x1) - w, max(x0, x1) + w
    by0, by1 = min(y0, y1) - w, max(y0, y1) + w
    i0, i1 = max(0, int((bx0 - X0) / G)), min(NX, int((bx1 - X0) / G) + 2)
    j0, j1 = max(0, int((by0 - Y0) / G)), min(NY, int((by1 - Y0) / G) + 2)
    sx, sy = XX[j0:j1, i0:i1], YY[j0:j1, i0:i1]
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = np.clip(((sx - x0) * dx + (sy - y0) * dy) / L2, 0, 1) if L2 > 0 else 0
    d = np.hypot(sx - (x0 + t * dx), sy - (y0 + t * dy))
    sub = owner[l, j0:j1, i0:i1]
    sub[(d <= w / 2 + G / 2) & (sub == FREE)] = nid

def centerline_cells(l, a, b):
    # celdas por las que pasa de verdad el eje de la pista (para conectar la siguiente rama ahi)
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0)) / G) + 1
    out = set()
    for k in range(n + 1):
        t = k / n
        fx = (x0 + t * (x1 - x0) - X0) / G; fy = (y0 + t * (y1 - y0) - Y0) / G
        i, j = int(round(fx)), int(round(fy))
        if abs(fx - i) < 0.15 and abs(fy - j) < 0.15:
            out.add((l, j, i))
    return out

def line_free(blk, a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0)) / (G / 3)) + 1
    for k in range(n + 1):
        t = k / n
        i = int(round((x0 + t * (x1 - x0) - X0) / G)); j = int(round((y0 + t * (y1 - y0) - Y0) / G))
        if blk[j, i]:
            return False
    return True

def octi(a, b):
    # formas de unir a y b solo con tramos a 0/45/90 grados: directo, o recto + diagonal
    gx, gy = round((b[0] - a[0]) / G), round((b[1] - a[1]) / G)
    if gx == 0 or gy == 0 or abs(gx) == abs(gy):
        return [[]]
    d = min(abs(gx), abs(gy)); sx = 1 if gx > 0 else -1; sy = 1 if gy > 0 else -1
    m1 = (round(a[0] + sx * d * G, 3), round(a[1] + sy * d * G, 3))
    m2 = (round(b[0] - sx * d * G, 3), round(b[1] - sy * d * G, 3))
    return [[m1], [m2]]

def smooth(pts, blk):
    simp = [pts[0]]; k = 0
    while k < len(pts) - 1:
        nxt, mids = k + 1, []
        for m in range(len(pts) - 1, k + 1, -1):
            if not UNA_CARA:
                if line_free(blk, pts[k], pts[m]):
                    nxt = m; break
                continue
            for md in octi(pts[k], pts[m]):
                ch = [pts[k]] + md + [pts[m]]
                if all(line_free(blk, ch[i], ch[i + 1]) for i in range(len(ch) - 1)):
                    nxt, mids = m, md; break
            if mids or nxt == m:
                break
        simp += mids + [pts[nxt]]; k = nxt
    return simp

def astar(blk, vblk, sources, goals, goal_pts):
    # sources/goals: sets of (l, j, i)
    N = NX * NY
    gscore = {}
    heap = []
    def h(j, i):
        return min(max(abs(i - gi), abs(j - gj)) + 0.4142 * min(abs(i - gi), abs(j - gj)) for gj, gi in goal_pts)
    for s in sources:
        gscore[s] = 0.0
        heapq.heappush(heap, (h(s[1], s[2]), 0.0, s, None))
    came = {}
    steps = [(0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    while heap:
        f, gc, s, parent = heapq.heappop(heap)
        if s in came:
            continue
        came[s] = parent
        if s in goals:
            path = [s]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return path[::-1]
        l, j, i = s
        for dj, di, cst in steps:
            jj, ii = j + dj, i + di
            if 0 <= jj < NY and 0 <= ii < NX and not blk[l][jj, ii]:
                if di and dj and (blk[l][j, ii] or blk[l][jj, i]):
                    continue
                n = (l, jj, ii)
                ng = gc + (cst * TOP_COST if l == 0 else cst)
                if ng < gscore.get(n, 1e18):
                    gscore[n] = ng
                    heapq.heappush(heap, (ng + h(jj, ii), ng, n, s))
        if not vblk[j, i]:
            n = (1 - l, j, i)
            ng = gc + VIA_COST
            if not blk[1 - l][j, i] and ng < gscore.get(n, 1e18):
                gscore[n] = ng
                heapq.heappush(heap, (ng + h(j, i), ng, n, s))
    return None

def cells_of(mask, layers):
    js, is_ = np.nonzero(mask)
    return {(l, int(j), int(i)) for l in layers for j, i in zip(js, is_)}

def to_xy(j, i):
    return (round(X0 + i * G, 4), round(Y0 + j * G, 4))

# Agujeros de puente: nunca encima ni pegados a un pad de componente (de ningun net)
PAD_ZONE = None
if UNA_CARA:
    PAD_ZONE = dilate(np.any(np.array(pad_cells), axis=0), 0.4)
    # tampoco debajo del cuerpo de un componente (patio/courtyard)
    # solo bajo piezas que asientan planas sobre la placa (el resto deja pasar el alambre por debajo)
    for cy in [c for c in D.get("courtyards", []) if c["ref"] in ("C1", "C4", "C5", "F1")]:
        b = cy["box"]; m = VIA_D / 2 + 0.1
        PAD_ZONE |= (XX > b[0] - m) & (XX < b[2] + m) & (YY > b[1] - m) & (YY < b[3] + m)
HOLES = np.full((NY, NX), -1, dtype=np.int32)   # agujeros de puente ya puestos (id del net)
LAST_FAIL = []

def route_net(name, sub=None):
    nid = NID[name]; w = WIDTH.get(name, DEFAULT_W)
    blk = [dilate((owner[l] != nid) & (owner[l] != FREE), CLR + w / 2) for l in (0, 1)]
    vblk = dilate((owner[0] != nid) & (owner[0] != FREE), CLR + VIA_D / 2) | dilate((owner[1] != nid) & (owner[1] != FREE), CLR + VIA_D / 2)
    if UNA_CARA:
        # arriba solo van puentes de alambre aislado: pueden pasar sobre todo, menos fuera de la placa
        blk[0] = owner[0] == KEEP
        vblk = dilate((owner[1] != nid) & (owner[1] != FREE), CLR + VIA_D / 2) | (owner[0] == KEEP) | PAD_ZONE | (HOLES >= 0)
    pads = [(k, p) for k, p in enumerate(D["pads"]) if p["net"] == name and (sub is None or k in sub)]
    if len(pads) < 2:
        return ([], [], []), None
    # cada pad: sus celdas (libres de bloqueo propio)
    pc = []
    for k, p in pads:
        cs = cells_of(pad_cells[k], [1] if UNA_CARA else p["layers"])
        pc.append((p, cs))
    # empezar por el pad mas al centro del grupo
    tree = set(pc[0][1]); remaining = pc[1:]
    segs, vias, jumpers = [], [], []
    while remaining:
        goals = set().union(*[cs for _, cs in remaining])
        gpts = [(int(round((p["y"] - Y0) / G)), int(round((p["x"] - X0) / G))) for p, _ in remaining]
        for c in tree | goals:
            blk[c[0]][c[1], c[2]] = False
        path = astar(blk, vblk, tree, goals, gpts)
        if path is None:
            LAST_FAIL[:] = [p for p, _ in remaining]
            if os.environ.get("MURDOCK_DEBUG"):
                print("  falla", name, "no llega a", [p["ref"] + "." + p["num"] for p, _ in remaining], "desde", [p["ref"] + "." + p["num"] for p, cs in pc if cs <= tree])
            return None, name
        end = path[-1]
        hit = [k for k, (p, cs) in enumerate(remaining) if end in cs][0]
        tree |= remaining[hit][1]
        remaining.pop(hit)
        # partir en tramos por capa, alisar y pintar
        runs, cur = [], [path[0]]
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                runs.append(cur); cur = [b]
            else:
                cur.append(b)
        runs.append(cur)
        if UNA_CARA:
            # puente - tramito corto abajo - puente: se une en un solo puente (agujeros no encimados)
            k = 1
            while k < len(runs) - 1:
                if runs[k][0][0] == 1 and runs[k - 1][0][0] == 0 and runs[k + 1][0][0] == 0 and len(runs[k]) * G < 2.0:
                    runs[k - 1:k + 2] = [runs[k - 1] + runs[k + 1]]
                else:
                    k += 1
        for k in range(len(runs) - 1):
            vias.append(to_xy(runs[k][-1][1], runs[k][-1][2]))
        for run in runs:
            l = run[0][0]
            pts = [to_xy(c[1], c[2]) for c in run]
            if UNA_CARA and l == 0:
                jumpers.append({"net": name, "a": pts[0], "b": pts[-1]})
                for q in (pts[0], pts[-1]):
                    HOLES[np.hypot(XX - q[0], YY - q[1]) < 1.3] = nid
                continue
            simp = smooth(pts, blk[l])
            for a, b in zip(simp, simp[1:]):
                if a != b:
                    segs.append({"net": name, "layer": l, "a": a, "b": b, "w": w})
                    paint_seg(l, nid, a, b, w)
                    tree |= centerline_cells(l, a, b)
            tree |= {run[0], run[-1]}
        for v in vias[-(len(runs) - 1):] if len(runs) > 1 else []:
            for l in ((1,) if UNA_CARA else (0, 1)):
                paint_seg(l, nid, v, v, VIA_D)
    return (segs, [{"net": name, "at": v} for v in vias], jumpers), None

ORDER = ["VBAT", "VF", "VIN", "+5V", "+3V3", "M1P", "M2P", "M3P"]
def hpwl(n):
    ps = [p for p in D["pads"] if p["net"] == n]
    return (max(p["x"] for p in ps) - min(p["x"] for p in ps)) + (max(p["y"] for p in ps) - min(p["y"] for p in ps))
signals = sorted([n for n in netnames if n not in SKIP and n not in ORDER], key=hpwl)
order = [n for n in ORDER if n in NID] + signals + ["GND"]
if len(sys.argv) > 1:
    order = sys.argv[1].split(",") + [n for n in order if n not in sys.argv[1].split(",")]

base_owner = owner.copy()

def unpaint(n):
    nid = NID[n]
    for l in (0, 1):
        m = owner[l] == nid
        owner[l][m] = base_owner[l][m]
    HOLES[HOLES == nid] = -1

def erode(m, rad):
    return ~dilate(~m, rad)

def gnd_stitch(dry=False):
    # Aproxima el relleno del plano de GND (abajo) y une sus islas con puentes de alambre.
    from scipy import ndimage
    from scipy.spatial import cKDTree
    gid = NID["GND"]
    other = ((owner[1] != gid) & (owner[1] != FREE))
    zone = ~dilate(other, 0.6 + G)
    zone = dilate(erode(zone, 0.3), 0.3) | (owner[1] == gid)
    lab, _ = ndimage.label(zone, structure=np.ones((3, 3)))
    comps = set()
    for k, p in enumerate(D["pads"]):
        if p["net"] == "GND":
            ls = set(np.unique(lab[pad_cells[k]]).tolist()) - {0}
            comps |= ls
            if not ls:
                print("   pad GND sin plano:", p["ref"], p["num"])
    comps = sorted(comps)
    parent = {c: c for c in comps}
    def find(c):
        while parent[c] != c:
            c = parent[c]
        return c
    def candidates():
        ok = erode(zone, 0.9) & ~PAD_ZONE & (HOLES < 0)
        pts = {}
        for c in comps:
            js, is_ = np.nonzero(ok & (lab == c))
            pts[c] = np.c_[xs[is_], ys[js]]
        cand = []
        for a_ in comps:
            for b_ in comps:
                if a_ < b_ and len(pts[a_]) and len(pts[b_]) and find(a_) != find(b_):
                    d, ix = cKDTree(pts[b_]).query(pts[a_])
                    k = int(np.argmin(d))
                    cand.append((float(d[k]), a_, b_, tuple(pts[a_][k]), tuple(pts[b_][ix[k]])))
        return sorted(cand)[:1]
    jumps = []
    while True:
        cand = candidates()
        if not cand:
            break
        d, a_, b_, pa, pb = cand[0]
        if True:
            parent[find(a_)] = find(b_)
            if dry:
                continue
            pa = (round(float(pa[0]), 3), round(float(pa[1]), 3)); pb = (round(float(pb[0]), 3), round(float(pb[1]), 3))
            jumps.append({"net": "GND", "a": pa, "b": pb})
            for q in (pa, pb):
                HOLES[np.hypot(XX - q[0], YY - q[1]) < 1.3] = gid
    if dry:
        # pares (pad GND de una isla suelta, pad GND mas cercano del grupo mayor)
        groups = {}
        for c in comps:
            groups.setdefault(find(c), []).append(c)
        if len(groups) <= 1:
            return []
        main = max(groups.values(), key=lambda g: int(sum((lab == c).sum() for c in g)))
        gp = [(k, p) for k, p in enumerate(D["pads"]) if p["net"] == "GND"]
        def padlab(k):
            return set(np.unique(lab[pad_cells[k]]).tolist()) - {0}
        mainp = [(k, p) for k, p in gp if padlab(k) & set(main)]
        pairs = []
        for g in groups.values():
            if g is main:
                continue
            mine = [(k, p) for k, p in gp if padlab(k) & set(g)]
            pairs.append(min(((math.hypot(p["x"] - q["x"], p["y"] - q["y"]), k, m) for k, p in mine for m, q in mainp))[1:])
        return pairs
    # Islas sin lugar para un agujero: rutear una pista (con puentes si hace falta) hasta el grupo mayor
    segs = []
    w = WIDTH["GND"]
    for _ in range(20):
        groups = {}
        for c in comps:
            groups.setdefault(find(c), []).append(c)
        if len(groups) <= 1:
            break
        main = max(groups.values(), key=lambda g: int(sum((lab == c).sum() for c in g)))
        small = [g for g in groups.values() if g is not main][0]
        src_m = np.isin(lab, small); dst_m = np.isin(lab, main)
        blk = [owner[0] == KEEP, dilate(other, CLR + w / 2)]
        vblk = dilate(other, CLR + VIA_D / 2) | (owner[0] == KEEP) | PAD_ZONE | (HOLES >= 0)
        src = cells_of(src_m & ~blk[1], [1]); dst = cells_of(dst_m & ~blk[1], [1])
        dj, di = np.nonzero(dst_m & ~blk[1])
        sel = np.linspace(0, len(dj) - 1, min(len(dj), 300)).astype(int)
        path = astar(blk, vblk, src, dst, list(zip(dj[sel].tolist(), di[sel].tolist())))
        if path is None:
            print("   GND: isla sin salida", small, flush=True)
            parent[find(small[0])] = find(main[0])   # no se puede: se reporta
            continue
        runs, cur = [], [path[0]]
        for a_, b_ in zip(path, path[1:]):
            if a_[0] != b_[0]:
                runs.append(cur); cur = [b_]
            else:
                cur.append(b_)
        runs.append(cur)
        for run in runs:
            p = [to_xy(c[1], c[2]) for c in run]
            if run[0][0] == 0:
                jumps.append({"net": "GND", "a": p[0], "b": p[-1]})
                for q in (p[0], p[-1]):
                    HOLES[np.hypot(XX - q[0], YY - q[1]) < 1.3] = gid
                    paint_seg(1, gid, q, q, VIA_D)
                continue
            simp = smooth(p, blk[1])
            for a_, b_ in zip(simp, simp[1:]):
                if a_ != b_:
                    segs.append({"net": "GND", "layer": 1, "a": a_, "b": b_, "w": w})
                    paint_seg(1, gid, a_, b_, w)
        parent[find(small[0])] = find(main[0])
        other = ((owner[1] != gid) & (owner[1] != FREE))
    sueltas = len([1 for c in comps if find(c) != find(comps[0])]) if comps else 0
    print("   GND: islas", len(comps), "puentes", len(jumps), "pistas", len(segs), flush=True)
    return jumps, segs

def nm(it):
    return it if isinstance(it, str) else it[0]

def ripup_route(order, done=None, max_routes=400, radius=4.0):
    # Rutea en orden; si un net no llega, arranca los nets que tienen cobre cerca de los pads
    # que no alcanzo, lo vuelve a intentar primero y deja los arrancados para despues.
    # Un item puede ser un net ("P1") o un tramo de GND ("GND", (pad_a, pad_b)).
    if done is None:
        owner[:] = base_owner; HOLES[:] = -1
        done = {}
    fails, queue, count = {}, list(order), 0
    while queue and count < max_routes:
        n = queue.pop(0); count += 1
        res, bad = route_net(nm(n), None if isinstance(n, str) else set(n[1]))
        if not bad:
            done[n] = res; continue
        unpaint(nm(n))
        lost = [m for m in done if nm(m) == nm(n)]     # GND: unpaint borra todos sus tramos
        for m in lost:
            del done[m]
        fails[n] = fails.get(n, 0) + 1
        if fails[n] > 8:
            queue += [m for m in lost if m not in queue]
            continue
        near = np.zeros((NY, NX), dtype=bool)
        for p in LAST_FAIL + [p for k, p in enumerate(D["pads"]) if p["net"] == nm(n) and (isinstance(n, str) or k in n[1])]:
            near |= np.hypot(XX - p["x"], YY - p["y"]) < radius
        ids = set(np.unique(owner[1][near]).tolist()) | set(np.unique(HOLES[near]).tolist())
        rip = [m for m in done if NID[nm(m)] in ids and m != n]
        rip += [m for m in done if nm(m) in {nm(x) for x in rip} and m not in rip]
        for m in rip:
            unpaint(nm(m)); done.pop(m, None)
        print("  ", n, "no llega; arranco", rip, flush=True)
        queue = [n] + [q for q in queue if q not in rip and q not in lost] + rip + lost
    return done

def collect(done, order):
    segs, vias, jumps = [], [], []
    for n in list(order) + [m for m in done if m not in order]:
        if n in done and done[n]:
            segs += done[n][0]; vias += done[n][1]; jumps += done[n][2]
    return segs, vias, jumps, [n for n in order if n not in done]
import random
TRIES = int(os.environ.get("MURDOCK_TRIES", "1"))
best = None
SEEDS = [int(s) for s in os.environ["MURDOCK_SEED"].split(",")] if os.environ.get("MURDOCK_SEED") else range(TRIES)
for seed in SEEDS:
  if seed:
    rnd = random.Random(seed)
    sig = signals[:]; rnd.shuffle(sig)
    pw = [n for n in ORDER if n in NID]; rnd.shuffle(pw)
    order = (pw + sig) if rnd.random() < 0.5 else (sig + pw)
    order = order + ["GND"]
  if UNA_CARA:
      # en una cara GND va por el plano de cobre; las islas que queden se unen con puentes
      sig_order = [n for n in order if n != "GND"]
      done = ripup_route(sig_order)
      for it in range(6):
          pares = gnd_stitch(dry=True)
          print("   islas de GND sueltas:", len(pares), flush=True)
          if not pares:
              break
          done = ripup_route([("GND", p) for p in pares if ("GND", p) not in done] + [n for n in sig_order if n not in done], done=done)
      allsegs, allvias, alljump, failed = collect(done, sig_order)
      gj, gs = gnd_stitch()
      alljump += gj; allsegs += gs
      print("rip-up: fallaron", failed, flush=True)
  for attempt in range(0 if UNA_CARA else int(os.environ.get("MURDOCK_ATTEMPTS", "6"))):
      owner[:] = base_owner; HOLES[:] = -1
      allsegs, allvias, alljump, failed = [], [], [], []
      for n in order:
          res, bad = route_net(n)
          if bad:
              failed.append(bad); continue
          allsegs += res[0] if res else []
          allvias += res[1] if res else []
          alljump += res[2] if res else []
      print("intento", attempt, "orden", order[:6], "... fallaron:", failed)
      if not [f for f in failed if f != "GND"]:
          break
      order = failed + [n for n in order if n not in failed]
  nj = len(alljump) + 3 * len([f for f in failed if f != "GND"])
  print("semilla", seed, "puentes", len(alljump), "fallas", failed)
  if best is None or nj < best[0]:
      best = (nj, allsegs, allvias, alljump, failed)
_, allsegs, allvias, alljump, failed = best
json.dump({"tracks": allsegs, "vias": allvias, "jumpers": alljump, "via": [VIA_D, VIA_DRILL], "failed": failed}, open(os.path.join(HERE, os.environ.get("MURDOCK_OUT") or ("tracks_1cara.json" if UNA_CARA else "tracks.json")), "w"), indent=0)
print("tramos", len(allsegs), "vias", len(allvias), "puentes", len(alljump))
