"""Modélise les composants de PillarLed en volume et les monte dans un module ouvert, dans la scène « Scene ».

Ajoute les collections « 5. … », « 6. … » et « 7. … ». Ne touche à aucune autre pièce.
Repère d'un module : x à droite, y en haut, z vers le dos ; z = 0 sur l'arrière de la coque. Millimètres.
Cotes : fiches des pièces quand elles existent, sinon dimensions courantes (voir NOTE sur chaque objet).
"""
import bpy, bmesh, math, os, struct
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ns = {'__name__': 'x', '__file__': __file__, 'SEULEMENT': ()}
exec(compile(open(os.path.join(RACINE, 'blender', 'construire_circuits.py'), encoding='utf8').read(), 'c', 'exec'), _ns)
SCENE = bpy.data.scenes['Scene']
LIEU = V((1500, 0, 86))
W = lambda x=0, y=0, z=0: Matrix.Translation(LIEU + V((x, z, y))) @ Matrix.Rotation(math.pi / 2, 4, 'X')
TEINTES = {'pcb_vert': ('#12613b', .4, 0), 'pcb_bleu': ('#174a9c', .4, 0), 'pcb_noir': ('#15181c', .4, 0), 'puce': ('#17181b', .5, 0),
           'metal': ('#c9ccd1', .28, 1), 'or': ('#d8a531', .3, 1), 'plastique noir': ('#1d1f23', .5, 0), 'gris clair': ('#c9ced4', .45, 0),
           'orange': ('#ea6a12', .4, 0), 'ptc': ('#e0a21b', .5, 0), 'alu bleu': ('#1f3f86', .35, 0), 'bande': ('#d9dde6', .5, 0),
           'ferrite': ('#3a3d42', .6, 0), 'beige': ('#d9b98a', .6, 0), 'bague1': ('#6b3a1a', .6, 0), 'bague2': ('#c62020', .6, 0),
           'laiton': ('#c7a04a', .35, 1), 'gaine 24': ('#cf1a1a', .45, 0), 'gaine GND': ('#141518', .45, 0), 'gaine D': ('#1c6be0', .45, 0),
           'gaine 5V': ('#f08a00', .45, 0), 'gaine 3V3': ('#8e24aa', .45, 0), 'imprime': ('#cfc3ab', .6, 0), 'coque': ('#d9d2c4', .6, 0),
           'verre': ('#cfe3ea', .1, 0), 'blanc': ('#f2f3f4', .5, 0)}


def mat(n):
    m = bpy.data.materials.get('Composant ' + n)
    if not m:
        hexa, ru, me = TEINTES[n]
        m = bpy.data.materials.new('Composant ' + n)
        if not m.node_tree: m.use_nodes = True
        c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        for k, v in (('Base Color', c), ('Roughness', ru), ('Metallic', me)): b.inputs[k].default_value = v
        m.diffuse_color = c
    return m


def dossier(nom):
    c = bpy.data.collections.get(nom)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o)
    else:
        c = bpy.data.collections.new(nom); (bpy.data.collections.get('PillarLed') or SCENE.collection).children.link(c)
    return c


class Piece:
    """Un composant : plusieurs volumes, une seule pièce, une matière par volume."""
    def __init__(self, nom, note=''):
        self.nom, self.note, self.bm, self.mats = nom, note, bmesh.new(), []
        self.fait = self.bm.faces.layers.int.new('fait')

    def _fin(self, v0, m):
        if m not in self.mats: self.mats.append(m)
        k = self.mats.index(m)
        for f in self.bm.faces:
            if not f[self.fait]: f.material_index = k; f[self.fait] = 1
        return self

    def boite(self, x, y, z, lx, ly, lz, m, b=.25):
        """Boîte centrée en x, y et posée à la hauteur z."""
        n = bmesh.ops.create_cube(self.bm, size=1)['verts']
        for v in n: v.co = (x + v.co.x * lx, y + v.co.y * ly, z + (v.co.z + .5) * lz)
        b = min(b, min(lx, ly, lz) / 3)
        if b > .02: bmesh.ops.bevel(self.bm, geom=list({e for v in n for e in v.link_edges}), offset=b, segments=2, affect='EDGES')
        return self._fin(0, m)

    def cyl(self, a, b, r, m, r2=None, n=28):
        a, b = V(a), V(b); d = b - a
        M = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(self.bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length, matrix=M)
        return self._fin(0, m)

    def tube(self, r, m, *pts):
        for a, b in zip(pts, pts[1:]): self.cyl(a, b, r, m, n=10)
        for p in pts[1:-1]: bmesh.ops.create_uvsphere(self.bm, u_segments=10, v_segments=6, radius=r, matrix=Matrix.Translation(p))
        return self._fin(0, m)

    def maille(self):
        me = bpy.data.meshes.new(self.nom)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:]); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(mat(m))
        for p in me.polygons: p.use_smooth = len(p.vertices) == 4 and p.area < 6
        me['note'] = self.note
        return me


