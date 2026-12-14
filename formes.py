# -*- coding: utf-8 -*-
"""
FORMES - fabrique de meshes (numpy -> Panda3D).

Toutes les formes du jeu (decor, persos, voitures) sont construites ici a partir
de primitives arrondies : boites a bords arrondis, ellipsoides, cylindres,
capsules, cones. Chaque sommet porte sa couleur (pas de textures : style
"livre d'images" a aplats de couleurs).
"""
import math
import numpy as np
from panda3d.core import (GeomVertexFormat, GeomVertexArrayFormat, GeomVertexData, Geom, GeomTriangles,
                          GeomNode, NodePath, InternalName)

# ---------------------------------------------------------------------------
#  couleurs
# ---------------------------------------------------------------------------


_PAL_CACHE = {}
PALETTE_NUIT = True     # « sodium et petrole » : plus de lilas/violet generique dans le decor


def _nuit(r, g, b):
    """remappe les tons lilas/violets d'origine vers la palette de la nuit (bleu petrole, gris chaud),
    et les violets vifs vers un rose framboise."""
    import colorsys
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hd = h * 360.0
    if 225.0 <= hd <= 300.0:
        if s < .5:
            # neutres lilas -> gris-bleu petrole un peu desature
            k = (hd - 225.0) / 75.0
            hd = 203.0 + 8.0 * k
            s = s * .55
            l = l * 1.0
        else:
            hd = 338.0          # violets vifs -> framboise
        r, g, b = colorsys.hls_to_rgb(hd / 360.0, l, s)
    return (r, g, b)


def rgb(c):
    """'#rrggbb' ou (r, g, b[, a]) -> tuple de 3 floats."""
    if isinstance(c, str):
        v = _PAL_CACHE.get(c)
        if v is None:
            h = c.lstrip('#')
            v = (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)
            if PALETTE_NUIT:
                v = _nuit(*v)
            _PAL_CACHE[c] = v
        return v
    return (float(c[0]), float(c[1]), float(c[2]))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def dark(c, f):
    c = rgb(c)
    return (c[0] * f, c[1] * f, c[2] * f)


# ---------------------------------------------------------------------------
#  rotations (repere y-up, z vers l'avant)
# ---------------------------------------------------------------------------


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def rot(x=0.0, y=0.0, z=0.0):
    """rotation composee : d'abord z, puis x, puis y (comme un objet qu'on incline puis qu'on tourne)."""
    return rot_y(y) @ rot_x(x) @ rot_z(z)


# ---------------------------------------------------------------------------
#  gabarits mis en cache
# ---------------------------------------------------------------------------
_CACHE = {}


def _sphere_tpl(seg, rings):
    key = ('sph', seg, rings)
    if key not in _CACHE:
        th = np.linspace(0, math.pi, rings + 1)
        ph = np.linspace(0, 2 * math.pi, seg + 1)
        T, P = np.meshgrid(th, ph, indexing='ij')
        D = np.stack([np.sin(T) * np.cos(P), np.cos(T), np.sin(T) * np.sin(P)], -1)
        a = D[:-1, :-1]
        b = D[1:, :-1]
        c = D[1:, 1:]
        d = D[:-1, 1:]
        tri = np.stack([a, b, c, a, c, d], 2).reshape(-1, 3)
        _CACHE[key] = tri
    return _CACHE[key]


