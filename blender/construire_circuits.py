"""Construit les circuits de PillarLed en 3D : colonne, ligne, module, deux axes, contacts.

Ajoute six scènes « Circuit … » au fichier ouvert, sans toucher aux autres.
Contrôle aussi que chaque réseau est relié d'un bout à l'autre et que deux réseaux
différents ne se touchent pas. Unités : millimètres. Tout est vu du dos.
La place des composants est indicative : c'est un schéma, pas un plan de montage.
"""
import bpy, bmesh, math, os, struct
from mathutils import Vector as V, Matrix
from mathutils.geometry import intersect_line_line

R = 0.7                      # rayon d'un fil
COULEURS = {'24': '#d32020', '5V': '#f08a00', 'GND': '#15171a', 'D': '#1668d8', '3V3': '#8e24aa', 'AC': '#7a7f87',
            'plaque': '#dfe5ec', 'vert': '#1f7a4d', 'noir': '#2b2f36', 'boite': '#f4f6f8', 'prot': '#ffb4ac',
            'conv': '#ffd38a', 'or': '#d9a520', 'texte': '#15171a', 'cache': '#8b93a0', 'bleu': '#3d74c9', 'led': '#30343b', 'borne': '#b9c2cd', 'cadreA': '#cfc3ab', 'cadreB': '#9fb4c9', 'cadre': '#b9b2a2', 'retour': '#ffffff'}


def mat(nom):
    m = bpy.data.materials.get('Circuit ' + nom)
    if not m:
        m = bpy.data.materials.new('Circuit ' + nom)
        if not m.node_tree: m.use_nodes = True
        c = [int(COULEURS[nom][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = c
        b.inputs['Roughness'].default_value = .6
        m.diffuse_color = c
        if nom == 'cadre':              # laisse voir les fils
            b.inputs['Alpha'].default_value = .35; m.surface_render_method = 'BLENDED'; m.diffuse_color = c[:3] + [.35]
    return m


class Circuit:
    def __init__(self, nom):
        vieux = bpy.data.scenes.get(nom)
        if vieux:
            for o in list(vieux.objects): bpy.data.objects.remove(o)
            bpy.data.scenes.remove(vieux)
        self.sc = bpy.data.scenes.new(nom)
        self.sc.unit_settings.system = 'METRIC'
        self.sc.unit_settings.scale_length = .001
        self.sc.unit_settings.length_unit = 'MILLIMETERS'
        self.nom, self.seg, self.interne = nom, [], []

    def pose(self, nom, data, couleur, loc=(0, 0, 0)):
        o = bpy.data.objects.new(nom, data)
        o.location = loc
        data.materials.append(mat(couleur))
        self.sc.collection.objects.link(o)
        return o

    def boite(self, nom, cx, cy, lx, ly, h, couleur, z=0, biseau=.6):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = (v.co.x * lx, v.co.y * ly, (v.co.z + .5) * h)
        if biseau: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(biseau, h / 3), segments=2, affect='EDGES')
        me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
        return self.pose(nom, me, couleur, (cx, cy, z))

    def cylindre(self, nom, cx, cy, r, h, couleur, z=0, r2=None, rot=None):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r if r2 is None else r2, depth=h)
        me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
        o = self.pose(nom, me, couleur, (cx, cy, z + h / 2))
        if rot: o.rotation_euler = rot
        return o

    def texte(self, t, x, y, taille=4, z=.4, couleur='texte', a='CENTER'):
        c = bpy.data.curves.new('Texte ' + t[:20], 'FONT')
        c.body, c.size, c.align_x, c.align_y = t, taille, a, 'CENTER'
        return self.pose('Texte ' + t[:20], c, couleur, (x, y, z))

    def fil(self, net, h, *pts, z0=None, z1=None, r=R):
        """Fil à la hauteur h, qui descend à z0 et z1 à ses deux bouts."""
        p = [V((x, y, h)) for x, y in pts]
        if z0 is not None: p.insert(0, V((*pts[0], z0)))
        if z1 is not None: p.append(V((*pts[-1], z1)))
        self.seg += [(net, a, b, r) for a, b in zip(p, p[1:])]
        c = bpy.data.curves.new('Fil ' + net, 'CURVE')
        c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = '3D', r, 3, True
        s = c.splines.new('POLY'); s.points.add(len(p) - 1)
        for q, v in zip(s.points, p): q.co = (*v, 1)
        coul = next(k for k in ('24', '5V', 'GND', '3V3', 'AC', 'D') if net.startswith(k))
        self.pose('Fil ' + net, c, coul)

    def pont(self, net, *pts):
        """Liaison à l'intérieur d'une pièce : compte pour le contrôle, sans être dessinée."""
        p = [V(q) for q in pts]
        self.interne += [(net, a, b, 0) for a, b in zip(p, p[1:])]

    def fleche(self, x, y, dx, dy, z=2.5):
        self.cylindre('Sens du courant', x, y, 4, 9, '24', z - 4.5, 0, V((dx, dy, 0)).to_track_quat('Z', 'Y').to_euler())

    def controle(self):
        def ecart(s, t):
            (_, a, b, _), (_, c, d, _) = s, t
            def pt(p, q, r):
                l = (r - q).length_squared
                return (p - q.lerp(r, 0 if not l else max(0, min(1, (p - q).dot(r - q) / l)))).length
            m = min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))
            x = intersect_line_line(a, b, c, d) if (b - a).length and (d - c).length else None
            if x and (x[0] - x[1]).length < m:
                if all(-1e-4 <= (p - q).dot(r - q) / (r - q).length_squared <= 1 + 1e-4 for p, q, r in ((x[0], a, b), (x[1], c, d))):
                    m = (x[0] - x[1]).length
            return m
        courts, coupes, nets = [], [], {}
        for i, s in enumerate(self.seg):
            for t in self.seg[i + 1:]:
                if s[0] != t[0] and ecart(s, t) < s[3] + t[3] + .2:
                    courts.append((s[0], t[0], [round(v, 1) for v in s[1]], [round(v, 1) for v in t[1]]))
        for s in self.seg + self.interne: nets.setdefault(s[0], []).append(s)
        for n, l in nets.items():
            vus, pile = {0}, [0]
            while pile:
                i = pile.pop()
                for j in range(len(l)):
                    if j not in vus and ecart(l[i], l[j]) < .05: vus.add(j); pile.append(j)
            if len(vus) < len(l): coupes.append((n, len(vus), len(l), [round(v, 1) for v in next(l[j] for j in range(len(l)) if j not in vus)[1]]))
        return {'réseaux': len(nets), 'fils': len(self.seg), 'courts-circuits': courts, 'coupures': coupes}

    def fin(self, x0, x1, y0, y1, largeur):
        """Lumière, fond et caméra cadrée sur la zone donnée."""
        sc, incl = self.sc, math.radians(16)
        w = bpy.data.worlds.get('Circuit fond') or bpy.data.worlds.new('Circuit fond')
        if not w.node_tree: w.use_nodes = True
        f = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        f.inputs[0].default_value, f.inputs[1].default_value = (1, 1, 1, 1), .6
        sc.world = w
        l = bpy.data.lights.new('Soleil circuit', 'SUN'); l.energy, l.angle = 1.5, .2
        o = bpy.data.objects.new('Soleil circuit', l); o.rotation_euler = (.5, -.45, 0); sc.collection.objects.link(o)
        c = bpy.data.cameras.new('Caméra ' + self.nom); c.type, c.clip_end = 'ORTHO', 5000
        lx, ly = x1 - x0, (y1 - y0) * math.cos(incl) + 12
        c.ortho_scale = max(lx, ly)
        o = bpy.data.objects.new('Caméra ' + self.nom, c)
        o.location = ((x0 + x1) / 2, (y0 + y1) / 2 - 1500 * math.sin(incl), 1500 * math.cos(incl))
        o.rotation_euler = (incl, 0, 0)
        sc.collection.objects.link(o); sc.camera = o
        sc.render.resolution_x, sc.render.resolution_y = largeur, round(largeur * ly / lx)
        sc.view_settings.view_transform = 'Standard'
        for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
            try: sc.render.engine = e; break
            except TypeError: pass

    def legende(self, x, y, t=8, pas=16):
        for i, (c, n) in enumerate((('24', '+24 V'), ('GND', 'masse (retour)'), ('D', 'données'), ('5V', '+5 V'))):
            self.boite('Légende ' + n, x + 10, y - i * pas, 20, 3, 2, c, biseau=0)
            self.texte(n, x + 26, y - i * pas, t, a='LEFT')


