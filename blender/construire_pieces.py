"""PillarLed : reconstruit les pièces 3D dans Blender, puis le module assemblé
sans et avec le plexi sablé.

Pour le relancer : Blender > nouveau fichier > onglet Scripting > ouvrir ce
fichier > bouton lecture. Unité : 1 unité Blender = 1 mm.

Comment c'est fait : chaque pièce part d'un volume simple (la « base »), puis on
lui AJOUTE ou on lui RETIRE des volumes avec des modificateurs Booléen. Clique sur
une pièce et ouvre l'onglet clé à molette : la recette se lit de haut en bas. Les
volumes ajoutés ou retirés sont dans la collection « Volumes de construction ».

Les cotes viennent de modele-3d/attache-loquet et modele-3d/plexi-amovible.
"""
import bpy, bmesh, colorsys
from math import cos, sin, pi, radians, hypot, atan2
from mathutils import Matrix, Vector

AJOUTER, RETIRER = 'UNION', 'DIFFERENCE'
SEGMENTS = 96            # finesse des cercles
JEU = 0.3                # jeu autour du loquet
RACINE = 'PillarLed'

if RACINE in bpy.data.collections:
    raise RuntimeError("Ce fichier contient déjà les pièces. Ouvre un nouveau fichier avant de relancer.")

scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = 'MILLIMETERS'


# ---------- Collections ----------
def collection(nom, parent):
    c = bpy.data.collections.new(nom)
    parent.children.link(c)
    return c

racine = collection(RACINE, scene.collection)
C_PIECES = collection('1. Pièces séparées', racine)
C_SANS = collection('2. Assemblé SANS plexi', racine)
C_AVEC = collection('3. Assemblé AVEC plexi sablé', racine)
C_TEXTES = collection('Étiquettes', racine)
C_STUDIO = collection('Caméras et lumières', racine)
C_VOLUMES = collection('Volumes de construction', racine)