def _cyl_tpl(seg, top, bottom):
    key = ('cyl', seg, top, bottom)
    if key not in _CACHE:
        ang = np.linspace(0, 2 * math.pi, seg + 1)
        ring = np.stack([np.cos(ang), np.zeros_like(ang), np.sin(ang)], -1)
        verts, norms, ups = [], [], []          # ups = 0 bas, 1 haut (pour rayon variable)
        for j in range(seg):
            p0, p1 = ring[j], ring[j + 1]
            quad = [(p0, 0), (p1, 0), (p1, 1), (p0, 0), (p1, 1), (p0, 1)]
            for p, u in quad:
                verts.append(p)
                norms.append(p)
                ups.append(u)
            if top:
                for p in (np.zeros(3), p1, p0):
                    verts.append(p)
                    norms.append(np.array([0, 1.0, 0]))
                    ups.append(2 if not p.any() else 1)
            if bottom:
                for p in (np.zeros(3), p0, p1):
                    verts.append(p)
                    norms.append(np.array([0, -1.0, 0]))
                    ups.append(-1 if not p.any() else 0)
        _CACHE[key] = (np.array(verts), np.array(norms), np.array(ups))
    return _CACHE[key]


def _rbox_axis(h, r, m):
    """coordonnees d'une arete de boite arrondie (bandes arrondies aux extremites)."""
    inner = max(h - r, 0.0)
    band = [inner + r * math.tan(math.pi / 4 * k / m) for k in range(1, m + 1)]
    pts = [-b for b in reversed(band)] + ([-inner, inner] if inner > 1e-6 else [0.0]) + band
    return np.array(pts)