COTES = {'h': (0, 1), 'b': (0, -1), 'g': (-1, 0), 'd': (1, 0)}


def module(c, i, cx, cy, voisins):
    """Module simplifié. Ses quatre contacts sont reliés entre eux : le courant sort par n'importe quel côté."""
    c.boite(f'Module {i + 1}', cx, cy, 158, 158, 3, 'plaque', -4)
    c.boite(f'Électronique {i + 1}', cx, cy, 36, 36, 7, 'bleu')
    c.texte(f'Module {i + 1}', cx, cy + 4, 7.5, 7.3, 'boite')
    c.texte('0,45 A', cx, cy - 7, 6.5, 7.3, 'boite')
    P = lambda *q: [(cx + x, cy + y) for x, y in q]
    for net, r, z in (('24', 46, 2.5), ('GND', 34, 6)):
        c.fil(net, z, *P((-r, -r), (r, -r), (r, r), (-r, r), (-r, -r)), r=1.1)
    c.fil('24', 2.5, *P((-46, -12), (-18, -12)), r=1.1)
    c.fil('GND', 6, *P((34, 12), (18, 12)), r=1.1)
    for s, (ux, uy) in COTES.items():
        libre = s not in voisins
        fin = 77 if libre else 80.1
        q = lambda d, t: P((ux * d + t * abs(uy), uy * d + t * abs(ux)))[0]
        a, b = (-6, 6) if uy else (6, -6)
        c.fil('24', 2.5, q(fin, a), q(46, a), r=1.1)
        c.fil('GND', 6, q(fin, b), q(34, b), r=1.1)
        n = tuple(sorted((i, voisins[s]))) if not libre else (i, s)
        c.fil(f'D {n}', 9.5, q(fin, 0), q(18, 0), r=1.1)
        x, y = q(73, 0)
        c.boite('Contact', x, y, 26 if uy else 9, 9 if uy else 26, 1.4, 'vert', biseau=0)
        if libre:
            x, y = q(81, 0)
            c.boite('Cache', x, y, 42 if uy else 4, 4 if uy else 42, 12, 'cache')