# ---------- Matières ----------
def matiere(nom, hexa, rugosite=0.55, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    c = [lin(int(hexa[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1]
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = rugosite
    p.inputs['Metallic'].default_value = metal
    m.diffuse_color = c
    return m

IVOIRE = matiere('PETG ivoire', 'efeae0')
SABLE = matiere('PETG sable', 'cfc3ab')
CORAIL = matiere('PETG corail', 'ff6b4a')
BLANC = matiere('PETG blanc', 'f7f7f4')
COQUE = matiere('Volume simplifié', 'b9b2a4')
ACIER = matiere('Acier', 'b9bdc3', 0.4, 0.5)
CIRCUIT = matiere('Circuit souple', '2a2c30', 0.5)

# Plexi sablé : il laisse passer la lumière, mais la rugosité la disperse.
PLEXI = matiere('Plexi sablé', 'f1f6f6', 0.55)
_p = PLEXI.node_tree.nodes['Principled BSDF']
_p.inputs['Transmission Weight'].default_value = 1.0
_p.inputs['IOR'].default_value = 1.49
if hasattr(PLEXI, 'use_raytrace_refraction'):
    PLEXI.use_raytrace_refraction = True

# LED : chaque LED a sa couleur, enregistrée dans l'attribut « couleur_led ».
LED = matiere('LED allumées', '55565a')
_n, _l = LED.node_tree.nodes, LED.node_tree.links
_a = _n.new('ShaderNodeAttribute')
_a.attribute_name = 'couleur_led'
_l.new(_a.outputs['Color'], _n['Principled BSDF'].inputs['Emission Color'])
_n['Principled BSDF'].inputs['Emission Strength'].default_value = 3.0


# ---------- Dessins 2D ----------
def rect(l, h, cx=0, cy=0):
    return [(cx - l / 2, cy - h / 2), (cx + l / 2, cy - h / 2), (cx + l / 2, cy + h / 2), (cx - l / 2, cy + h / 2)]

def arc(r, a0, a1, n, cx=0, cy=0):
    return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cy + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def cercle(r, cx=0, cy=0):
    return arc(r, 0, 360, SEGMENTS, cx, cy)[:-1]

def rect_arrondi(l, h, r, cx=0, cy=0):
    x, y = l / 2 - r, h / 2 - r
    pts = []
    for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        pts += arc(r, a, a + 90, 12, cx + sx * x, cy + sy * y)
    return pts

def secteur(r0, r1, demi_angle):
    """Morceau d'anneau, de part et d'autre de l'axe X."""
    return arc(r1, -demi_angle, demi_angle, 48) + arc(r0, demi_angle, -demi_angle, 48)


# ---------- Du dessin au volume ----------
PLANS = {'xy': lambda u, v, d: (u, v, d), 'xz': lambda u, v, d: (u, d, v), 'yz': lambda u, v, d: (d, u, v)}

def extruder(nom, plan, formes, d0, d1):
    """Donne une épaisseur, de d0 à d1, à des contours. Un couple (dehors, dedans) fait un anneau."""
    bm, p = bmesh.new(), PLANS[plan]
    for f in formes:
        dehors, dedans = f if isinstance(f, tuple) else (f, None)
        faces, boucles = [], []
        for contour in (dehors, dedans):
            if contour is None:
                continue
            a = [bm.verts.new(p(u, v, d0)) for u, v in contour]
            b = [bm.verts.new(p(u, v, d1)) for u, v in contour]
            n = len(a)
            faces += [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
            boucles.append((a, b))
        if dedans is None:
            faces += [bm.faces.new(boucles[0][0]), bm.faces.new(boucles[0][1])]
        else:
            for k in (0, 1):
                e, i_ = boucles[0][k], boucles[1][k]
                n = len(e)
                faces += [bm.faces.new((e[i], e[(i + 1) % n], i_[(i + 1) % n], i_[i])) for i in range(n)]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
    return vers_maillage(nom, bm)

def tourner(nom, profil):
    """Fait tourner un profil (rayon, hauteur) autour de l'axe Z. Il commence et finit sur l'axe."""
    bm = bmesh.new()
    haut, bas = bm.verts.new((0, 0, profil[0][1])), bm.verts.new((0, 0, profil[-1][1]))
    anneaux = [[bm.verts.new((r * cos(2 * pi * i / SEGMENTS), r * sin(2 * pi * i / SEGMENTS), z)) for i in range(SEGMENTS)] for r, z in profil[1:-1]]
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        bm.faces.new((haut, anneaux[0][i], anneaux[0][j]))
        bm.faces.new((bas, anneaux[-1][j], anneaux[-1][i]))
        for a, b in zip(anneaux, anneaux[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return vers_maillage(nom, bm)

def vers_maillage(nom, bm):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    return me


# ---------- Une pièce = une base + une recette ----------
PIECES = {}

def piece(nom, matieres, base, recette=(), retourner=False, note=''):
    """recette : liste de (AJOUTER ou RETIRER, nom, maillage).
    retourner : les fichiers du loquet ont le dos vers -Y. Ici l'avant est toujours vers -Y,
    donc on fait faire un demi-tour à ces pièces."""
    o = bpy.data.objects.new(nom, base)
    base.name = nom
    C_PIECES.objects.link(o)
    for m in matieres:
        base.materials.append(m)
    if retourner:
        base.transform(Matrix.Rotation(pi, 4, 'Z'))
    if recette:
        dossier = collection('Volumes : ' + nom, C_VOLUMES)
    for i, (op, etape, me) in enumerate(recette, 1):
        if retourner:
            me.transform(Matrix.Rotation(pi, 4, 'Z'))
        me.materials.append(matieres[0])
        v = bpy.data.objects.new(f'{nom} - {i:02d} {etape}', me)
        dossier.objects.link(v)
        v.parent = o                      # le volume suit la pièce quand on la déplace
        v.display_type = 'WIRE'
        v.hide_render = True
        mod = o.modifiers.new(f"{i:02d} {'Ajouter' if op == AJOUTER else 'Retirer'} : {etape}", 'BOOLEAN')
        mod.operation, mod.solver, mod.object = op, 'MANIFOLD', v      # « Exact » rate les faces collées
        mod.show_expanded = False
    if note:
        o['note'] = note
    PIECES[nom] = o
    return o


# ---------- 1. Les pièces de l'avant (plexi) ----------
piece('Plexi sablé', [PLEXI], extruder('b', 'xz', [rect_arrondi(159.6, 159.6, 0.5)], -13, -16),
      [(RETIRER, "Encoche pour l'ongle", extruder('v', 'xz', [cercle(8, 55, -84)], -12, -17))],
      note='Acheté. Découpe laser, 3 mm. Fichier stl/plexi-amovible/plexi.dxf')

# Quatre lames souples avec un bec de 0,8 mm, une par côté.
_lame = [(77.1, -12.5), (78.1, -12.5), (78.1, -5.8), (78.9, -4.6), (78.1, -3.4), (77.9, -2.5), (77.1, -2.5)]
piece('Cerclage à clips', [BLANC], extruder('b', 'xz', [(rect(160, 160), rect(153.4, 153.4))], -12, -13), [
    (RETIRER, "Encoche pour l'ongle", extruder('v', 'xz', [cercle(8, 55, -84)], -11.5, -13.5)),
    (AJOUTER, 'Clips gauche et droite', extruder('v', 'xy', [_lame, [(-x, y) for x, y in _lame]], -6, 6)),
    (AJOUTER, 'Clips haut et bas', extruder('v', 'yz', [[(y, x) for x, y in _lame], [(y, -x) for x, y in _lame]], -6, 6)),
], note='PETG blanc, 4 parois, 100 %. Collé au dos du plexi.')

piece('Cadre porte-plexi', [IVOIRE], extruder('b', 'xz', [(rect(160, 160), rect(156.8, 156.8))], 0, -12), [
    (RETIRER, 'Creux des clips', extruder('v', 'xz', [rect(1.4, 13, 78.5, 0), rect(1.4, 13, -78.5, 0), rect(13, 1.4, 0, 78.5), rect(13, 1.4, 0, -78.5)], -3.2, -6)),
], note='PETG, 3 parois, 100 %.')


# ---------- 2. Le panneau LED ----------
def panneau():
    leds = [(-75 + 10 * i, -75 + 10 * j) for j in range(16) for i in range(16)]
    me = extruder('b', 'xz', [rect(160, 160)] + [rect(5, 5, x, z) for x, z in leds], 0.4, 0)
    # Chaque volume a 8 sommets et 6 faces : le premier est le circuit, les autres sont les LED.
    for v in me.vertices:
        if v.index >= 8:
            v.co.y = 0.0 if v.co.y > 0.2 else -1.6
    couleurs = me.color_attributes.new('couleur_led', 'FLOAT_COLOR', 'CORNER')
    for f in me.polygons:
        k = f.index // 6
        c = (0, 0, 0)
        if k:
            f.material_index = 1
            x, z = leds[k - 1]
            r, a = hypot(x, z) / 80, atan2(z, x)
            onde = 0.5 + 0.5 * cos(r * 7.5 - 2 * a)      # une spirale
            c = colorsys.hsv_to_rgb((0.98 + 0.55 * r) % 1, 0.9, 0.04 + 0.96 * onde ** 2)
        for b in f.loop_indices:
            couleurs.data[b].color = (*c, 1)
    return me

piece('Panneau LED 16 x 16', [CIRCUIT, LED], panneau(), note='Acheté. WS2812B souple, 160 x 160 mm, 5 V.')


# ---------- 3. La coque et la fixation murale ----------
piece('Coque (volume simplifié)', [COQUE], extruder('b', 'xz', [rect(160.2, 160.2)], 0, -9.9), retourner=True,
      note="Bloc plein, pour l'épaisseur seulement. Ne pas imprimer : la vraie coque reste à dessiner.")

piece('Cadre arrière', [SABLE], extruder('b', 'xz', [(rect(159.8, 159.8), rect(154.6, 154.6))], -9.9, -23.9), [
    (RETIRER, 'Passage du bouton', extruder('v', 'xz', [rect(10.2, 4, 51.8, 78.6)], -16.7, -24.5)),
    (AJOUTER, 'Barres posées sur les crochets', extruder('v', 'xz', [rect(157, 6.2, 0, -46.6), rect(157, 6.2, 0, 35.4)], -19.3, -23.9)),
    (AJOUTER, 'Nervures', extruder('v', 'xz', [rect(157, 2.9, 0, -44.95), rect(157, 2.9, 0, 37.05)], -9.9, -23.9)),
    (AJOUTER, 'Guides et renforts', extruder('v', 'xz', [rect(3, 30, 51.9, -63.5), rect(3, 30, -51.9, -63.5), rect(3, 42, 59.5, 58), rect(3, 42, 26.5, 58)], -9.9, -23.9)),
    (AJOUTER, 'Verrou souple et bouton', extruder('v', 'xz', [[(48, 37), (48, 66.3), (46, 68.3), (46, 70), (48, 70), (48, 77), (47.2, 77), (47.2, 79.9), (49, 79.9), (50, 78.7), (51, 79.9), (52.8, 79.9), (52.8, 77), (51, 77), (51, 37)]], -17.2, -23.9)),
], retourner=True, note='PETG, 5 parois, 60 %. Bord arrière de la coque : ses deux barres se posent sur les crochets du dos.')

# Le loquet tourne autour d'un axe, en haut et à droite. En bas et à gauche, une fente reçoit celui du voisin.
_axes = [(0, 66.1), (66.1, 0)]
_voisins = [(0, -94.1), (-94.1, 0)]
_coins = [(67.9, 67.9), (-67.9, 67.9), (67.9, -67.9), (-67.9, -67.9)]
_crochet = lambda z: [(-24.5, z), (-14.5, z), (-14.5, z + 8.2), (-15.5, z + 9.2), (-19, z + 9.2), (-19, z + 6), (-24.5, z + 6)]
_deux = lambda f, xs: f(xs[0]) + f(xs[1])

def logement(axes):
    """Les volumes à retirer pour loger un loquet qui tourne (dos du module et pied)."""
    return [
        (RETIRER, 'Creux du loquet', extruder('v', 'xz', [cercle(24 + JEU, *a) for a in axes], -30, -37)),
        (RETIRER, 'Rainure de la griffe', extruder('v', 'xz', [(cercle(24 + JEU, *a), cercle(19 - JEU, *a)) for a in axes], -25.8, -37)),
        (RETIRER, "Moyeu, autour de l'axe", extruder('v', 'xz', [(cercle(11.5 + JEU, *a), cercle(4.5, *a)) for a in axes], -25.8, -37)),
        (RETIRER, 'Cran de rangement', extruder('v', 'xz', [cercle(1.3, x - (24.2 if x else 0), z - (24.2 if z else 0)) for x, z in axes], -25.8, -37)),
        (RETIRER, 'Avant-trou de la vis', extruder('v', 'xz', [cercle(1.3, *a) for a in axes], -24.8, -37)),
    ]

piece('Dos du module', [IVOIRE], extruder('b', 'xz', [rect(160.2, 160.2)], -24, -36), logement(_axes) + [
    (RETIRER, 'Fente du voisin, sous 3 mm', extruder('v', 'xz', [cercle(24 + JEU, *a) for a in _voisins], -30, -33)),
    (RETIRER, "Rainure où la griffe s'accroche", extruder('v', 'xz', [(cercle(24 + JEU, *a), cercle(19 - JEU, *a)) for a in _voisins], -25.8, -33)),
    (RETIRER, 'Cran du voisin', extruder('v', 'xz', [cercle(1.3, 0, -69.9), cercle(1.3, -69.9, 0)], -25.8, -33)),
    (RETIRER, 'Trous des vis du mur', extruder('v', 'xz', [cercle(2.25, *a) for a in _coins], -23, -37)),
    (RETIRER, 'Logement des têtes de vis', extruder('v', 'xz', [cercle(4.8, *a) for a in _coins], -23, -29)),
    (AJOUTER, 'Crochets de droite', extruder('v', 'yz', [_crochet(-56), _crochet(26)], 30, 50)),
    (AJOUTER, 'Crochets de gauche', extruder('v', 'yz', [_crochet(-56), _crochet(26)], -50, -30)),
    (AJOUTER, 'Dent du verrou', extruder('v', 'xz', [[(38, 70.3), (47.5, 70.3), (47.5, 71.3), (45, 73.8), (38, 73.8)]], -17.2, -24.5)),
], retourner=True, note='PETG, 4 parois, 25 %. Se visse au mur. Porte deux loquets.')


# ---------- 4. Le loquet et sa vis ----------
piece('Loquet tournant', [CORAIL], extruder('b', 'xy', [arc(24, -75, 75, 80) + arc(11.5, 75, 285, 60)], -5.7, -3.3), [
    (AJOUTER, 'Griffe en arc', extruder('v', 'xy', [secteur(19, 24, 75)], -9.8, -5.3)),
    (AJOUTER, 'Moyeu', extruder('v', 'xy', [cercle(11.5)], -9.8, -3.3)),
    (RETIRER, "Trou de l'axe", extruder('v', 'xy', [cercle(4.75)], -11, -5.7)),
    (AJOUTER, 'Bosse qui fait clic', extruder('v', 'xy', [cercle(1, 23.65)], -9.8, -3.3)),
    (RETIRER, 'Fente qui rend la bosse souple', extruder('v', 'xy', [secteur(21.5, 22.5, 25)], -11, -2)),
    (AJOUTER, 'Poignée', extruder('v', 'xy', [rect_arrondi(21, 8, 3)], -3.5, -0.4)),
    (RETIRER, 'Trou de la vis fraisée', tourner('v', [(0, 0.1), (3.7, 0.1), (1.7, -1.9), (1.7, -11), (0, -11)])),
], note='PETG, 5 parois, 100 %. Un demi-tour et la griffe passe sous la peau du voisin.')

piece('Vis M3 x 10', [ACIER], tourner('b', [(0, 0), (3, 0), (3, -0.2), (1.25, -1.95), (1.25, -10), (0, -10)]),
      note="Achetée. ISO 10642, tête fraisée. Sert d'axe au loquet. Filetage non dessiné.")


# ---------- 5. Le pied ----------
piece('Pied modulaire', [SABLE], extruder('b', 'xz', [rect(160.2, 56, 0, 52.1)], 0, -36), [
    (AJOUTER, 'Semelle', extruder('v', 'xy', [rect_arrondi(160.2, 210, 14, 0, -13)], 24.1, 38.1)),
] + logement([(0, 66.1)]) + [
    (RETIRER, 'Logement des deux fers plats', extruder('v', 'xy', [rect(150.6, 40.6, 0, -88), rect(150.6, 40.6, 0, 58)], 23, 34.3)),
], retourner=True, note='PETG, 4 parois, 20 %. Un pied par module posé au sol.')

piece('Fer plat (lest)', [ACIER], extruder('b', 'xy', [rect(150, 40)], 0, 10), note='Acheté. 40 x 10 mm, coupé à 150 mm. Deux par pied.')


# ---------- 6. Les copies assemblées ----------
# Un petit groupe Geometry Nodes recopie une pièce : si tu modifies la pièce, l'assemblage suit.
ng = bpy.data.node_groups.new('Copie de la pièce', 'GeometryNodeTree')
ng.is_modifier = True
_e = ng.interface.new_socket('Pièce', in_out='INPUT', socket_type='NodeSocketObject')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
_i, _o, _s = ng.nodes.new('NodeGroupInput'), ng.nodes.new('GeometryNodeObjectInfo'), ng.nodes.new('NodeGroupOutput')
_i.location, _s.location = (-250, 0), (250, 0)
_o.transform_space = 'ORIGINAL'
ng.links.new(_i.outputs[0], _o.inputs['Object'])
ng.links.new(_o.outputs['Geometry'], _s.inputs[0])

def copie(nom, source, col, matrice):
    o = bpy.data.objects.new(nom, bpy.data.meshes.new(nom))
    col.objects.link(o)
    m = o.modifiers.new('Copie de la pièce', 'NODES')
    m.node_group = ng
    if hasattr(m, 'properties'):          # Blender 5.2 et plus
        getattr(m.properties.inputs, _e.identifier).value = PIECES[source]
    else:
        m[_e.identifier] = PIECES[source]
    o.matrix_world = matrice
    return o

DEMI_TOUR = Matrix.Rotation(pi, 4, 'Z')

def pose_loquet(x, z, vers, recul=0):
    """Place l'axe du loquet dans le dos. vers : où pointe la griffe, vu dans les cotes d'origine."""
    ax, az = Vector((vers[0], 0, vers[1])), Vector((0, -1, 0))
    m = Matrix((ax, az.cross(ax), az)).transposed().to_4x4()
    m.translation = (x, -36 + recul, z)
    return DEMI_TOUR @ m

def assembler(col, suffixe, x, plexi):
    pied = Matrix.Translation((x, 0, -24.1))              # la semelle touche le sol, z = 0
    module = Matrix.Translation((x, 0, 136.1))            # le module est posé sur le pied
    avant = module @ Matrix.Translation((0, -0.4, 0))     # épaisseur du circuit LED
    n = lambda t: f'{t} ({suffixe})'
    copie(n('Pied'), 'Pied modulaire', col, pied)
    for i, y in enumerate((88, -58), 1):
        copie(n(f'Fer plat {i}'), 'Fer plat (lest)', col, pied @ Matrix.Translation((0, y, 24.2)))
    copie(n('Loquet du pied, fermé'), 'Loquet tournant', col, pied @ pose_loquet(0, 66.1, (0, 1)))
    copie(n('Vis du pied'), 'Vis M3 x 10', col, pied @ pose_loquet(0, 66.1, (0, 1), 0.4))
    copie(n('Dos'), 'Dos du module', col, module)
    for t, px, pz, vers in (('haut', 0, 66.1, (0, -1)), ('côté', 66.1, 0, (-1, 0))):
        copie(n(f'Loquet {t}, rangé'), 'Loquet tournant', col, module @ pose_loquet(px, pz, vers))
        copie(n(f'Vis {t}'), 'Vis M3 x 10', col, module @ pose_loquet(px, pz, vers, 0.4))
    copie(n('Cadre arrière'), 'Cadre arrière', col, module)
    copie(n('Coque'), 'Coque (volume simplifié)', col, module)
    copie(n('Panneau LED'), 'Panneau LED 16 x 16', col, avant)
    copie(n('Cadre porte-plexi'), 'Cadre porte-plexi', col, avant)
    if plexi:
        copie(n('Cerclage à clips'), 'Cerclage à clips', col, avant)
        copie(n('Plexi sablé'), 'Plexi sablé', col, avant @ Matrix.Translation((0, -0.05, 0)))     # film de colle

assembler(C_SANS, 'sans plexi', -620, False)
assembler(C_AVEC, 'avec plexi', -390, True)


# ---------- 7. Étaler les pièces et les nommer ----------
def etiquette(texte, x, y, z, taille=11):
    c = bpy.data.curves.new(texte, 'FONT')
    c.body, c.size, c.align_x = texte, taille, 'CENTER'
    o = bpy.data.objects.new('Texte : ' + texte, c)
    o.location, o.rotation_euler = (x, y, z), (pi / 2, 0, 0)
    c.materials.append(TEXTE)
    C_TEXTES.objects.link(o)

TEXTE = matiere('Texte', 'f3efe6', 0.8)
X, DOS = Matrix.Rotation(pi / 2, 4, 'X'), Matrix.Rotation(pi, 4, 'Z')
NUL = Matrix.Identity(4)
grille = [
    [('Plexi sablé', NUL), ('Cerclage à clips', NUL), ('Cadre porte-plexi', NUL), ('Panneau LED 16 x 16', NUL), ('Coque (volume simplifié)', NUL), ('Cadre arrière', NUL)],
    [('Dos du module', DOS), ('Loquet tournant', X), ('Vis M3 x 10', X), ('Pied modulaire', DOS), ('Fer plat (lest)', X)],
]
for ligne, contenu in enumerate(grille):
    for k, (nom, rot) in enumerate(contenu):
        x, z = k * 215, 90 + (1 - ligne) * 235
        PIECES[nom].matrix_world = Matrix.Translation((x, 0, z - (52 if nom.startswith('Pied') else 0))) @ rot
        etiquette(nom, x, -120, z - 108, 13)
etiquette('SANS plexi', -620, -110, 6, 16)
etiquette('AVEC plexi sablé', -390, -110, 6, 16)


# ---------- 8. Caméras et lumières ----------
def camera(nom, position, cible, focale):
    c = bpy.data.cameras.new(nom)
    c.lens, c.clip_start, c.clip_end = focale, 1, 20000
    o = bpy.data.objects.new(nom, c)
    o.location = position
    o.rotation_euler = (Vector(cible) - Vector(position)).to_track_quat('-Z', 'Y').to_euler()
    C_STUDIO.objects.link(o)
    return o

camera('Caméra pièces', (537, -2200, 420), (537, 0, 200), 58)
scene.camera = camera('Caméra assemblé', (-760, -900, 330), (-505, 0, 105), 60)
camera('Caméra dos', (-250, 900, 330), (-505, 0, 105), 60)

for nom, force, angles in (('Soleil principal', 2.6, (50, 0, -35)), ('Soleil arrière', 2.0, (-55, 0, 25))):
    s = bpy.data.lights.new(nom, 'SUN')
    s.energy, s.angle = force, radians(20)
    o = bpy.data.objects.new(nom, s)
    o.rotation_euler = [radians(a) for a in angles]
    C_STUDIO.objects.link(o)

monde = scene.world or bpy.data.worlds.new('Monde')
scene.world = monde
monde.use_nodes = True
for n in monde.node_tree.nodes:
    if n.type == 'BACKGROUND':
        n.inputs[0].default_value, n.inputs[1].default_value = (0.06, 0.08, 0.085, 1), 1.0

scene.render.engine = 'CYCLES'
scene.cycles.samples = 128
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
if hasattr(scene.eevee, 'use_raytracing'):
    scene.eevee.use_raytracing = True

# Les volumes de construction restent disponibles, mais cachés : coche la collection pour les voir.
def couche(nom, depuis):
    for c in depuis.children:
        if c.name == nom:
            return c
        t = couche(nom, c)
        if t:
            return t
couche('Volumes de construction', bpy.context.view_layer.layer_collection).exclude = True