# ------------------------------------------------------------------ les composants
def convertisseur():
    p = Piece('Convertisseur 24 V vers 5 V', 'Waveshare, 33 x 16 mm. Hauteur et place des puces : supposées.')
    p.boite(0, 0, 0, 33, 16, 1.6, 'pcb_bleu')
    p.boite(-1, 0, 1.6, 8.5, 8.5, 4.6, 'ferrite', .6).boite(-1, 0, 6.2, 6, 6, .15, 'gris clair')
    p.boite(-8.6, 1, 1.6, 4, 5, 1.5, 'puce')
    for y in (-2.4, -1.1, .2, 1.5, 2.8): p.boite(-11, y, 1.6, 1, .5, .4, 'metal', 0).boite(-6.2, y, 1.6, 1, .5, .4, 'metal', 0)
    for x, y in ((6.5, 4), (6.5, -4), (10, 4), (10, -4), (-8, -5.6), (-3, 6.4)):
        p.boite(x, y, 1.6, 2.2, 3, 1.7, 'beige').boite(x, y + 1.35, 1.6, 2.3, .5, 1.75, 'metal', 0).boite(x, y - 1.35, 1.6, 2.3, .5, 1.75, 'metal', 0)
    for x in (-15, 15):
        for y in (-5, 5): p.cyl((x, y, 1.55), (x, y, 1.85), 1.3, 'or').cyl((x, y, 1.8), (x, y, 2.4), 1, 'metal', .5)
    return p.maille()


def esp32c3():
    p = Piece('ESP32-C3 SuperMini', '22,5 x 18 mm, brochage courant de cette carte.')
    p.boite(0, 0, 0, 22.5, 18, 1.2, 'pcb_noir')
    p.boite(-8.2, 0, 1.2, 7.4, 8.9, 3.2, 'metal', 1).boite(-11.75, 0, 2.1, .5, 6.6, 1.4, 'plastique noir', .2)
    p.boite(1, 0, 1.2, 5, 5, .9, 'puce').boite(9.4, 0, 1.2, 2.4, 6.8, 1.1, 'blanc')
    for y in (-4.6, 4.6): p.boite(-1.5, y, 1.2, 3, 2.4, 1.2, 'metal').cyl((-1.5, y, 2.4), (-1.5, y, 2.8), .7, 'plastique noir')
    for x, y in ((5, 3), (5, -3), (5, 0), (-3.4, 1.6), (-3.4, -1.6)): p.boite(x, y, 1.2, 1, .6, .5, 'beige', 0)
    for i in range(8):
        for y in (-7.6, 7.6): p.cyl((-8.89 + 2.54 * i, y, 1.15), (-8.89 + 2.54 * i, y, 1.4), .95, 'or').cyl((-8.89 + 2.54 * i, y, 1.4), (-8.89 + 2.54 * i, y, 2), .65, 'metal', .35)
    return p.maille()


def borne():
    p = Piece('Borne à levier, 5 fils', 'Type Wago 221-415 : 30 x 18,6 x 8,3 mm. Entrées vers la gauche.')
    p.boite(0, 0, 0, 18.6, 30, 6.6, 'gris clair', .6)
    for i in range(5):
        y = 11.2 - 5.6 * i
        p.boite(1.6, y, 6.4, 14.6, 4.6, 1.8, 'orange', .5).boite(-7.6, y, 6.4, 3, 4.6, 1, 'gris clair')
        p.cyl((-9.45, y, 3.5), (-9, y, 3.5), 1.9, 'plastique noir').boite(1, y, .4, 14, .5, .1, 'metal', 0)
    return p.maille()


def ptc():
    p = Piece('PTC 0,9 A', 'RXEF090 : disque de 11 mm environ, pattes à 5,1 mm.')
    p.cyl((0, 6.5, .3), (0, 6.5, 3.3), 5.5, 'ptc').boite(0, 1.6, .7, 7.6, 3, 2.2, 'ptc', .9)
    for x in (-2.55, 2.55): p.tube(.4, 'metal', (x, 1, 2), (x, -2.5, 2))
    return p.maille()


def thermique():
    p = Piece('Coupure thermique 60 °C', 'KSD9700 : 20 x 7,5 x 4 mm. Boîtier métal, à isoler.')
    p.boite(0, 0, 0, 7.5, 20, 4, 'metal', .5).boite(0, 9.6, .5, 6.4, 1.2, 3, 'plastique noir').boite(0, -9.6, .5, 6.4, 1.2, 3, 'plastique noir')
    return p.maille()


def condensateur(nom, r, l, note):
    p = Piece(nom, note)
    p.cyl((0, -l / 2, r), (0, l / 2 - 1.6, r), r, 'alu bleu').cyl((0, l / 2 - 1.6, r), (0, l / 2 - 1.2, r), r - .45, 'alu bleu').cyl((0, l / 2 - 1.2, r), (0, l / 2, r), r, 'alu bleu')
    p.cyl((0, -l / 2 - .1, r), (0, -l / 2, r), r - .7, 'metal').boite(0, -1, 2 * r - .12, 2.4, l - 3.4, .22, 'bande', 0)
    return p.maille()


def tvs(nom, note):
    p = Piece(nom, note)
    p.cyl((0, -4.75, 2.65), (0, 4.75, 2.65), 2.65, 'plastique noir').cyl((0, 2.6, 2.65), (0, 3.7, 2.65), 2.69, 'bande')
    return p.maille()


def resistance(nom, bagues=('bague1', 'puce', 'bague2')):
    p = Piece(nom, '1/4 W, corps de 6,3 mm.')
    p.cyl((-2, 0, 0), (2, 0, 0), .95, 'beige')
    for s in (-1, 1): p.cyl((s * 1.9, 0, 0), (s * 3.15, 0, 0), 1.15, 'beige').tube(.28, 'metal', (s * 3.1, 0, 0), (s * 4.5, 0, 0))
    for x, m in ((-2.5, bagues[0]), (-1, bagues[1]), (0, bagues[2]), (2.5, 'laiton')): p.cyl((x - .3, 0, 0), (x + .3, 0, 0), 1.17 if abs(x) > 2 else .98, m)
    return p.maille()