# ---------------------------------------------------------------------------
#  le constructeur
# ---------------------------------------------------------------------------
class MB:
    """Mesh Builder : on empile des primitives, puis .node() fabrique le NodePath."""

    def __init__(self, ao=False):
        self.V, self.N, self.C = [], [], []
        self.ao = ao

    # -- coeur
    def add(self, v, n, col, M=None, t=(0.0, 0.0, 0.0), alpha=1.0):
        v = np.asarray(v, dtype=np.float64)
        n = np.asarray(n, dtype=np.float64)
        if M is not None:
            v = v @ M.T
            n = n @ M.T
        v = v + np.asarray(t, dtype=np.float64)
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        n = n / np.maximum(ln, 1e-9)
        c = np.empty((len(v), 4))
        if isinstance(col, np.ndarray) and col.ndim == 2:
            c[:, :3] = col
        else:
            c[:, :3] = rgb(col)
        c[:, 3] = alpha
        self.V.append(v)
        self.N.append(n)
        self.C.append(c)
        return self

    def merge(self, other, M=None, t=(0, 0, 0)):
        for v, n, c in zip(other.V, other.N, other.C):
            vv = v @ M.T if M is not None else v
            nn = n @ M.T if M is not None else n
            self.V.append(vv + np.asarray(t))
            self.N.append(nn)
            self.C.append(c.copy())
        return self

    # -- primitives
    def box(self, c, s, col, M=None):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        V, N = [], []
        for axis in range(3):
            for sg in (-1, 1):
                nrm = [0.0, 0.0, 0.0]
                nrm[axis] = sg
                u, w = (axis + 1) % 3, (axis + 2) % 3
                pts = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0.0, 0.0, 0.0]
                    p[axis] = sg
                    p[u] = a
                    p[w] = b
                    pts.append((p[0] * hx, p[1] * hy, p[2] * hz))
                for k in (0, 1, 2, 0, 2, 3):
                    V.append(pts[k])
                    N.append(nrm)
        return self.add(V, N, col, M, c)

    def rbox(self, c, s, r, col, M=None, m=1):
        """boite aux bords arrondis (rayon r)."""
        h = (s[0] / 2, s[1] / 2, s[2] / 2)
        r = min(r, h[0], h[1], h[2])
        if r < 1e-4:
            return self.box(c, s, col, M)
        inner = np.array([max(h[0] - r, 0), max(h[1] - r, 0), max(h[2] - r, 0)])
        axes = [_rbox_axis(h[i], r, m) for i in range(3)]
        V, N = [], []
        for axis in range(3):
            u, w = (axis + 1) % 3, (axis + 2) % 3
            for sg in (-1, 1):
                A, B = np.meshgrid(axes[u], axes[w], indexing='ij')
                Q = np.zeros(A.shape + (3,))
                Q[..., axis] = sg * h[axis]
                Q[..., u] = A
                Q[..., w] = B
                I = np.clip(Q, -inner, inner)
                D = Q - I
                D = D / np.maximum(np.linalg.norm(D, axis=-1, keepdims=True), 1e-9)
                P = I + D * r
                a, b, cc, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
                na, nb, nc, nd = D[:-1, :-1], D[1:, :-1], D[1:, 1:], D[:-1, 1:]
                V.append(np.stack([a, b, cc, a, cc, d], 2).reshape(-1, 3))
                N.append(np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3))
        return self.add(np.concatenate(V), np.concatenate(N), col, M, c)

    def ell(self, c, radii, col, M=None, seg=12, rings=8):
        """ellipsoide (ou sphere si radii est un nombre)."""
        if not isinstance(radii, (tuple, list, np.ndarray)):
            radii = (radii, radii, radii)
        R = np.array(radii, dtype=np.float64)
        D = _sphere_tpl(seg, rings)
        return self.add(D * R, D / R, col, M, c)

    def cyl(self, c, r, h, col, M=None, seg=12, top=True, bottom=False, r2=None):
        """cylindre (ou tronc de cone si r2) pose sur sa base c, le long de +y local."""
        r2 = r if r2 is None else r2
        V, N, U = _cyl_tpl(seg, top, bottom)
        rad = np.where(U >= 1, r2, r)[:, None]
        rad = np.where((U == 2)[:, None] | (U == -1)[:, None], 0.0, rad)
        y = np.where(U >= 1, h, 0.0)
        v = V * rad
        v[:, 1] = y
        n = N.copy()
        if r2 != r:
            side = np.abs(N[:, 1]) < .5
            n[side, 1] = (r - r2) / max(h, 1e-6)
        return self.add(v, n, col, M, c)

    def cone(self, c, r, h, col, M=None, seg=12):
        return self.cyl(c, r, h, col, M, seg, top=False, bottom=True, r2=0.0001)

    def capsule(self, a, b, r, col, seg=10, rings=6):
        """capsule entre deux points."""
        a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
        d = b - a
        L = float(np.linalg.norm(d))
        up = d / L if L > 1e-6 else np.array([0, 1.0, 0])
        ref = np.array([0, 0, 1.0]) if abs(up[2]) < .9 else np.array([1.0, 0, 0])
        rt = np.cross(up, ref)
        rt /= np.linalg.norm(rt)
        fw = np.cross(rt, up)
        M = np.stack([rt, up, fw], 1)
        D = _sphere_tpl(seg, rings)
        v = D * r
        v[:, 1] = np.where(D[:, 1] > 0, v[:, 1] + L, v[:, 1])
        return self.add(v, D, col, M, a)

    def ground(self, x0, x1, z0, z1, col, y=0.0):
        V = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z0), (x1, y, z1), (x0, y, z1)]
        return self.add(V, [(0, 1, 0)] * 6, col)

    def disc(self, c, r, col, seg=20, M=None, r_in=0.0):
        ang = np.linspace(0, 2 * math.pi, seg + 1)
        V, N = [], []
        for j in range(seg):
            a0, a1 = ang[j], ang[j + 1]
            o0 = (math.cos(a0) * r, 0, math.sin(a0) * r)
            o1 = (math.cos(a1) * r, 0, math.sin(a1) * r)
            if r_in > 0:
                i0 = (math.cos(a0) * r_in, 0, math.sin(a0) * r_in)
                i1 = (math.cos(a1) * r_in, 0, math.sin(a1) * r_in)
                V += [i0, o1, o0, i0, i1, o1]
                N += [(0, 1, 0)] * 6
            else:
                V += [(0, 0, 0), o1, o0]
                N += [(0, 1, 0)] * 3
        return self.add(V, N, col, M, c)

    def torus(self, c, R, r, col, M=None, seg=16, sides=6):
        u = np.linspace(0, 2 * math.pi, seg + 1)
        w = np.linspace(0, 2 * math.pi, sides + 1)
        U, W = np.meshgrid(u, w, indexing='ij')
        ctr = np.stack([np.cos(U) * R, np.zeros_like(U), np.sin(U) * R], -1)
        nrm = np.stack([np.cos(U) * np.cos(W), np.sin(W), np.sin(U) * np.cos(W)], -1)
        P = ctr + nrm * r
        a, b, cc, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
        na, nb, nc, nd = nrm[:-1, :-1], nrm[1:, :-1], nrm[1:, 1:], nrm[:-1, 1:]
        V = np.stack([a, b, cc, a, cc, d], 2).reshape(-1, 3)
        N = np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3)
        return self.add(V, N, col, M, c)

    # -- sortie
    def count(self):
        return sum(len(v) for v in self.V)

    def arrays(self):
        V = np.concatenate(self.V).astype(np.float32)
        N = np.concatenate(self.N).astype(np.float32)
        C = np.concatenate(self.C).astype(np.float32)
        if self.ao:
            # "occlusion" bon marche : le bas des murs est plus sombre
            side = np.abs(N[:, 1]) < .6
            y = np.clip(V[:, 1] / 1.6, 0, 1)
            f = .68 + .32 * np.sqrt(y)
            C[side, :3] *= f[side, None]
        return V, N, C

    def node(self, name='mesh'):
        if not self.V:
            return NodePath(name)
        V, N, C = self.arrays()
        return make_node(V, N, C, name)