def pied(c, y=-80.1, fusible='3 A'):
    """Alimentation, prise, fusible et boîtier maître, sous le premier module."""
    Y = lambda *q: [(x, y + v) for x, v in q]
    c.boite('Pied', 0, y - 68, 158, 132, 3, 'plaque', -4)
    c.boite('Alimentation 24 V', -152, y - 110, 62, 36, 20, 'noir'); c.texte('Alimentation\n24 V, 2,5 A', -152, y - 110, 8, 20.3, 'boite')
    c.boite('Prise secteur', -226, y - 110, 34, 30, 18, 'boite'); c.texte('230 V', -226, y - 110, 9, 18.3)
    c.fil('AC', 6, *Y((-209, -110), (-183, -110)), r=2)
    c.fil('24 avant fusible', 2.5, *Y((-121, -105), (-46, -105)), r=1.1)
    c.fil('GND', 6, *Y((-121, -115), (6, -115), (6, 0)), r=1.1)
    c.boite('Prise 5,5 x 2,1', -64, y - 110, 16, 20, 9, 'noir'); c.texte('Prise', -64, y - 92, 7)
    c.boite('Fusible', -34, y - 105, 24, 8, 8, 'prot'); c.texte(fusible, -34, y - 105, 6, 8.3); c.texte('Fusible', -34, y - 92, 7)
    c.fil('24', 2.5, *Y((-22, -105), (-6, -105), (-6, 0)), r=1.1)
    c.fil('24', 2.5, *Y((-6, -80), (18, -80)), r=1.1)
    c.boite('PTC maître', 24, y - 80, 12, 8, 6, 'prot'); c.texte('PTC', 24, y - 80, 4.5, 6.3)
    c.fil('24 maître', 2.5, *Y((30, -80), (40, -80)), r=1.1)
    c.boite('Convertisseur maître', 54, y - 83, 28, 16, 6, 'conv'); c.texte('24 → 5 V', 54, y - 83, 5.5, 6.3)
    c.fil('GND', 6, *Y((6, -96), (46, -96), (46, -104)), r=1.1)
    c.fil('GND', 6, *Y((46, -96), (46, -89)), r=1.1)
    c.fil('5V maître', 2.5, *Y((58, -91), (58, -104)), r=1.1)
    c.boite('ESP32 maître', 52, y - 114, 28, 20, 5, 'vert'); c.texte('ESP32\nmaître', 52, y - 114, 5.5, 5.3, 'boite')
    c.boite('Micro', 23, y - 123, 12, 10, 4, 'bleu'); c.texte('Micro', 23, y - 123, 4, 4.3, 'boite')
    c.fil('3V3', 2.5, *Y((29, -121), (38, -121)))
    c.fil('GND micro', 2.5, *Y((29, -125), (32, -125), (32, -126), (52, -126), (52, -124)))
    c.fil('D (-1, 0)', 9.5, *Y((66, -114), (73, -114), (73, -30), (0, -30), (0, 0)), r=1.1)
    c.boite('Résistance maître', 40, y - 30, 12, 5, 5, 'or', 7); c.texte('1 kΩ', 40, y - 38, 6)
    c.boite('Contact du pied', 0, y - 7, 26, 9, 1.4, 'vert', biseau=0)
    c.texte('Pied', -70, y - 14, 10, a='LEFT')


def montage(nom, ligne):
    c, n = Circuit(nom), 4
    for i in range(n):
        v = {}
        av, ap = ('g', 'd') if ligne else ('b', 'h')
        if i: v[av] = i - 1
        if i < n - 1: v[ap] = i + 1
        if i == 0: v['b'] = -1
        cx, cy = (160.2 * i, 0) if ligne else (0, 160.2 * i)
        module(c, i, cx, cy, v)
        a = ('1,8 A', '1,35 A', '0,9 A', '0,45 A')[i]
        if ligne and i:
            c.fleche(cx - 72, 6, 1, 0); c.texte(a, cx - 80, 24, 8.5, 1.8, '24')
        else:
            c.fleche(-6, cy - 72, 0, 1); c.texte(a, -34, cy - 72, 8.5, 1.8, '24')
    pied(c)
    if ligne:
        c.texte('Circuit en ligne', -245, 118, 20, a='LEFT')
        c.texte('Vu du dos. Un seul pied alimenté, au bout.', -245, 98, 9, a='LEFT')
        c.legende(-245, 60, 9, 18)
        c.texte('Tous les modules reçoivent 24 V.\nLe courant entre par un côté et ressort par les trois autres :\nle même module marche en ligne, en colonne ou en angle.\nQuatre modules au plus par alimentation. Un cache ferme chaque côté libre.',
                110, -145, 11, a='LEFT')
        c.fin(-255, 575, -222, 132, 2200)
    else:
        c.texte('Circuit en colonne', -245, 580, 19, a='LEFT')
        c.texte('Vu du dos.\nLe courant monte\nde module en module.', -245, 545, 9, a='LEFT')
        c.legende(-245, 505, 9, 18)
        c.texte('Tous les modules\nreçoivent 24 V.\n\nQuatre modules\nau plus par\nalimentation.\n\nUn cache ferme\nchaque côté libre.', -245, 340, 10, a='LEFT')
        c.fin(-255, 95, -222, 598, 1100)
    return c