def carte_contact(broches, appui=1.0):
    p = Piece('Carte à broches à ressort' if broches else 'Carte à plots',
              'Mill-Max 825-22-005-10-001101 sur plaque 13 x 7,6 x 1,6 mm.' if broches else 'Circuit 13 x 7,6 x 1,6 mm, cinq plots de 1,8 x 5 mm.')
    p.boite(0, 0, -1.6, 13, 7.6, 1.6 if broches else 1.5, 'pcb_vert', .1)
    if broches: p.boite(0, 0, 1.1, 12.7, 2.54, 2.81, 'plastique noir')
    for k in range(-2, 3):
        x = k * 2.54
        if broches:
            p.cyl((x, 0, -.05), (x, 0, 4.7), .75, 'or').cyl((x, 0, 4.7), (x, 0, 7.67 - appui - .4), .535, 'or').cyl((x, 0, 7.67 - appui - .4), (x, 0, 7.67 - appui), .535, 'or', .3)
            p.cyl((x, 0, -2.92), (x, 0, -1.6), .32, 'metal').cyl((x, 0, -2.2), (x, 0, -1.6), .4, 'metal', .85)
        else: p.boite(x, 0, -.1, 1.8, 5, .1, 'or', 0).cyl((x, 0, -2), (x, 0, -1.6), .4, 'metal', .85)
    return p.maille()


def jack():
    p = Piece('Prise 24 V, 5,5 x 2,1 mm', 'Cotes de modele-3d/attache-loquet/jack.part.txt.')
    bm = p.bm
    for r0, r1, z0, z1, m in ((2.8, 7, 0, 2, 'metal'), (2.8, 5.5, -16, 0, 'plastique noir')):
        n = 40
        A = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]
        for j in range(4):
            for i in range(n): bm.faces.new((A[j][i], A[j][(i + 1) % n], A[(j + 1) % 4][(i + 1) % n], A[(j + 1) % 4][i]))
        p._fin(0, m)
    p.cyl((0, 0, -4.6), (0, 0, -3), 7.6, 'metal', n=6).cyl((0, 0, -16.5), (0, 0, -15), 5.2, 'plastique noir').cyl((0, 0, -15), (0, 0, -1), 1.05, 'metal')
    return p.boite(0, 0, -21, 2.6, .5, 4.7, 'metal', .1).boite(4, 0, -21, .5, 2.6, 4.7, 'metal', .1).maille()


def porte_fusible():
    p = Piece('Porte-fusible 5 x 20 mm', 'Cotes de modele-3d/attache-loquet/porte_fusible.part.txt.')
    p.cyl((0, 0, 0), (0, 0, 3), 7.5, 'plastique noir').boite(0, 0, 2.95, 9, 1.4, .12, 'gris clair', 0).cyl((0, 0, -32), (0, 0, 0), 6.15, 'plastique noir')
    p.cyl((0, 0, -4.8), (0, 0, -3.1), 8.2, 'gris clair', n=6)
    return p.boite(-7.6, 0, -20, 3.4, 2.6, .5, 'metal', .1).boite(-7.6, 0, -29, 3.4, 2.6, .5, 'metal', .1).maille()


def fusible():
    p = Piece('Fusible en verre 5 x 20 mm', '2 A pour deux modules, 3 A pour trois ou quatre.')
    p.cyl((-10, 0, 2.6), (-5, 0, 2.6), 2.6, 'metal').cyl((5, 0, 2.6), (10, 0, 2.6), 2.6, 'metal').cyl((-5, 0, 2.6), (5, 0, 2.6), 2.35, 'verre')
    return p.maille()


def esp32():
    p = Piece('Carte ESP32 du boîtier maître', 'WROOM-32, 51,5 x 28,3 mm. Sans barrette dessous. Choix des broches indicatif.')
    p.boite(0, 0, 0, 51.5, 28.3, 1.6, 'pcb_noir').boite(12.6, 0, 1.6, 17.6, 16, 3, 'metal', .4).boite(23.2, 0, 1.6, 4.6, 18, .8, 'pcb_noir')
    p.boite(-23.2, 0, 1.6, 5.6, 7.6, 2.6, 'metal', .5).boite(-9, 0, 1.6, 5, 5, .9, 'puce').boite(-15.5, 4, 1.6, 6.5, 3.5, 1.7, 'puce')
    for y in (-9, 9): p.boite(-22, y, 1.6, 4, 3, 1.6, 'metal').cyl((-22, y, 3.2), (-22, y, 3.7), .8, 'plastique noir')
    for i in range(19):
        for y in (-12.7, 12.7): p.cyl((-22.86 + 2.54 * i, y, 1.55), (-22.86 + 2.54 * i, y, 1.8), .85, 'or').cyl((-22.86 + 2.54 * i, y, 1.8), (-22.86 + 2.54 * i, y, 2.3), .5, 'metal', .3)
    return p.maille()


def micro():
    p = Piece('Micro INMP441', 'Carte ronde de 14 mm.')
    p.cyl((0, 0, 0), (0, 0, 1.2), 7, 'pcb_bleu').boite(0, 0, 1.2, 4.7, 3.8, 1, 'metal', .15).cyl((0, 1.1, 2.2), (0, 1.1, 2.25), .4, 'puce')
    for i in (-1, 0, 1):
        for y in (-5, 5): p.cyl((i * 2.54, y, 1.15), (i * 2.54, y, 1.4), .8, 'or')
    return p.maille()


def alimentation():
    p = Piece('Alimentation 24 V, 2,5 A', 'Bloc de 110 x 50 x 32 mm : taille courante, à vérifier.')
    p.boite(0, 0, 0, 110, 50, 32, 'plastique noir', 3).boite(0, 0, 31.95, 70, 32, .15, 'gris clair', 0)
    p.tube(3, 'plastique noir', (-55, 0, 16), (-66, 0, 16)).tube(2.5, 'plastique noir', (55, 0, 16), (64, 0, 16))
    return p.maille()


