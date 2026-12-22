"""Pancracio's walk v2: planted heel-toe footfalls, hips that rise and fall (the legs never stretch beyond
their length), a last step that brings the feet together, and arm swing opposite to the legs."""
import json, math, sys
ymin = float(sys.argv[1]) if len(sys.argv) > 1 else 1.03
out = sys.argv[2] if len(sys.argv) > 2 else 'p2.json'
ZOBJ = 0.55; ANCHO = 0.10; TOB = 0.08; H = 0.78
LPIE, DZPIE = 0.10, 0.065          # ankle→toe: 10 cm forward, 6.5 cm down
CADERA = 0.92; MED = 0.084; LR = 0.85 * 0.99
RUMBO0 = 25.0
def lerp(a, b, k): return a + (b - a) * k
def s_(k): k = min(1, max(0, k)); return k * k * (3 - 2 * k)
ruta = [(1, 0.30, 1.10), (24, 0.30, 1.10), (32, 0.46, ymin + 0.02), (38, 0.62, ymin), (46, 0.80, ymin + 0.05), (70, 1.30, 1.22), (96, 1.85, 1.38), (120, 1.85, 1.38)]
def pos(f):
    for (f0, x0, y0), (f1, x1, y1) in zip(ruta, ruta[1:]):
        if f0 <= f <= f1:
            k = s_((f - f0) / (f1 - f0)) if (f0, f1) in ((24, 32), (70, 96)) else (f - f0) / (f1 - f0)
            return lerp(x0, x1, k), lerp(y0, y1, k)
    return ruta[-1][1:]