def interieur():
    c = Circuit('Circuit 3 - Dans un module')
    c.boite('Module', 0, 0, 160.2, 160.2, 3, 'plaque', -3.4)
    # Contacts : +24 | masse | données | masse | +24
    for s, (ux, uy) in COTES.items():
        c.boite('Carte contact ' + s, ux * 75, uy * 75, 17 if uy else 7.6, 7.6 if uy else 17, 1.5, 'vert', biseau=0)
        for k in range(-2, 3):
            t = k * 2.54
            x, y = (t, uy * 77) if uy else (ux * 77, t)
            if s in 'hd': c.boite('Plot', x, y, 1.8 if uy else 3.4, 3.4 if uy else 1.8, .5, 'or', 1.5, 0)
            else: c.cylindre('Broche à ressort', x, y, .8, 6, 'or', -.6, rot=(math.pi / 2, 0, 0) if uy else (0, math.pi / 2, 0))
    c.texte('HAUT : plots', 0, 84, 4.2); c.texte('BAS : broches à ressort', 0, -84, 4.2)
    for t, x in (('GAUCHE :\nbroches', -92), ('DROITE :\nplots', 92)): c.texte(t, x, 13, 4.2)
    p = 5.08; m = 2.54; zt = 1.5
    # Deux bornes à levier : un fil par côté, plus la dérivation du module
    for nom, y, s, col in (('Borne +24 V', 40, 1, '24'), ('Borne masse', -40, -1, 'GND')):
        c.boite(nom, -44, y, 30, 18.6, 8.3, 'borne'); c.texte(nom, -44, y, 3.6, 8.6)
        c.pont(col, *[(x, s * 49.5, 4) for x in (-55.2, -49.6, -44, -38.4, -32.8)])
    def cote(net, h, a, b, run, borne):
        c.fil(net, h, a, *run, borne, z0=zt, z1=4)
        i = run[0]
        c.fil(net, h, b, (b[0], i[1]) if a[1] == b[1] else (i[0], b[1]), i, z0=zt)
    cote('24', 2.5, (-p, 74), (p, 74), [(-p, 66), (-49.6, 66)], (-49.6, 49.5))
    cote('24', 2.5, (-74, p), (-74, -p), [(-66, p), (-66, 53), (-55.2, 53)], (-55.2, 49.5))
    cote('24', 2.5, (74, p), (74, -p), [(66, p), (66, 62), (-44, 62)], (-44, 49.5))
    cote('24', 2.5, (p, -74), (-p, -74), [(p, -62), (62, -62), (62, 58), (-38.4, 58)], (-38.4, 49.5))
    cote('GND', 6, (m, 74), (-m, 74), [(m, 54), (54, 54), (54, -54), (-38.4, -54)], (-38.4, -49.5))
    cote('GND', 6, (-74, -m), (-74, m), [(-60, -m), (-60, -53), (-55.2, -53)], (-55.2, -49.5))
    cote('GND', 6, (74, -m), (74, m), [(58, -m), (58, -58), (-44, -58)], (-44, -49.5))
    cote('GND', 6, (-m, -74), (m, -74), [(-m, -66), (-49.6, -66)], (-49.6, -49.5))
    # 24 V protégé
    c.fil('24', 2.5, (-32.8, 49.5), (-32.8, 53), (-25, 53), (-25, 38), (-19, 38), z0=4)
    c.boite('PTC', -15, 38, 8, 9, 5, 'prot'); c.texte('PTC\n0,9 A', -15, 46.5, 3.2)
    c.fil('24 b', 2.5, (-11, 38), (-5, 38))
    c.boite('Coupure thermique', 5, 38, 20, 7.5, 4, 'prot'); c.texte('60 °C', 5, 38, 3.2, 4.3); c.texte('Coupure thermique', 5, 44.8, 3.2)
    c.fil('24 c', 2.5, (15, 38), (46, 38), (46, 6), (35, 6))
    G = lambda *q, **k: c.fil('GND', 6, *q, **k)
    G((-32.8, -49.5), (-32.8, -53), (-27, -53), (-27, 16), (42, 16), (42, -2), (35, -2), z0=4)
    G((-27, -2), (1, -2)); G((-27, -40), (44, -40), (44, -19.6), (27, -19.6))
    for x, nom, t in ((22, 'TVS 30 V', 'TVS\n30 V'), (34, 'Condensateur 100 µF', '100 µF\n50 V')):
        c.fil('24 c', 2.5, (x, 38), (x, 31)); G((x, 23), (x, 16))
        if 'TVS' in nom: c.boite(nom, x, 27, 5.5, 9.5, 5.5, 'noir')
        else: c.cylindre(nom, x, 27, 4.2, 11.5, 'bleu')
        c.texte(t, x + (-7.2 if x < 30 else 0), 27 if x < 30 else 27, 2.7, .4 if x < 30 else 11.8, 'texte' if x < 30 else 'boite')
    c.boite('Convertisseur', 18, 2, 33, 16, 5.5, 'conv'); c.texte('Convertisseur\n24 → 5 V', 18, 2, 3.6, 5.8)
    # 5 V
    F = lambda *q, **k: c.fil('5V', 2.5, *q, **k)
    F((1, 6), (-8, 6), (-8, -13)); F((-16, -13), (46, -13))
    for x, nom, t in ((-16, 'Condensateur 1000 µF', '1000 µF\n25 V'), (-3, 'TVS 6,8 V', 'TVS\n6,8 V')):
        F((x, -13), (x, -22)); G((x, -31), (x, -40))
        if 'TVS' in nom: c.boite(nom, x, -26.5, 5.5, 9.5, 5.5, 'noir'); c.texte(t, x + 4, -34.5, 2.5, a='LEFT')
        else: c.cylindre(nom, x, -26.5, 5, 13, 'bleu'); c.texte(t, x, -26.5, 2.5, 13.3, 'boite')
    # Puce : GPIO dans l'ordre de la carte SuperMini
    c.boite('ESP32-C3', 18, -26, 17, 22.5, 2, 'vert'); c.boite('Puce', 17, -27, 7, 7, 1, 'noir', 2, .2); c.texte('ESP32-C3', 17, -34, 2.8, 2.3, 'boite')
    F((27, -13), (27, -17.1))
    def res(x, y, z, t, dx=0, dy=-4.5): c.boite('Résistance ' + t, x, y, 9, 3.2, 3.2, 'or', z - 1.6); c.texte(t, x + dx, y + dy, 2.8, z)
    D = lambda n, h, *q, **k: c.fil('D ' + n, h, *q, **k)
    D('bas puce', 9.5, (27, -34.9), (31, -34.9), (31, -46), (19, -46), z0=2.5); res(14.5, -46, 9.5, '1 kΩ')
    D('bas', 9.5, (10, -46), (0, -46), (0, -74), z1=zt)
    D('haut puce', 12, (27, -32.3), (49.5, -32.3), (49.5, 49.5), (29, 49.5), z0=2.5); res(24.5, 49.5, 12, '1 kΩ')
    D('haut', 12, (20, 49.5), (0, 49.5), (0, 74), z1=zt)
    D('gauche puce', 14.5, (27, -27.3), (35, -27.3), (35, -9), (-34, -9), (-34, 0), (-42, 0), z0=2.5); res(-46.5, 0, 14.5, '1 kΩ')
    D('gauche', 14.5, (-51, 0), (-74, 0), z1=zt)
    D('droite puce', 17, (9, -17.1), (5, -17.1), (5, 12.5), (23, 12.5), z0=2.5); res(27.5, 12.5, 17, '1 kΩ', 0, 4)
    D('droite', 17, (32, 12.5), (51.5, 12.5), (51.5, 0), (74, 0), z1=zt)
    # Matrice, sortie du module pour la lecture
    c.fil('5V', 20.5, (46, -13), (112, -13), z0=2.5, z1=3)
    D('LED puce', 20.5, (27, -24.7), (68, -24.7), z0=2.5); res(72.5, -24.7, 20.5, '330 Ω', 0, 4)
    D('LED', 20.5, (77, -24.7), (112, -24.7), z1=3)
    c.fil('GND', 20.5, (44, -36), (112, -36), z0=6, z1=3)
    c.boite('Panneau LED', 190, 0, 160, 160, 2, 'led')
    me = bpy.data.meshes.new('LED'); bm = bmesh.new()
    for a in range(16):
        for b in range(16):
            x, y = 115 + a * 10, -75 + b * 10
            bm.faces.new([bm.verts.new((x + i, y + j, 2.1)) for i, j in ((-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5))])
    bm.to_mesh(me); bm.free(); c.pose('256 LED', me, 'boite')
    c.texte('256 LED WS2812B, 1,6 A au plus', 190, 86, 5.2)
    c.texte('(devant le module en vrai, posées à côté pour la vue)', 190, -86, 4)
    c.texte("Circuit à l'intérieur d'un module", -104, 112, 9, a='LEFT')
    c.texte("Vu du dos, sans le dos. Les quatre côtés sont reliés aux mêmes bornes : le module marche en ligne, en colonne ou en angle.", -104, 101, 4.6, a='LEFT')
    for i, (k, n) in enumerate((('24', '+24 V'), ('GND', 'masse'), ('5V', '+5 V'), ('D', 'données'))):
        c.boite('Légende', -98 + i * 34, -97, 11, 1.8, 1, k, biseau=0); c.texte(n, -90 + i * 34, -97, 4.6, a='LEFT')
    c.texte('Place des composants indicative. Convertisseur à limiter vers 2 A. Jamais monté ni mesuré.', 46, -97, 4.2, a='LEFT')
    c.fin(-108, 276, -102, 119, 2200)
    return c