_FMT = None


def _fmt():
    global _FMT
    if _FMT is None:
        a = GeomVertexArrayFormat()
        a.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        a.add_column(InternalName.get_normal(), 3, Geom.NT_float32, Geom.C_normal)
        a.add_column(InternalName.get_color(), 4, Geom.NT_float32, Geom.C_color)
        _FMT = GeomVertexFormat.register_format(GeomVertexFormat(a))
    return _FMT


FLIP = True      # sens d'enroulement des triangles (verifie au demarrage)


def make_node(V, N, C, name='mesh'):
    n = len(V)
    # remet tous les triangles dans le bon sens (face avant = cote de la normale)
    T = V.reshape(-1, 3, 3)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nn = N.reshape(-1, 3, 3).sum(1)
    bad = (fn * nn).sum(1) < 0
    if FLIP:
        bad = ~bad
    if bad.any():
        idx = np.arange(n).reshape(-1, 3)
        idx[bad] = idx[bad][:, [0, 2, 1]]
        idx = idx.reshape(-1)
        V, N, C = V[idx], N[idx], C[idx]
    data = np.ascontiguousarray(np.concatenate([V, N, C], 1).astype(np.float32))
    # V30b (optimisation) : les sommets identiques sont fusionnés, on dessine avec des indices (~4 à 6 fois moins
    # de sommets à transformer et à garder en mémoire pour tout le décor et les objets)
    d = data + np.float32(0.0)
    D64 = d.astype(np.float64)
    r = np.random.RandomState(12345)
    cle = D64 @ r.rand(d.shape[1]) + 1j * (D64 @ r.rand(d.shape[1]))
    _, premier, inverse = np.unique(cle, return_index=True, return_inverse=True)
    data = np.ascontiguousarray(d[premier])
    idx = inverse.astype(np.uint32).ravel()
    vdata = GeomVertexData(name, _fmt(), Geom.UH_static)
    vdata.unclean_set_num_rows(len(data))
    mv = memoryview(vdata.modify_array(0)).cast('B')
    mv[:] = data.tobytes()
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(Geom.NT_uint32)
    ia = prim.modify_vertices()
    ia.unclean_set_num_rows(len(idx))
    memoryview(ia).cast('B')[:] = idx.tobytes()
    geom = Geom(vdata)
    geom.add_primitive(prim)
    gn = GeomNode(name)
    gn.add_geom(geom)
    return NodePath(gn)