# ------------------------------------------------------------------ montage
class Atelier(_ns['Circuit']):
    """Fils et pièces d'un ensemble. Le contrôle des liaisons vient de construire_circuits.py."""
    def __init__(self, nom, M):
        self.nom, self.seg, self.interne, self.M, self.col = nom, [], [], M, dossier(nom)
        self.corps, self.imprimes, self.fils = [], [], []

    def met(self, me, M=Matrix(), sorte='corps', nom=None):
        o = bpy.data.objects.new(nom or me.name, me); o.matrix_world = self.M @ M
        if 'note' in me: o['note'] = me['note']
        self.col.objects.link(o)
        l = getattr(self, sorte, None)
        if l is not None:
            l.append((o.name, self.arbre(me, M), me, M))
        return o

    @staticmethod
    def arbre(me, M, d=(0, 0, 0)):
        return BVHTree.FromPolygons([M @ v.co + V(d) for v in me.vertices], [p.vertices[:] for p in me.polygons])

    def fil(self, net, *pts, r=.95, nu=False):
        """Fil gainé (ou patte nue), avec des coudes arrondis."""
        p = [V(q) for q in pts]
        self.seg += [(net, a, b, r) for a, b in zip(p, p[1:])]
        self.fils.append((net, p, r))
        q = [p[0]]
        for a, b, c in zip(p, p[1:], p[2:]):
            u, v = a - b, c - b
            t = min(1.6 * r + .4, u.length * .48, v.length * .48)
            a1, c1 = b + u.normalized() * t, b + v.normalized() * t
            q += [a1.lerp(b, s).lerp(b.lerp(c1, s), s) for s in (0, .25, .5, .75, 1)]
        q.append(p[-1])
        d = bpy.data.curves.new(f'Fil {net}', 'CURVE'); d.dimensions, d.bevel_depth, d.bevel_resolution, d.use_fill_caps = '3D', r, 3, True
        s = d.splines.new('POLY'); s.points.add(len(q) - 1); s.use_smooth = True
        for a, b in zip(s.points, q): a.co = (*b, 1)
        k = next(k for k in ('24', '5V', 'GND', '3V3', 'D') if net.startswith(k))
        d.materials.append(mat('metal' if nu else 'gaine ' + k))
        o = bpy.data.objects.new(f'Fil {net}', d); o.matrix_world = self.M; self.col.objects.link(o)

    def collisions(self):
        l, touche = self.corps + self.imprimes, []
        for i, (a, ta, ma, Ma) in enumerate(l):
            for b, tb, _, _ in l[i + 1:]:
                # Deux faces posées l'une contre l'autre se séparent en bougeant de 0,03 mm : ce n'est pas une collision.
                if ta.overlap(tb) and all(self.arbre(ma, Ma, [e * (j == k) for j in range(3)]).overlap(tb) for k in range(3) for e in (.03, -.03)): touche.append((a, b))
        for net, p, r in self.fils:
            for nom, t, _, _ in l:
                pire = None
                for a, b in zip(p, p[1:]):
                    n = max(1, int((b - a).length / .4))
                    for i in range(n + 1):
                        q = a.lerp(b, i / n)
                        if min((q - p[0]).length, (q - p[-1]).length) < 2.2: continue
                        h = t.find_nearest(q, r)
                        if h[0] and (pire is None or h[3] < pire[0]): pire = (round(h[3], 2), [round(x, 1) for x in q])
                if pire and pire[0] < r - .06: touche.append((f'fil {net}', nom, *pire))
        return touche


def stl(chemin, pose):
    b = open(os.path.join(RACINE, 'stl', *chemin.split('/')), 'rb').read(); bm = bmesh.new()
    for i in range(struct.unpack('<I', b[80:84])[0]):
        bm.faces.new([bm.verts.new(pose(*struct.unpack_from('<3f', b, 96 + 50 * i + 12 * k))) for k in range(3)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3)
    return bm


def en_maille(bm, nom, teinte):
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts[:], edges=bm.edges[:])
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); me.materials.append(mat(teinte)); return me


def creuse(me, boites, note):
    """Retire des boîtes (x, y, z du dessous, tailles) d'une pièce imprimée."""
    o = bpy.data.objects.new('tmp', me); SCENE.collection.objects.link(o); outils = []
    for q in boites:
        p = Piece('outil'); p.boite(*q, 'imprime', 0)
        c = bpy.data.objects.new('outil', p.maille()); SCENE.collection.objects.link(c); outils.append(c)
        m = o.modifiers.new('encoche', 'BOOLEAN'); m.object, m.operation, m.solver = c, 'DIFFERENCE', 'EXACT'
    v = SCENE.view_layers[0]; v.update(); dg = v.depsgraph
    r = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); nom = me.name
    for x in outils + [o]: bpy.data.objects.remove(x)
    bpy.data.meshes.remove(me); r.name = nom; r['note'] = note
    return r


def cadre_encoche():
    """Le cadre du dépôt, avec des passages pour les fils et les soudures. Ces découpes ne sont pas dans le STL."""
    me = en_maille(stl('fixation-murale/cadre_arriere.stl', lambda x, y, z: (x, -y, 14 - z)), 'Cadre arrière avec encoches', 'imprime')
    return creuse(me, [(-2.5, 37, -1, 11, 5, 5.4), (-2.5, -45, -1, 11, 5, 5.4),            # fils à travers les nervures
                       (0, 75.4, 4.6, 12.4, 5.4, 5.2), (0, -70.2, 4.6, 12.4, 4.05, 5.2),    # soudures, haut et bas
                       (75.4, 0, .5, 5.4, 5.2, 12.4), (-70.2, 0, .5, 4.05, 5.2, 12.4)],     # soudures, droite et gauche
                  'Découpes proposées : deux encoches de 11 x 4,4 mm et quatre fentes élargies à 12,4 mm. Pas encore dans le fichier à imprimer.')