# --- Passage d'un module à l'autre, avec les vraies cotes ------------------------------
# Repère des vues : x à droite, y en haut, z vers le dos. Cotes de modele-3d/attache-loquet :
# cartes à plots à 79,7 du centre, cartes à broches à 73,83, pas de 160,2, broches enfoncées de 1 mm.
PAS, PLOTS, BROCHES, Z_HB, Z_GD = 160.2, 79.7, 73.83, 17.1, 16.6
RESEAUX = ('24', 'GND', 'D', 'GND', '24')
try: RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError: RACINE = globals().get('RACINE') or os.getcwd()


def cadre(c, nom, M, couleur, coupes=()):
    """Vrai cadre arrière, lu dans stl/, posé par M puis coupé par des plans (point, normale : côté enlevé)."""
    b = open(os.path.join(RACINE, 'stl', 'fixation-murale', 'cadre_arriere.stl'), 'rb').read()
    bm = bmesh.new()
    for i in range(struct.unpack('<I', b[80:84])[0]):
        q = [struct.unpack_from('<3f', b, 96 + 50 * i + 12 * k) for k in range(3)]
        bm.faces.new([bm.verts.new(M @ V((x, -y, 23.9 - z))) for x, y, z in q])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3)
    for co, no in coupes:
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-4, plane_co=co, plane_no=no, clear_outer=True)
        e = [x for x in g['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
        if e: bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=e, normal=no)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    return c.pose(nom, me, couleur)


def repere(o, x, z):
    """Pose une carte : x le long des broches, z vers le voisin."""
    x, z = V(x), V(z); y = z.cross(x)
    return Matrix.Translation(o) @ Matrix((x, y, z)).transposed().to_4x4()


def carte(c, M, broches, nets, appui=1.0):
    def bloc(nom, x, lx, ly, z0, z1, coul):
        o = c.boite(nom, 0, 0, lx, ly, z1 - z0, coul, biseau=0); o.matrix_world = M @ Matrix.Translation((x, 0, z0))
    def rond(nom, x, r, z0, z1):
        o = c.cylindre(nom, 0, 0, r, z1 - z0, 'or'); o.matrix_world = M @ Matrix.Translation((x, 0, (z0 + z1) / 2))
    if broches:
        bloc('Carte à broches', 0, 13, 7.6, -1.6, 0, 'vert'); bloc('Barrette', 0, 12.7, 2.54, 1.1, 3.91, 'noir')
    else: bloc('Carte à plots', 0, 13, 7.6, -1.6, -.1, 'vert')
    for k, n in enumerate(nets):
        x = (k - 2) * 2.54
        if broches:
            rond('Broche, corps', x, .75, -.1, 4.7); rond('Broche, partie mobile', x, .535, 3, 7.67 - appui); rond('Broche, soudure', x, .32, -2.92, 0)
            a, b = M @ V((x, 0, -2.92)), M @ V((x, 0, 7.67 - appui))
        else:
            bloc('Plot', x, 1.8, 5, -.1, 0, 'or'); a, b = M @ V((x, 0, -1.6)), M @ V((x, 0, 0))
        c.seg.append((n, a, b, .535))


def fil3(c, net, *pts, r=.8):
    p = [V(q) for q in pts]
    c.seg += [(net, a, b, r) for a, b in zip(p, p[1:])]
    d = bpy.data.curves.new('Fil ' + net, 'CURVE')
    d.dimensions, d.bevel_depth, d.bevel_resolution, d.use_fill_caps = '3D', r, 3, True
    s = d.splines.new('POLY'); s.points.add(len(p) - 1)
    for q, v in zip(s.points, p): q.co = (*v, 1)
    c.pose('Fil ' + net, d, '24' if net.startswith('24') else 'GND' if net.startswith('GND') else 'D')


def grille():
    """Quatre modules en carré : le courant passe vers le haut et vers la droite."""
    c = Circuit('Circuit 4 - Deux axes')
    pos = {1: (0, 0), 2: (1, 0), 3: (0, 1), 4: (1, 1)}
    qui = {v: k for k, v in pos.items()}
    zr, zn = 11.52, 19.14                       # hauteur des barres +24 V et masse
    for i, (a, b) in pos.items():
        X, Y = a * PAS, b * PAS
        P = lambda *q: [(X + x, Y + y, z) for x, y, z in q]
        cadre(c, f'Cadre {i}', Matrix.Translation((X, Y, 0)), 'cadre')
        c.boite(f'Électronique {i}', X, Y, 36, 36, 16, 'bleu', 8.5)
        c.texte(f'Module {i}', X, Y + 4, 7.5, 24.8, 'boite'); c.texte('0,45 A', X, Y - 7, 6.5, 24.8, 'boite')
        for n, q, z in (('24', 46, zr), ('GND', 34, zn)):
            fil3(c, n, *P((-q, -q, z), (q, -q, z), (q, q, z), (-q, q, z), (-q, -q, z)), r=.9)
        fil3(c, '24', *P((-46, -12, zr), (-18, -12, zr))); fil3(c, 'GND', *P((34, 12, zn), (18, 12, zn)))
        for s, (ux, uy) in COTES.items():
            v = qui.get((a + ux, b + uy)) or (0 if (i, s) == (1, 'b') else None)
            d = f'D {tuple(sorted((i, v)))}' if v is not None else f'D {i}{s}'
            br = s in 'bg'
            e = 70.91 if br else 78.1
            n = [d if x == 'D' else x for x in RESEAUX]
            if uy:
                carte(c, repere((X, Y + uy * (BROCHES if br else PLOTS), Z_HB), (1, 0, 0), (0, uy, 0)), br, n)
                for x in (-5.08, 5.08): fil3(c, '24', *P((x, uy * e, Z_HB), (x, uy * 46, Z_HB), (x, uy * 46, zr)))
                for x in (-2.54, 2.54): fil3(c, 'GND', *P((x, uy * e, Z_HB), (x, uy * 34, Z_HB), (x, uy * 34, zn)))
                fil3(c, d, *P((0, uy * e, Z_HB), (0, uy * 18, Z_HB)))
            else:
                carte(c, repere((X + ux * (BROCHES if br else PLOTS), Y, Z_GD), (0, 0, -1), (ux, 0, 0)), br, n)
                fil3(c, '24', *P((ux * e, 0, 11.52), (ux * 46, 0, 11.52)))
                fil3(c, '24', *P((ux * e, 0, 21.68), (ux * 64, 0, 21.68), (ux * 64, 5, 21.68), (ux * 46, 5, 21.68), (ux * 46, 5, zr)))
                fil3(c, 'GND', *P((ux * e, 0, 19.14), (ux * 34, 0, 19.14)))
                fil3(c, 'GND', *P((ux * e, 0, 14.06), (ux * 62, 0, 14.06), (ux * 62, -5, 14.06), (ux * 34, -5, 14.06), (ux * 34, -5, zn)))
                fil3(c, d, *P((ux * e, 0, 16.6), (ux * 18, 0, 16.6)))
            if v is None:
                c.boite('Cache', X + ux * 82, Y + uy * 82, 42 if uy else 3, 3 if uy else 42, 13.6, 'cache', 10.3)
    # Carte à plots du pied, sous le module 1
    carte(c, repere((0, PLOTS - PAS, Z_HB), (1, 0, 0), (0, 1, 0)), False, ['24', 'GND', 'D (0, 1)', 'GND', '24'])
    for k, n in enumerate(('24', 'GND', 'D (0, 1)', 'GND', '24')):
        x = (k - 2) * 2.54; fil3(c, n, (x, PLOTS - PAS - 1.6, Z_HB), (x, -112, Z_HB))
    c.texte('Pied : prise, fusible 3 A,\nalimentation 24 V', 16, -104, 7.5, 1, a='LEFT')
    # Le courant : billes rouges à l'aller, blanches au retour. Même distance depuis le pied, donc même phase.
    m = lambda i, *q: [(pos[i][0] * PAS + x, pos[i][1] * PAS + y) for x, y in q]
    R1 = [(-5.08, -112), (-5.08, -46)]
    droite, haut = ((46, -46), (46, 5), (64, 5), (64, 0), (96.2, 0)), ((-46, -46), (-46, 46), (-5.08, 46), (-5.08, 114.2))
    aller = [R1 + m(1, (-46, -46), (-46, -12), (-18, -12)),
             R1 + m(1, *droite) + m(2, (-64, 5), (-46, 5), (-46, -12), (-18, -12)),
             R1 + m(1, *haut) + m(3, (-46, -46), (-46, -12), (-18, -12)),
             R1 + m(1, *droite) + m(2, (-64, 5), (-46, 5), (-46, 46), (-5.08, 46), (-5.08, 114.2)) + m(4, (-46, -46), (-46, -12), (-18, -12)),
             R1 + m(1, *haut) + m(3, *droite) + m(4, (-64, 5), (-46, 5), (-46, -12), (-18, -12))]
    N1 = [(2.54, -112), (2.54, -34)]
    nd, nh = ((34, -34), (34, 0), (126.2, 0)), ((34, -34), (34, 34), (2.54, 34), (2.54, 126.2))
    fd, fh = ((-34, 34), (34, 34), (34, 12), (18, 12)), ((34, -34), (34, 12), (18, 12))
    retour = [N1 + m(1, (34, -34), (34, 12), (18, 12)), N1 + m(1, *nd) + m(2, *fd), N1 + m(1, *nh) + m(3, *fh),
              N1 + m(1, *nd) + m(2, (-34, 34), (2.54, 34), (2.54, 126.2)) + m(4, *fh), N1 + m(1, *nh) + m(3, *nd) + m(4, *fd)]
    c.sc.frame_start, c.sc.frame_end, c.sc.render.fps = 1, 48, 24
    for chemins, coul, sens in ((aller, '24', 1), (retour, 'retour', -1)):
        vus, me = set(), None
        for ch in chemins:
            L = [0]
            for p, q in zip(ch, ch[1:]): L.append(L[-1] + math.dist(p, q))
            def ou(d):
                d = max(0, min(L[-1], d))
                k = next(k for k in range(1, len(L)) if d <= L[k])
                t = (d - L[k - 1]) / ((L[k] - L[k - 1]) or 1)
                return tuple(ch[k - 1][j] * (1 - t) + ch[k][j] * t for j in (0, 1)) + (25.5,)
            for b in range(-1, int(L[-1] // 24) + 1):
                pts = [ou((b + (f / 48 if sens > 0 else 1 - f / 48)) * 24) for f in range(49)]
                cle = tuple(round(x, 1) for x in pts[0] + pts[24] + pts[48])
                if cle in vus or b < 0: continue
                vus.add(cle)
                o = c.cylindre('Courant ' + ('aller' if sens > 0 else 'retour'), 0, 0, 2.3, 1.6, coul)
                for f in range(49): o.location = pts[f]; o.keyframe_insert('location', frame=f + 1)
                ac = o.animation_data.action
                cs = ac.fcurves if hasattr(ac, 'fcurves') else ac.layers[0].strips[0].channelbags[0].fcurves
                for fc in cs:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for t, x, y in (('1,8 A', -30, -94), ('0,68 A', -30, 88), ('0,68 A', 80, 22), ('0,23 A', PAS - 30, 88), ('0,23 A', 80, PAS + 22)):
        c.texte(t, x, y, 7.5, 26, '24')
    c.texte('Le courant passe dans les deux axes', -86, 288, 13, a='LEFT')
    c.texte("Vu du dos, avec les vrais cadres. Rouge : l'aller du +24 V. Blanc : le retour par la masse.", -86, 271, 6.6, a='LEFT')
    x = 262
    for y, t, q in ((205, 'VERTICAL', 'plots du module du bas\ncontre broches\ndu module du haut'), (130, 'HORIZONTAL', 'plots de droite\ncontre broches de gauche\ndu voisin'),
                    (55, 'DEUX CHEMINS', 'le module 4 est alimenté\npar les modules 2 et 3')):
        c.texte(t, x, y, 8.5, a='LEFT'); c.texte(q, x, y - 23, 6.8, a='LEFT')
    c.texte('Courants calculés pour\ndes contacts identiques.\nFils : trajet indicatif.\nPassage dans les barres\ndu cadre à dessiner.', x, -15, 6, a='LEFT')
    c.fin(-96, 375, -118, 300, 1600)
    return c


def contact(vertical):
    """Coupe du contact : modules écartés, puis attachés."""
    c = Circuit('Circuit 5 - Contact vertical' if vertical else 'Circuit 6 - Contact horizontal')
    noms = ('+24 V', 'masse', 'données', 'masse', '+24 V')
    for attache in (False, True):
        cx, e = (66 if vertical else 0, 0) if attache else (0, 9)
        cy = 0 if vertical else (-30 if attache else 14)
        o = V((cx, cy, 0))
        if vertical:
            n, l = V((0, 1, 0)), V((1, 0, 0))
            MA, MB = Matrix.Translation(o + V((0, -80.1, -Z_HB))), Matrix.Translation(o + V((0, 80.1 + e, -Z_HB)))
        else:                                   # vu de dessus : la profondeur du module est à la verticale
            n, l = V((1, 0, 0)), V((0, 1, 0))
            T = Matrix(((1, 0, 0, 0), (0, 0, -1, Z_GD), (0, 1, 0, 0), (0, 0, 0, 1)))
            MA, MB = Matrix.Translation(o + V((-80.1, 0, 0))) @ T, Matrix.Translation(o + V((80.1 + e, 0, 0))) @ T
        for nom, M, coul, s in (('Module A, cadre', MA, 'cadreA', -1), ('Module B, cadre', MB, 'cadreB', 1)):
            co = o + (n * e if s > 0 else V((0, 0, 0)))
            cadre(c, nom, M, coul, [(co + n * s * 12.5, n * s), (co + l * 15, l), (co - l * 15, -l), (o - V((0, 0, 9)), V((0, 0, -1))), (o, V((0, 0, 1)))])
        nets = [f'{x} voie {k + 1}' + (' attachés' if attache else '') for k, x in enumerate(RESEAUX)]
        A = nets if attache else [x + ' A' for x in nets]; B = nets if attache else [x + ' B' for x in nets]
        carte(c, repere(o - n * .4, l, n), False, A)
        carte(c, repere(o + n * (6.27 + e), l, -n), True, B, 1 if attache else 0)
        for k in range(5):
            q = o + l * ((k - 2) * 2.54)
            fil3(c, A[k], q - n * 2, q - n * 18, r=.55); fil3(c, B[k], q + n * (9.19 + e), q + n * (20 + e), r=.55)
            coul = '24' if k in (0, 4) else 'GND' if k in (1, 3) else 'D'
            if attache and k != 2:               # le + va vers le module B, la masse revient
                s = 1 if k in (0, 4) else -1
                for d in (-13, 15):
                    z = c.cylindre('Sens du courant', 0, 0, 1.15, 2.6, coul, r2=0)
                    z.matrix_world = Matrix.Translation(q + n * d) @ (n * s).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            if not vertical: c.texte(noms[k], cx + 22 + e, q.y, 1.9, .4, coul, 'LEFT')
        if vertical:
            for k, t in enumerate(('+', '–', 'D', '–', '+')): c.texte(t, cx + (k - 2) * 2.54, 22.5 + e, 2.4, .4, '24' if t == '+' else 'D' if t == 'D' else 'GND')
            c.texte('ATTACHÉS' if attache else 'ÉCARTÉS', cx, 36, 3)
            c.texte('Module du haut\nbroches à ressort', cx + 17, 8 + e, 2, a='LEFT'); c.texte('Module du bas\nplots plats', cx + 17, -7, 2, a='LEFT')
        else:
            c.texte('ATTACHÉS' if attache else 'ÉCARTÉS', cx - 40, cy, 3, a='LEFT')
            c.texte('côté LED', cx - 24, cy + 8.5, 1.7); c.texte('côté dos', cx - 24, cy - 8.5, 1.7)
            c.texte('Module A : plots plats', cx - 7, cy + 16.8, 2); c.texte('Module B : broches à ressort', cx + 7 + e, cy - 17, 2)
    if vertical:
        c.texte('Passage vertical : du module du bas au module du haut', -22, 48, 4, a='LEFT')
        c.texte('Coupe au milieu du contact, vue du dos. + : +24 V.  – : masse.  D : données.', -22, 42, 2.2, a='LEFT')
        c.texte("Les broches s'enfoncent de 1 mm sur 2,3 mm de course : le ressort garde le contact.\nLe courant se partage entre deux broches +24 V et revient par deux broches de masse : 0,9 A au plus par broche.", -22, -25, 2.2, a='LEFT')
        c.fin(-25, 107, -31, 53, 1800)
    else:
        c.texte("Passage horizontal : d'un module à son voisin", -42, 45, 4, a='LEFT')
        c.texte("Coupe vue de dessus. Les cinq broches sont rangées dans la profondeur du module.", -42, 39, 2.2, a='LEFT')
        c.texte("Au mur, le module descend de 8 mm\nvers l'arrière-plan de cette vue :\nchaque broche glisse dans sa voie\net ne touche que son plot.", 45, -30, 2.2, a='LEFT')
        c.texte('Mêmes cinq voies que\ndans le sens vertical,\n0,9 A au plus par broche.', 45, 14, 2.2, a='LEFT')
        c.fin(-45, 86, -52, 50, 1800)
    return c


A_FAIRE = {1: lambda: montage('Circuit 1 - En colonne', False), 2: lambda: montage('Circuit 2 - En ligne', True), 3: interieur,
           4: grille, 5: lambda: contact(True), 6: lambda: contact(False)}
circuits = [A_FAIRE[n]() for n in globals().get('SEULEMENT', A_FAIRE)]
result = {c.nom: c.controle() for c in circuits}
print(result)