F = [f / 4 for f in range(4, 481)]; P = [pos(f) for f in F]; S = [0.0]
for a, b in zip(P, P[1:]): S.append(S[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
SEND = S[-1]
def en_s(s):
    for i in range(len(S) - 1):
        if S[i] <= s <= S[i + 1] and S[i + 1] > S[i]:
            k = (s - S[i]) / (S[i + 1] - S[i]); return lerp(P[i][0], P[i + 1][0], k), lerp(P[i][1], P[i + 1][1], k)
    return P[-1] if s > 0 else P[0]
def s_de_f(f):
    i = min(range(len(F)), key=lambda j: abs(F[j] - f)); return S[i]
def rumbo_camino(s):
    a = en_s(max(0, s - 0.05)); b = en_s(min(SEND, s + 0.05)); dx, dy = b[0] - a[0], b[1] - a[1]
    return math.degrees(math.atan2(dx, -dy)) if math.hypot(dx, dy) > 1e-4 else None
RFIN = 20.0    # facing the camera, as in the approved final frame
def rumbo_pisada(s):
    if s <= 0: return RUMBO0
    if s >= SEND - 1e-6: return RFIN
    return rumbo_camino(s)
def ejes(rg):
    r = math.radians(rg); return (math.sin(r), -math.cos(r)), (math.cos(r), math.sin(r))   # front, left
# footfalls: n steps of ZS; L on the odd ones, R on the even ones; the last pair brings the feet together at SEND
n = max(3, round(SEND / ZOBJ)); ZS = SEND / n
hu = {'L': [0.0], 'R': [0.0]}
for k in range(1, n): hu['L' if k % 2 else 'R'].append(k * ZS)
for l in 'LR': hu[l].append(SEND)
ultimo = 'L' if (n - 1) % 2 else 'R'          # the foot furthest ahead before the end: it is the one that closes
def ventana(lado, a, b):
    if b >= SEND - 1e-6 and lado == ultimo: return SEND - 0.45 * ZS, SEND - 0.05   # short step that brings the feet together
    ini, fin = b - 1.45 * ZS, b - 0.5 * ZS
    if b >= SEND - 1e-6: ini, fin = b - 1.3 * ZS, b - 0.3 * ZS     # last long step: lands closer to the hip
    if a == 0.0: ini = max(0.01, ini); fin = max(ini + 0.2, fin)
    return ini, fin
def huella(lado, s):
    x, y = en_s(s); fr, iz = ejes(rumbo_pisada(s)); sg = 1 if lado == 'L' else -1
    return (x + sg * ANCHO * iz[0], y + sg * ANCHO * iz[1]), fr
def pie_en(base, fr, th, pivote):
    """ankle and toe with the foot tilted th degrees (positive: heel up), rotating about the toe or the ankle"""
    v0 = math.hypot(LPIE, DZPIE); a0 = math.atan2(-DZPIE, LPIE); a = a0 - math.radians(th)
    off = (v0 * math.cos(a), v0 * math.sin(a))   # ankle→toe as (forward, up)
    if pivote == 'tobillo':
        tob = (base[0], base[1], -H + TOB)
    else:   # base is the flat toe
        punta = (base[0] + fr[0] * LPIE, base[1] + fr[1] * LPIE, -H + TOB - DZPIE)
        tob = (punta[0] - fr[0] * off[0], punta[1] - fr[1] * off[0], punta[2] - off[1])
    return list(tob), [tob[0] + fr[0] * off[0], tob[1] + fr[1] * off[0], tob[2] + off[1]]
THMAX = 30.0; THGOLPE = -12.0
def pie(lado, s):
    h = hu[lado]
    for a, b in zip(h, h[1:]):
        ini, fin = ventana(lado, a, b)
        corto = b >= SEND - 1e-6 and lado == ultimo
        tm = 15.0 if corto else THMAX
        if s < ini:   # planted at a; the heel lifts before push-off
            (bx, by), fr = huella(lado, a)
            th = tm * s_((s - (ini - 0.2)) / 0.2) if s > a + 0.02 else 0.0
            return pie_en((bx, by), fr, th, 'punta')
        if s <= fin:  # swing from a to b
            k = (s - ini) / (fin - ini); kk = s_(k)
            (ax_, ay_), fa = huella(lado, a); (bx, by), fb = huella(lado, b)
            t0, p0 = pie_en((ax_, ay_), fa, tm, 'punta'); t1, p1 = pie_en((bx, by), fb, THGOLPE, 'tobillo')
            fr = (lerp(fa[0], fb[0], kk), lerp(fa[1], fb[1], kk)); n_ = math.hypot(*fr); fr = (fr[0] / n_, fr[1] / n_)
            th = lerp(tm, THGOLPE, s_(k * 1.3))
            tob = [lerp(t0[i], t1[i], kk) for i in range(3)]; tob[2] += (0.05 if corto else 0.08) * math.sin(math.pi * k)
            return _vuelo(tob, fr, th)
    (bx, by), fr = huella(lado, h[-1])
    return pie_en((bx, by), fr, 0.0, 'tobillo')
def _vuelo(tob, fr, th):
    v0 = math.hypot(LPIE, DZPIE); a = math.atan2(-DZPIE, LPIE) - math.radians(th)
    return list(tob), [tob[0] + fr[0] * v0 * math.cos(a), tob[1] + fr[1] * v0 * math.cos(a), tob[2] + v0 * math.sin(a)]
def aplanar(lado, s, res):
    """after landing, the foot goes from toe up to flat over 8 cm of hip travel"""
    h = hu[lado]
    for a, b in zip(h, h[1:]):
        ini, fin = ventana(lado, a, b)
        if fin < s < fin + 0.08:
            (bx, by), fr = huella(lado, b); th = lerp(THGOLPE, 0, s_((s - fin) / 0.08))
            nxt = [w for w in zip(h, h[1:]) if w[0] == b]
            if nxt and s >= ventana(lado, *nxt[0])[0] - 0.2: break
            return pie_en((bx, by), fr, th, 'tobillo')
    return res
filas = []
for f in range(1, 121):
    x, y = pos(f); s = s_de_f(f)
    flex = lerp(45, 6, s_((f - 10) / 16)); manos = 1 - s_((f - 12) / 12)
    rc = rumbo_camino(s); marcha = rc if rc is not None else 95
    rumbo = lerp(RUMBO0, marcha, s_((f - 20) / 12)) if f < 78 else lerp(marcha, RFIN, s_((f - 78) / 24))
    pies = {l: aplanar(l, s, pie(l, s)) for l in 'LR'}
    fr, iz = ejes(rumbo)
    dz = -0.01
    for l, sg in (('L', 1), ('R', -1)):
        hx, hy = x + sg * MED * iz[0], y + sg * MED * iz[1]; t = pies[l][0]
        dh = math.hypot(t[0] - hx, t[1] - hy)
        dz = min(dz, t[2] - (CADERA - H) + math.sqrt(max(0.0, LR * LR - dh * dh)))
    # arm swing: each arm moves opposite to the leg on its side
    dl = (pies['L'][0][0] - x) * fr[0] + (pies['L'][0][1] - y) * fr[1]; dr = (pies['R'][0][0] - x) * fr[0] + (pies['R'][0][1] - y) * fr[1]
    d = max(-1.0, min(1.0, (dl - dr) / (2 * ZS)))
    filas.append([f, x, y, rumbo, flex, math.asin(d), manos, pies['L'][0], pies['R'][0], pies['L'][1], pies['R'][1], dz])
# smooth the hip height without letting the leg overextend
dzs = [r[-1] for r in filas]
m1 = [min(dzs[max(0, i - 2):i + 3]) for i in range(len(dzs))]
m2 = [sum(m1[max(0, i - 2):i + 3]) / len(m1[max(0, i - 2):i + 3]) for i in range(len(m1))]
for r, v in zip(filas, m2): r[-1] = round(v, 4)
cl = [[r[0]] + [round(v, 4) for v in r[1:7]] + [[round(v, 4) for v in p] for p in r[7:11]] + [r[11]] for r in filas]
Pj = json.load(open('puntos.json'))
bolas = [[f'negra{i}', Pj[f'negra{i}'][:2], 'n'] for i in range(1, 6)] + [['blanca1', Pj['blanca1'][:2], 'b'], ['blanca2', Pj['blanca2'][:2], 'b']]
bolas[4][1] = [0.55, 0.873]
json.dump({'frames': 120, 'bolas': bolas, 'claves': cl, 'mano_mesa_L': [0.62, 0.90, 0.03], 'mano_mesa_R': [0.10, 0.70, 0.03],
           'substeps': 40, 'cada': 1, 'amp_paso': 18, 'pies_ik': True, 'puntas': True}, open(out, 'w'))
print(out, 'recorrido %.2f m' % SEND, 'pasos', n, 'de %.2f m' % ZS, 'cadera baja hasta %.3f m' % min(m2))