repere = _ns['repere']
P = {}


def contacts(a, voie_data):
    """Quatre cartes de contact. Les deux pattes +24 V et les deux pattes de masse sont pontées derrière la carte."""
    for s, (ux, uy) in {'h': (0, 1), 'b': (0, -1), 'g': (-1, 0), 'd': (1, 0)}.items():
        br = s in 'bg'
        z = 7.2 if uy else 6.7
        c = 73.83 if br else 79.7
        M = repere((ux * c, uy * c, z), (1, 0, 0) if uy else (0, 0, -1), (ux, uy, 0))
        a.met(P['broches' if br else 'plots'], M, nom=('Broches ' if br else 'Plots ') + {'h': 'haut', 'b': 'bas', 'g': 'gauche', 'd': 'droite'}[s])
        e, i = (70.91, 68.2) if br else (77.7, 71.5 if uy else 72.5)
        for k, n in enumerate(('24', 'GND', voie_data[s], 'GND', '24')):
            t = (k - 2) * 2.54
            q = (lambda d: (t, uy * d, z)) if uy else (lambda d: (ux * d, 0, z - t))
            a.fil(n, q(e), q(i), r=.32, nu=True)
        for n, t, d in (('24', 5.08, 2.4), ('GND', 2.54, -2.4)):
            if uy: a.fil(n, (-t, uy * i, z), (-t, uy * i, z + d), (t, uy * i, z + d), (t, uy * i, z), r=.32, nu=True)
            else: a.fil(n, (ux * i, 0, z + t), (ux * i, d, z + t), (ux * i, d, z - t), (ux * i, 0, z - t), r=.32, nu=True)


def module():
    a = Atelier("5. Électronique dans le module", W())
    T = lambda x, y, z=0, r=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(r), 4, 'Z')
    a.met(P['cadre'], sorte='imprimes')
    dos = en_maille(stl('fixation-murale/dos.stl', lambda x, y, z: (x, -y, 26.1 - z)), 'Dos (contrôle)', 'imprime')   # contrôlé, pas montré
    a.imprimes.append(('Dos du module', a.arbre(dos, Matrix()), dos, Matrix()))
    p = Piece('Coque simplifiée', "Volume simplifié : la vraie coque reste à dessiner."); p.boite(0, 0, -9.9, 160.2, 160.2, 9.85, 'coque', 0); a.met(p.maille(), sorte='rien')
    led = bpy.data.objects.get('Panneau LED 16 x 16')
    if led:
        o = bpy.data.objects.new('Panneau LED', led.data); o.matrix_world = Matrix.Translation(LIEU + V((0, 11.3, 0))) @ Matrix.Rotation(math.pi, 4, 'Z'); a.col.objects.link(o)
    contacts(a, {'h': 'D haut', 'b': 'D bas', 'g': 'D gauche', 'd': 'D droite'})
    # Bornes à levier : quatre côtés + la dérivation du module
    yp, ym = [10 + 11.2 - 5.6 * i for i in range(5)], [-21.5 + 11.2 - 5.6 * i for i in range(5)]
    a.met(P['borne'], T(-45, 10), nom='Borne +24 V'); a.met(P['borne'], T(-45, -21.5), nom='Borne masse')
    X = -54.45
    a.pont('24', *[(X, y, 3.5) for y in yp]); a.pont('GND', *[(X, y, 3.5) for y in ym])
    f = a.fil
    f('24', (-5.08, 71.5, 7.2), (-5.08, 60, 7.2), (-5.08, 60, 2), (-5.08, 31.6, 2), (-58, 31.6, 2), (-58, 31.6, 5), (-58, yp[0], 5), (-58, yp[0], 3.5), (X, yp[0], 3.5))
    f('24', (72.5, 0, 11.78), (69, 0, 11.78), (69, 29.4, 11.78), (66, 29.4, 11.78), (66, 29.4, 2), (13, 29.4, 2), (13, 29.4, 5), (-11, 29.4, 5), (-11, 29.4, 2), (-60.5, 29.4, 2), (-60.5, 29.4, 5), (-60.5, yp[1], 5), (-58, yp[1], 3.5), (X, yp[1], 3.5))
    f('24', (-5.08, -68.2, 7.2), (-5.08, -60, 7.2), (-5.08, -60, 2), (-5.08, -41.8, 2), (-63, -41.8, 2), (-63, -41.8, 5), (-63, yp[2], 5), (-58, yp[2], 3.5), (X, yp[2], 3.5))
    f('24', (-68.2, 0, 11.78), (-67, 0, 11.78), (-67, yp[3], 11.78), (-57.5, yp[3], 11.78), (-57.5, yp[3], 3.5), (X, yp[3], 3.5))
    f('24', (X, yp[4], 3.5), (-57.3, yp[4], 3.5), (-57.3, yp[4], 10), (-32, yp[4], 10), (-32, yp[4], 2), (-29.55, -2.4, 2), (-29.55, -.5, 2))
    f('GND', (-2.54, 71.5, 7.2), (-2.54, 60, 7.2), (-2.54, 60, 2), (-2.54, 27.2, 2), (-65.5, 27.2, 2), (-65.5, ym[2], 2), (-58, ym[2], 2), (-57, ym[2], 3.5), (X, ym[2], 3.5))
    f('GND', (72.5, 0, 9.24), (66.5, 0, 9.24), (66.5, -41.8, 9.24), (62, -41.8, 9.24), (62, -41.8, 5), (-60.5, -41.8, 5), (-60.5, ym[3], 5), (-58, ym[3], 3.5), (X, ym[3], 3.5))
    f('GND', (-2.54, -68.2, 7.2), (-2.54, -60, 7.2), (-2.54, -60, 2), (-2.54, -39, 2), (-58, -39, 2), (-58, ym[4], 2), (-57, ym[4], 3.5), (X, ym[4], 3.5))
    f('GND', (-68.2, 0, 9.24), (-67, 0, 9.24), (-67, ym[0], 9.24), (-57.5, ym[0], 9.24), (-57.5, ym[0], 3.5), (X, ym[0], 3.5))
    f('GND', (X, ym[1], 3.5), (-57.3, ym[1], 3.5), (-57.3, ym[1], 10), (-32.5, ym[1], 10), (-32.5, ym[1], 2), (-32.5, -10.5, 2), (-4, -10.5, 2), (-4, -3, 2), (-4, 3.4, 4))
    # Protections, puis convertisseur
    a.met(P['ptc'], T(-27, 2)); a.met(P['thermique'], T(-14, 4))
    f('24 b', (-24.45, -.5, 2), (-24.45, -7.6, 2), (-14, -7.6, 2), (-14, -6.2, 2))
    f('24 c', (-14, 14.2, 2), (-14, 19, 2), (10, 19, 2), (13, 19, 2.2))
    a.met(P['c100'], T(-4, 9)); a.met(P['tvs30'], T(5, 8.5))
    f('24 c', (-4, 14.8, 4), (-4, 17, 4), (-4, 19, 2), r=.35, nu=True); f('24 c', (5, 13.3, 2.65), (5, 19, 2), r=.35, nu=True)
    f('GND', (5, 3.7, 2.65), (5, -3, 2), r=.35, nu=True); f('GND', (-4, -3, 2), (9.4, -3, 2), (9.4, 9, 2.2), (13, 9, 2.2))
    a.met(P['convertisseur'], T(28, 14)); a.pont('GND', (13, 9, 2.2), (43, 9, 2.2))
    # 5 V
    a.met(P['c1000'], T(57.4, 4)); a.met(P['tvs6'], T(48.8, 4))
    f('5V', (43, 19, 2.2), (57.4, 19, 2)); f('5V', (57.4, 14, 5), (57.4, 16.5, 5), (57.4, 19, 2), r=.35, nu=True); f('5V', (48.8, 8.8, 2.65), (48.8, 19, 2.1), r=.35, nu=True)
    f('GND', (43, 9, 2.2), (43, 7.5, 3.4), (43, 4.4, 3.4), (43, 4.4, 2), (43, -11, 2), (57.4, -11, 2)); f('GND', (57.4, -6, 5), (57.4, -8.5, 5), (57.4, -11, 2), r=.35, nu=True); f('GND', (48.8, -.8, 2.65), (48.8, -11, 2), r=.35, nu=True)
    # Puce : prise USB à gauche. Rangée du haut : 5V, G, 3V3, 4, 3, 2, 1, 0. Rangée du bas : 5, 6, 7…
    a.met(P['esp32c3'], T(18, -24)); gx = [18 - 8.89 + 2.54 * i for i in range(8)]; h, b = -16.4, -31.6; z = 1.9
    f('5V', (43, 19, 2.2), (41.2, 19, 4), (41.2, 19, 9.6), (36, 19, 9.6), (36, -6.5, 9.6), (36, -6.5, 2), (gx[0], -6.5, 2), (gx[0], h, z), r=.6)
    f('GND', (43, -11, 2), (gx[1], -11, 2), (gx[1], h, z), r=.6)
    d = lambda n, *q: f('D ' + n, *q, r=.6)
    R = lambda x, y, n: a.met(P[n], Matrix.Translation((x, y, 2)))
    d('haut puce', (gx[6], h, z), (gx[6], h, 8.6), (gx[6], 24.6, 8.6), (gx[6], 24.6, 2), (16.5, 24.6, 2)); R(12, 24.6, 'r1k'); d('haut', (7.5, 24.6, 2), (0, 24.6, 2), (0, 60, 2), (0, 60, 7.2), (0, 71.5, 7.2))
    d('bas puce', (gx[7], h, z), (gx[7], h, 5.6), (31.5, h, 5.6), (31.5, h, 2), (31.5, -36.5, 2), (19.5, -36.5, 2)); R(15, -36.5, 'r1k'); d('bas', (10.5, -36.5, 2), (0, -36.5, 2), (0, -60, 2), (0, -60, 7.2), (0, -68.2, 7.2))
    d('gauche puce', (gx[4], h, z), (gx[4], h, 6.4), (gx[4], -13.7, 6.4), (4, -13.7, 6.4), (4, -13.7, 2), (-9.5, -13.7, 2)); R(-14, -13.7, 'r1k')
    d('gauche', (-18.5, -13.7, 2), (-27, -13.7, 2), (-27, -13.7, 10.2), (-27, -6.5, 10.2), (-60.3, -6.5, 10.2), (-60.3, 0, 8.6), (-65.2, 0, 8.6), (-66.6, 0, 6.7), (-68.2, 0, 6.7))
    d('droite puce', (gx[0], b, z), (gx[0], b, 5.6), (gx[0], -34.2, 5.6), (36, -34.2, 5.6), (36, -34.2, 2), (36, -26, 2), (39.5, -26, 2)); R(44, -26, 'r1k'); d('droite', (48.5, -26, 2), (70.6, -26, 2), (70.6, 0, 2), (70.6, 0, 6.7), (72.5, 0, 6.7))
    d('LED puce', (gx[3], h, z), (gx[3], -13.7, 2), (40, -13.7, 2), (40, -18, 2), (42.5, -18, 2)); R(47, -18, 'r330'); d('LED', (51.5, -18, 2), (56, -18, 2), (56, -18, -9.9))
    f('GND', (57.4, -11, 2), (60, -11, 2), (60, -18, 2), (60, -18, -9.9)); f('5V', (57.4, 19, 2), (64, 19, 2), (64, -18, 2), (64, -18, -9.9))
    return a


def socle():
    a = Atelier("6. Pied et boîtier maître", W())
    bm = stl('attache-loquet/pied_modulaire.stl', lambda x, y, z: (y, z - 136.1, x + 3.1))
    g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-4, plane_co=(0, 0, 13.6), plane_no=(0, 0, 1), clear_outer=True)
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, normal=(0, 0, 1), edges=[e for e in g['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])
    me = en_maille(bm, 'Pied ouvert (arrière coupé)', 'imprime')
    me = creuse(me, [(0, -88.5, 4.6, 12.4, 12.8, 5.2)], 'Arrière du pied coupé pour la vue. Fente des soudures élargie à 12,4 mm : pas encore dans le fichier à imprimer.'); a.met(me, sorte='imprimes')
    T = lambda x, y, z=0: Matrix.Translation((x, y, z)); f = a.fil
    a.met(P['plots'], repere((0, -80.5, 7.2), (1, 0, 0), (0, 1, 0)), nom='Plots du pied')
    for k, n in enumerate(('24', 'GND', 'D pied', 'GND', '24')): f(n, ((k - 2) * 2.54, -82.5, 7.2), ((k - 2) * 2.54, -95, 7.2), r=.32, nu=True)
    f('24', (-5.08, -95, 7.2), (-5.08, -95, 9.2), (5.08, -95, 9.2), (5.08, -95, 7.2), r=.32, nu=True); f('GND', (-2.54, -95, 7.2), (-2.54, -95, 4.8), (2.54, -95, 4.8), (2.54, -95, 7.2), r=.32, nu=True)
    a.met(P['jack'], T(-50, -112.2, 26.1)); a.met(P['porte_fusible'], T(50, -112.2, 26.1))
    a.met(P['esp32'], T(0, -118.5, -6.5)); a.met(P['convertisseur'], T(-3, -120, 3.2), nom='Convertisseur du maître'); a.met(P['micro'], T(33.8, -110.5, -6.5))
    for x in (-13, 7):
        p = Piece('Entretoise', 'Tient le convertisseur au-dessus de la carte.'); p.cyl((x, -120, -3.2), (x, -120, 3.1), 1.4, 'laiton', n=6); a.met(p.maille(), sorte='rien')
    # Prise -> fusible -> plots ; masse directe
    f('24 avant fusible', (-50, -112.2, 5.4), (-50, -112.2, 2), (-50, -131.2, 2), (-50, -131.2, 11.5), (37.5, -131.2, 11.5), (37.5, -112.2, 11.5), (37.5, -112.2, -2.65), (40.9, -112.2, -2.65))
    f('24', (40.9, -112.2, 6.35), (39.8, -112.2, 6.35), (39.8, -103, 6.35), (12, -103, 12.2), (-5.08, -103, 12.2), (-5.08, -97, 7.2), (-5.08, -95, 7.2))
    f('GND', (-46, -112.2, 5.4), (-43, -112.2, 5.4), (-43, -105.5, 5.4), (-43, -105.5, 9.8), (-2.54, -105.5, 9.8), (-2.54, -100, 7.2), (-2.54, -95, 7.2))
    # Boîtier maître : PTC, puis convertisseur 5 V, puis carte et micro
    a.met(P['ptc'], T(22, -122.5, 5.5), nom='PTC du maître')
    f('24', (12, -103, 12.2), (15, -106, 11.8), (15, -126.3, 11.8), (19.45, -126.3, 8.5), (19.45, -125, 7.5), r=.6)
    f('24 maître', (24.55, -125, 7.5), (24.55, -127.6, 7.5), (24.55, -128.6, 9.6), (-26, -128.6, 9.6), (-26, -115, 9.6), (-23, -115, 9.6), (-18, -115, 5.4), r=.6)
    f('GND', (-29, -105.5, 9.8), (-29, -107, 12.4), (-29, -125, 12.4), (-18, -125, 12.4), (-18, -125, 5.4), r=.6); a.pont('GND', (-18, -125, 5.4), (12, -125, 5.4))
    f('5V', (12, -115, 5.4), (13, -110.6, 7.4), (-30, -110.6, 7.4), (-30, -131.2, 7), (-22.86, -131.2, 7), (-22.86, -131.2, -4.4), r=.6)
    f('GND', (12, -125, 5.4), (13.2, -127, 7), (-17.78, -131.2, 7), (-17.78, -131.2, -4.4), r=.6)
    a.pont('GND', (-17.78, -131.2, -4.4), (20.32, -105.8, -4.4))
    f('3V3', (22.86, -105.8, -4.4), (22.86, -105.8, -1), (31.26, -105.5, -1), (31.26, -105.5, -5.1), r=.45); f('GND', (20.32, -105.8, -4.4), (20.32, -105.8, 1), (33.8, -105.5, 1), (33.8, -105.5, -5.1), r=.45)
    for i, x in enumerate((31.26, 33.8, 36.34)): f(f'D micro {i}', (22.86 - 5.08 * i, -131.2, -4.4), (22.86 - 5.08 * i, -131.2, -1.6 + 1.6 * i), (x, -131.2 + 0 * i, -1.6 + 1.6 * i), (x, -115.5, -1.6 + 1.6 * i), (x, -115.5, -5.1), r=.45)
    a.met(P['r1k'], T(7, -100.6, 5), nom='Résistance 1 kΩ du maître')
    f('D pied', (0, -95, 7.2), (0, -97.5, 7.2), (0, -100.6, 5), (2.5, -100.6, 5), r=.6); f('D pied puce', (11.5, -100.6, 5), (15.24, -100.6, 5), (15.24, -105.8, 5), (15.24, -105.8, -4.4), r=.6)
    # Alimentation, posée à côté
    b = Matrix.Translation((-190, -110, -20)); a.met(P['alimentation'], b, sorte='rien')
    p = Piece('Câble 24 V et fiche', 'Fiche 5,5 x 2,1 mm, plus au centre.')
    p.tube(2.2, 'plastique noir', (-126, -110, -4), (-108, -112, 20), (-96, -112.2, 52), (-50, -112.2, 66), (-50, -112.2, 52)).cyl((-50, -112.2, 34), (-50, -112.2, 54), 5, 'plastique noir', 3).cyl((-50, -112.2, 28.4), (-50, -112.2, 34), 2.72, 'metal')
    a.met(p.maille(), sorte='rien')
    return a


def pieces_separees():
    c = dossier('7. Composants séparés'); t = bpy.data.materials.get('Texte') or mat('blanc')
    l = ['convertisseur', 'esp32c3', 'borne', 'ptc', 'thermique', 'c100', 'c1000', 'tvs30', 'tvs6', 'r1k', 'broches0', 'plots', 'jack', 'porte_fusible', 'fusible', 'esp32', 'micro']
    for i, k in enumerate(l):
        x, z = 1900 + 72 * (i % 6), 250 - 78 * (i // 6)
        o = bpy.data.objects.new('Séparé : ' + P[k].name, P[k]); c.objects.link(o)
        o.matrix_world = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(-.5, 4, 'X') @ Matrix.Rotation(.45, 4, 'Y')
        if 'note' in P[k]: o['note'] = P[k]['note']
        n = P[k].name.split('.0')[0]; j = n.rfind(' ', 0, 19) if len(n) > 18 else -1
        d = bpy.data.curves.new('Texte ' + n, 'FONT'); d.body, d.size, d.align_x = n if j < 0 else n[:j] + '\n' + n[j + 1:], 5.5, 'CENTER'
        d.materials.append(t); q = bpy.data.objects.new('Texte : ' + n, d); q.location, q.rotation_euler = (x, -30, z - 30), (math.pi / 2, 0, 0); c.objects.link(q)


P.update(convertisseur=convertisseur(), esp32c3=esp32c3(), borne=borne(), ptc=ptc(), thermique=thermique(),
         c100=condensateur('Condensateur 100 µF, 50 V', 4, 11.5, 'Diamètre 8, longueur 11,5 mm.'), c1000=condensateur('Condensateur 1000 µF, 25 V', 5, 20, 'Diamètre 10, longueur 20 mm.'),
         tvs30=tvs('Diode TVS 30 V', '1.5KE30A, boîtier de 9,5 x 5,3 mm.'), tvs6=tvs('Diode TVS 6,8 V', '1.5KE6.8A, boîtier de 9,5 x 5,3 mm.'),
         r1k=resistance('Résistance 1 kΩ'), r330=resistance('Résistance 330 Ω', ('gaine 5V', 'gaine 5V', 'bague1')), broches=carte_contact(True), plots=carte_contact(False), broches0=carte_contact(True, 0),
         jack=jack(), porte_fusible=porte_fusible(), fusible=fusible(), esp32=esp32(), micro=micro(), alimentation=alimentation(), cadre=cadre_encoche())
A, B = module(), socle()
A.col.instance_offset = LIEU
vo = dossier('5b. Modules voisins')
for nom, x, z in (('Module du haut', 0, 160.2), ('Module de droite (vu du dos)', 160.2, 0)):
    o = bpy.data.objects.new(nom, None); o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', A.col, 10
    o.location = LIEU + V((x, 0, z)); vo.objects.link(o)
t = bpy.data.materials.get('Texte') or mat('blanc')
for txt, x, z in (('Module ouvert, vu du dos', 1500, 340), ('Module de droite', 1660, 180), ('Pied ouvert, arrière coupé', 1500, -66), ('Alimentation 24 V', 1310, -75)):
    d = bpy.data.curves.new('Texte ' + txt, 'FONT'); d.body, d.size, d.align_x = txt, 9, 'CENTER'; d.materials.append(t)
    o = bpy.data.objects.new('Texte : ' + txt, d); o.location, o.rotation_euler = LIEU + V((x - 1500, -30, z - 86)), (math.pi / 2, 0, 0); vo.objects.link(o)
for nom, pos, cible, foc in (('Caméra composants, module', (1500, -560, 130), (1500, 0, 86), 80), ('Caméra composants, ensemble', (1240, -1250, 330), (1510, 0, 128), 60),
                             ('Caméra composants, pièces', (2080, -1150, 175), (2080, 0, 165), 75), ('Caméra composants, pied', (1500, -330, -20), (1500, 0, -28), 75)):
    c = bpy.data.cameras.new(nom); c.lens, c.clip_end = foc, 9000
    o = bpy.data.objects.new(nom, c); o.location = pos; o.rotation_euler = (V(cible) - V(pos)).to_track_quat('-Z', 'Y').to_euler(); vo.objects.link(o)
pieces_separees()
result = {a.nom: {**a.controle(), 'collisions': a.collisions()} for a in (A, B)}
print(result)
