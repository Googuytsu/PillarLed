"""PillarLed : met les modules en scène dans un salon et sur la petite scène d'un club dans un squat.

À lancer sans interface, depuis le dossier PillarLed :
    blender -b --python blender/mises_en_scene.py

Il lit les pièces dans pillarled-pieces.blend, sans y toucher, et crée
pillarled-mises-en-scene.blend. Le salon utilise les décors téléchargés dans
blender/assets, qui ne sont pas sur GitHub. Sans eux, mettre la variable SEULEMENT=club
pour ne créer que le club. Unité : le mètre.
"""
import bpy, bmesh, colorsys, glob, os, random, sys, tempfile
from math import pi, sin, cos, radians, hypot, atan2
from mathutils import Matrix, Vector

ICI = os.environ.get('PILLARLED_BLENDER') or os.path.dirname(os.path.abspath(__file__))
SORTIE = os.environ.get('PILLARLED_SORTIE') or os.path.join(ICI, 'pillarled-mises-en-scene.blend')
PAS = 0.1602                       # côté d'un module
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
salon = bpy.context.scene
salon.name = 'Salon'
club = bpy.data.scenes.new('Club dans un squat')


# ---------- 1. Récupérer les pièces, en mètres ----------
NOMS = ['Dos du module', 'Cadre arrière', 'Coque (volume simplifié)', 'Cadre porte-plexi', 'Panneau LED 16 x 16',
        'Cerclage à clips', 'Plexi sablé', 'Loquet tournant', 'Vis M3 x 10', 'Pied modulaire', 'Pied (sans plexi).001']
with bpy.data.libraries.load(os.path.join(ICI, 'pillarled-pieces.blend'), link=False) as (src, dst):
    dst.objects = [n for n in NOMS if n in src.objects]
for o in dst.objects:
    salon.collection.objects.link(o)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
MM = Matrix.Scale(0.001, 4)
M = {}
for o in dst.objects:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
    me.transform(MM)
    me.name = o.name
    M[o.name] = me
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

def souder(nom, morceaux):
    """Réunit plusieurs maillages en un seul. morceaux : (maillage, décalage y en m)."""
    objs = []
    for me, dy in morceaux:
        o = bpy.data.objects.new(nom, me.copy())
        o.data.transform(Matrix.Translation((0, dy, 0)))
        salon.collection.objects.link(o)
        objs.append(o)
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    me = objs[0].data
    bpy.data.objects.remove(objs[0])
    me.name = nom
    return me

AV = -0.0004
CORPS = souder('Module sans plexi', [(M['Dos du module'], 0), (M['Cadre arrière'], 0), (M['Coque (volume simplifié)'], 0), (M['Cadre porte-plexi'], AV)])
FACE = souder('Face avec plexi sablé', [(M['Cerclage à clips'], AV), (M['Plexi sablé'], AV - 0.00005)])
PIED_LARGE = M['Pied modulaire']
PIED_ETROIT = M.get('Pied (sans plexi).001', PIED_LARGE)      # le pied affiné à la main


# ---------- 2. Outils ----------
def coll(nom, parent):
    c = bpy.data.collections.new(nom)
    parent.children.link(c)
    return c

def poser(nom, me, col, mat=Matrix.Identity(4)):
    o = bpy.data.objects.new(nom, me)
    col.objects.link(o)
    o.matrix_world = mat
    return o

def lin(h):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))

def mat(nom, hexa, rug=0.6, metal=0.0, lum=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*lin(hexa), 1)
    p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rug, metal
    if lum:
        p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (*lin(hexa), 1), lum
    m.diffuse_color = (*lin(hexa), 1)
    return m

def boites(nom, liste, matiere, col, m=Matrix.Identity(4), arrondi=0.0):
    """liste : (centre x, y, z, taille x, y, z)."""
    bm = bmesh.new()
    for x, y, z, a, b, c in liste:
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((a, b, c, 1)))
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me); bm.free()
    me.materials.append(matiere)
    o = poser(nom, me, col, m)
    if arrondi:
        b = o.modifiers.new('Arêtes', 'BEVEL')
        b.width, b.segments = arrondi, 2
    return o

def cylindres(nom, liste, matiere, col, m=Matrix.Identity(4)):
    """liste : (départ, arrivée, rayon début, rayon fin)."""
    bm = bmesh.new()
    for a, b, r0, r1 in liste:
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=r0, radius2=r1, depth=(b - a).length, matrix=Matrix.Translation((a + b) / 2) @ q)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    me.materials.append(matiere)
    return poser(nom, me, col, m)

def cable(nom, pts, rayon, matiere, col):
    c = bpy.data.curves.new(nom, 'CURVE')
    c.dimensions, c.bevel_depth = '3D', rayon
    s = c.splines.new('NURBS')
    s.points.add(len(pts) - 1)
    for p, v in zip(s.points, pts):
        p.co = (*v, 1)
    s.use_endpoint_u = True
    c.materials.append(matiere)
    return poser(nom, c, col)

def camera(nom, pos, cible, focale, sc, col, nettete=None, ouverture=2.8):
    c = bpy.data.cameras.new(nom)
    c.lens, c.clip_start, c.clip_end = focale, 0.02, 200
    if nettete:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, (Vector(nettete) - Vector(pos)).length, ouverture
    o = poser(nom, c, col, Matrix.Translation(pos) @ (Vector(cible) - Vector(pos)).to_track_quat('-Z', 'Y').to_matrix().to_4x4())
    sc.camera = o
    return o

def lampe(nom, genre, pos, cible, force, couleur, col, **k):
    l = bpy.data.lights.new(nom, genre)
    l.energy, l.color = force, couleur
    for a, v in k.items():
        setattr(l, a, v)
    return poser(nom, l, col, Matrix.Translation(pos) @ (Vector(cible) - Vector(pos)).to_track_quat('-Z', 'Y').to_matrix().to_4x4())


# ---------- 3. Une installation PillarLed ----------
def loquet(x, z, vers, recul=0):
    ax, az = Vector((vers[0], 0, vers[1])), Vector((0, -1, 0))
    m = Matrix((ax, az.cross(ax), az)).transposed().to_4x4()
    m.translation = (x, -0.036 + recul, z)
    return Matrix.Rotation(pi, 4, 'Z') @ m

def installation(nom, cases, preset, col, origine, led, plexi=False, pied=None):
    """cases : (colonne, rangée) à partir du bas gauche, vu de face. preset(x, z, u) donne la couleur
    d'une LED, avec x et z en mètres depuis le centre. L'image est donc continue d'un module à l'autre."""
    c = coll(nom, col)
    cases = set(cases)
    xs, zs = [i for i, _ in cases], [j for _, j in cases]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    bas = 0.0561 if pied else 0
    for i, j in sorted(cases):
        n = f'{nom} {i + 1}-{j + 1}'
        lx = (i - cx) * PAS
        lz = (j - min(zs) + 0.5) * PAS + bas if pied else (j - cz) * PAS
        m = origine @ Matrix.Translation((lx, 0, lz))
        poser(n + ' corps', CORPS, c, m)
        if plexi:
            poser(n + ' plexi', FACE, c, m)
        me = M['Panneau LED 16 x 16'].copy()
        me.materials[1] = led
        att = me.color_attributes['couleur_led'].data
        for f in me.polygons:
            k = f.index // 6 - 1
            if k >= 0:
                x, z = (i - cx) * PAS + (-75 + 10 * (k % 16)) / 1000, (j - cz) * PAS + (-75 + 10 * (k // 16)) / 1000
                rvb = preset(x, z)
                for b in f.loop_indices:
                    att[b].color = (*rvb, 1)
        poser(n + ' LED', me, c, m @ Matrix.Translation((0, AV, 0)))
        # Les loquets se ferment seulement là où il y a un voisin.
        for px, pz, voisin, dehors in ((0, 0.0661, (i, j + 1), (0, 1)), (0.0661, 0, (i - 1, j), (1, 0))):
            s = 1 if voisin in cases else -1
            poser(n + ' loquet', M['Loquet tournant'], c, m @ loquet(px, pz, (s * dehors[0], s * dehors[1])))
            poser(n + ' vis', M['Vis M3 x 10'], c, m @ loquet(px, pz, dehors, 0.0004))
        if pied and j == min(zs):
            p = origine @ Matrix.Translation((lx, 0, -0.0241))
            poser(n + ' pied', pied, c, p)
            poser(n + ' loquet du pied', M['Loquet tournant'], c, p @ loquet(0, 0.0661, (0, 1)))
            poser(n + ' vis du pied', M['Vis M3 x 10'], c, p @ loquet(0, 0.0661, (0, 1), 0.0004))
    return c

def matiere_led(nom, force):
    m = M['Panneau LED 16 x 16'].materials[1].copy()
    m.name = nom
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = force
    return m

anneau = lambda n: [(i, j) for i in range(n) for j in range(n) if i in (0, n - 1) or j in (0, n - 1)]
hsv = lambda h, s, v: colorsys.hsv_to_rgb(h % 1, s, max(0, min(1, v)))

def orbite(teinte, etendue, bras, rayon):
    def f(x, z):
        r, a = hypot(x, z) / rayon, atan2(z, x)
        o = 0.5 + 0.5 * cos(bras * a - 4 * r)
        vif = hsv(teinte + etendue * (0.5 + 0.5 * sin(a + 0.6)), 0.95, 1)
        fond = hsv(0.58, 0.95, 0.22)
        w = o ** 2
        return tuple(w * p + (1 - w) * q for p, q in zip(vif, fond))
    return f

def ambiance(x, z):
    o = 0.5 + 0.5 * sin(7 * x + 3 * sin(5 * z) + 1)
    p = 0.5 + 0.5 * sin(6 * z - 4 * x)
    return hsv(0.94 + 0.10 * o, 0.95, 0.15 + 0.75 * p * o + 0.12 * o)

def barres(graine, hauteur):
    rnd = random.Random(graine)
    niveaux = [rnd.uniform(0.45, 1) for _ in range(8)]
    def f(x, z):
        k = int((x + 0.08) / 0.02)
        h = (z + hauteur / 2) / hauteur
        n = niveaux[max(0, min(7, k))]
        return hsv(0.52 + 0.42 * h, 0.95, 1.0 if h < n else 0.0)
    return f


# ---------- 4. Le salon ----------
def alleger(limite=2048):
    """Réduit les grandes images des décors, pour garder un fichier léger."""
    d = tempfile.mkdtemp()
    for i in list(bpy.data.images):
        if i.source != 'FILE' or max(i.size) <= limite or i.file_format == 'HDR':
            continue
        e = limite / max(i.size)
        i.scale(int(i.size[0] * e), int(i.size[1] * e))
        ch = os.path.join(d, bpy.path.clean_name(i.name) + '.jpg')
        i.file_format = 'JPEG'
        i.save(filepath=ch, quality=90)
        n = bpy.data.images.load(ch)
        n.colorspace_settings.name = i.colorspace_settings.name
        n.pack()
        nom = i.name
        i.user_remap(n)
        bpy.data.images.remove(i)
        n.name = nom

def importer(motif, exclure=()):
    ch = glob.glob(os.path.join(ICI, 'assets', motif))
    if not ch:
        raise RuntimeError(f'Décor absent : blender/assets/{motif}')
    with bpy.data.libraries.load(ch[0], link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n not in exclure]
        dst.worlds = list(src.worlds)
    return [o for o in dst.objects if o], [w for w in dst.worlds if w]

def faire_salon():
    sc = salon
    piece, decor, studio = coll('Pièce', sc.collection), coll('Meubles', sc.collection), coll('Caméras du salon', sc.collection)
    modules = coll('PillarLed, salon', sc.collection)
    objs, mondes = importer('scenes/kyra*/*.blend', ('Camera', 'Camera.001', 'Camera.002', 'wall.picture', 'radiator'))
    for o in objs:
        piece.objects.link(o)
    sc.world = next((w for w in mondes if w.name == 'World.001'), mondes[0])
    # Soirée : la lumière du dehors est réduite.
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            for l in list(n.inputs['Strength'].links):
                sc.world.node_tree.links.remove(l)
            n.inputs['Strength'].default_value = 0.4
    objs, _ = importer('models/living-room-set*/*.blend', ('LG monitor', 'support', 'tv legs'))
    vide = next(o for o in objs if o.type == 'EMPTY')
    for o in objs:
        decor.objects.link(o)
    bpy.context.view_layer.update()
    # Le canapé fait face au mur ; le meuble bas de la télé n'est pas utilisé.
    vide.matrix_world = Matrix.Translation((0.75, -0.85, 0.001)) @ Matrix.Rotation(pi / 2, 4, 'Z') @ vide.matrix_world
    for o in objs:
        if o.type == 'MESH' and (o.name.startswith(('Black Wooden', 'Drawer', 'drawer', 'Furniture'))):
            bpy.data.objects.remove(o)
    led_d, led_n = matiere_led('LED, salon sous plexi', 4), matiere_led('LED, salon', 3.5)
    face = Matrix.Rotation(pi / 2, 4, 'Z')                       # l'avant regarde vers le canapé
    # Un tableau lumineux au mur, sous plexi sablé : ambiance douce.
    installation('Tableau mural', [(i, j) for i in range(6) for j in range(4)], ambiance, modules, Matrix.Translation((-1.68, 0.14, 1.5)) @ face, led_d, plexi=True)
    # Un petit 2 x 2 sans plexi, posé sur la banquette en marbre, sur le pied étroit.
    installation('Carré 2 x 2 posé', [(i, j) for i in range(2) for j in range(2)], orbite(0.90, 0.14, 2, 0.16), modules,
                 Matrix.Translation((-1.37, 1.35, 0.152)) @ Matrix.Rotation(pi / 2 - 0.25, 4, 'Z'), led_n, pied=PIED_ETROIT)
    lampe('Plafond, très doux', 'AREA', (2.5, 0.5, 2.7), (2.5, 0.5, 0), 40, (1, 0.72, 0.45), studio, size=3)
    lampe('Lampadaire', 'POINT', (-0.63, -2.26, 0.85), (-0.63, -2.26, 0), 18, (1, 0.7, 0.42), studio, shadow_soft_size=0.1)
    camera('Salon, détail', (1.0, 2.3, 0.95), (-1.6, 0.68, 0.98), 29, sc, studio, (-1.35, 1.3, 0.4), 5.6)
    camera('Salon, vue du canapé', (6.0, -1.7, 1.62), (-0.9, 0.42, 0.95), 35, sc, studio)


# ---------- 5. Le club dans un squat ----------
def beton(nom, clair, sombre, echelle, rug=(0.45, 0.9), relief=0.25):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n['Principled BSDF']
    t, g, f = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexNoise'), n.new('ShaderNodeTexNoise')
    g.inputs['Scale'].default_value, g.inputs['Detail'].default_value = echelle, 9
    f.inputs['Scale'].default_value, f.inputs['Detail'].default_value = echelle * 14, 5
    r, q, b = n.new('ShaderNodeValToRGB'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeBump')
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.32, 0.7
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*lin(sombre), 1), (*lin(clair), 1)
    q.inputs['From Min'].default_value, q.inputs['From Max'].default_value = 0.35, 0.65
    q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = rug
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = relief, 0.01
    for x in (g, f):
        l.new(t.outputs['Object'], x.inputs['Vector'])
    l.new(g.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Base Color'])
    l.new(g.outputs[0], q.inputs[0]); l.new(q.outputs[0], p.inputs['Roughness'])
    l.new(f.outputs[0], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
    return m

def briques(nom, axe):
    """Brique usée, avec des restes de peinture blanche. axe : direction du mur, 'x' ou 'y'."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n['Principled BSDF']
    t, sep, com = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeCombineXYZ')
    l.new(t.outputs['Object'], sep.inputs[0])
    l.new(sep.outputs['X' if axe == 'x' else 'Y'], com.inputs[0]); l.new(sep.outputs['Z'], com.inputs[1])
    b = n.new('ShaderNodeTexBrick')
    b.inputs['Scale'].default_value, b.inputs['Mortar Size'].default_value = 1, 0.006
    b.inputs['Brick Width'].default_value, b.inputs['Row Height'].default_value = 0.23, 0.075
    b.inputs['Color1'].default_value, b.inputs['Color2'].default_value = (*lin('7a3f2e'), 1), (*lin('4e2a22'), 1)
    b.inputs['Mortar'].default_value = (*lin('6d665d'), 1)
    l.new(com.outputs[0], b.inputs['Vector'])
    g, r, x = n.new('ShaderNodeTexNoise'), n.new('ShaderNodeValToRGB'), n.new('ShaderNodeMix')
    g.inputs['Scale'].default_value, g.inputs['Detail'].default_value = 1.6, 12
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.5, 0.56
    x.data_type = 'RGBA'
    coul = [s for s in x.inputs if s.type == 'RGBA']
    coul[1].default_value = (*lin('a39c8f'), 1)
    l.new(t.outputs['Object'], g.inputs['Vector']); l.new(g.outputs[0], r.inputs[0]); l.new(r.outputs[0], x.inputs[0])
    l.new(b.outputs['Color'], coul[0])
    l.new([s for s in x.outputs if s.type == 'RGBA'][0], p.inputs['Base Color'])
    bu = n.new('ShaderNodeBump')
    bu.invert = True
    bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = 0.8, 0.008
    l.new(b.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.85
    return m

def personnage(nom, pos, angle, vetements, col, bras='bas', taille=1.75, casque=False, penche=0.0):
    """Silhouette simple : un squelette épaissi, puis lissé."""
    k = taille / 1.75
    r = random.Random(nom)
    j = lambda a: r.uniform(-a, a)
    P = [(0, 0, 0.98), (0, 0, 1.2), (0, -penche * 0.5, 1.42), (0, -penche * 0.8, 1.52),
         (-0.18, -penche * 0.5, 1.42), (0.18, -penche * 0.5, 1.42),
         (-0.1, 0, 0.92), (0.1, 0, 0.92), (-0.12 + j(.02), -0.04 + j(.05), 0.5), (0.12 + j(.02), -0.04 + j(.05), 0.5),
         (-0.14, 0.03, 0.08), (0.14, 0.03, 0.08), (-0.15, -0.12, 0.04), (0.15, -0.12, 0.04)]
    if bras == 'haut':
        P += [(-0.27 + j(.05), -0.08, 1.62 + j(.06)), (0.27 + j(.05), -0.08, 1.62 + j(.06)), (-0.2 + j(.1), -0.14 + j(.08), 1.9 + j(.07)), (0.2 + j(.1), -0.14 + j(.08), 1.9 + j(.07))]
    elif bras == 'un':
        P += [(-0.26, 0.02, 1.16), (0.27, -0.08, 1.64), (-0.22, -0.18, 1.0), (0.2 + j(.1), -0.16, 1.92 + j(.05))]
    elif bras == 'platines':
        P += [(-0.3, -0.12, 1.2), (0.3, -0.12, 1.2), (-0.24, -0.42, 1.12), (0.2, -0.42, 1.12)]
    else:
        P += [(-0.26, 0.03, 1.15), (0.26, 0.03, 1.15), (-0.25, -0.16 + j(.08), 0.95 + j(.1)), (0.25, -0.16 + j(.08), 0.95 + j(.1))]
    E = [(0, 1), (1, 2), (2, 3), (2, 4), (2, 5), (0, 6), (0, 7), (6, 8), (7, 9), (8, 10), (9, 11), (10, 12), (11, 13), (4, 14), (5, 15), (14, 16), (15, 17)]
    R = [.14, .13, .12, .055, .07, .07, .1, .1, .065, .065, .045, .045, .04, .04, .045, .045, .032, .032]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(P, E, [])
    o = bpy.data.objects.new(nom, me)
    col.objects.link(o)
    s = o.modifiers.new('Épaisseur', 'SKIN')
    for v, ra in zip(me.skin_vertices[0].data, R):
        v.radius = (ra * 1.1, ra * 0.85) if ra > 0.1 else (ra, ra)
    me.skin_vertices[0].data[0].use_root = True
    d = o.modifiers.new('Lissage', 'SUBSURF')
    d.levels = d.render_levels = 2
    s.use_smooth_shade = True
    me.materials.append(vetements)
    o.matrix_world = Matrix.Translation(pos) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Scale(k, 4)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1, matrix=Matrix.Translation((0, -penche - 0.015, 1.655)) @ Matrix.Diagonal((0.078, 0.098, 0.12, 1)))
    peau = len(bm.faces)
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1, matrix=Matrix.Translation((0, -penche + 0.008, 1.675)) @ Matrix.Diagonal((0.09, 0.104, 0.118, 1)))
    if casque:
        for x in (-0.095, 0.095):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.045, radius2=0.045, depth=0.04, matrix=Matrix.Translation((x, -penche, 1.65)) @ Matrix.Rotation(pi / 2, 4, 'Y'))
    t = bpy.data.meshes.new(nom + ', tête')
    bm.to_mesh(t); bm.free()
    t.materials.append(PEAU[r.randrange(3)]); t.materials.append(CHEVEUX)
    for f in t.polygons:
        f.use_smooth = True
        f.material_index = int(f.index >= peau)
    # Les cheveux laissent le visage dégagé.
    h = poser(nom + ', tête', t, col, o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(t); bm.faces.ensure_lookup_table()
    limite = peau + 24 * 16
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if peau <= f.index < limite and f.calc_center_median().y < -penche - 0.035 and f.calc_center_median().z < 1.73], context='FACES')
    bm.to_mesh(t); bm.free()
    return o

def faire_club():
    global PEAU, CHEVEUX
    sc = club
    C = sc.collection
    murs, plateau, son, public, lum, modules = [coll(n, C) for n in ('Squat', 'Scène en palettes', 'DJ et sono', 'Public', 'Lumières et caméras', 'PillarLed, club')]
    PEAU = [mat('Peau 1', 'c98f6c'), mat('Peau 2', '7a4a30'), mat('Peau 3', 'e0b094')]
    CHEVEUX = mat('Cheveux', '14100e', 0.95)
    noir, gris, acier = mat('Noir mat', '0d0d0f', 0.7), mat('Plastique gris', '26282c', 0.4), mat('Acier brut', '6b6f73', 0.4, 0.9)
    rouille, bois, ply = beton('Métal rouillé', '6e3a22', '2b1c16', 6), beton('Bois de palette', '8f6b45', '4d3520', 5, (.7, .95)), beton('Contreplaqué', '5b4630', '2a2018', 3, (.5, .9))
    sol, plafond = beton('Sol en béton', '4b4a48', '1c1b1b', 0.9, (0.12, 0.75), 0.15), beton('Plafond', '3c3a38', '1d1c1b', 1.2)
    L, P, H = 7.6, 9.0, 3.5
    boites('Sol', [(0, -P / 2, -0.05, L, P, 0.1)], sol, murs)
    boites('Plafond', [(0, -P / 2, H + 0.05, L, P, 0.1)], plafond, murs)
    boites('Mur du fond', [(0, 0.1, H / 2, L, 0.2, H)], briques('Briques, fond', 'x'), murs)
    cote = briques('Briques, côtés', 'y')
    boites('Murs de côté', [(-L / 2 - 0.1, -P / 2, H / 2, 0.2, P, H), (L / 2 + 0.1, -P / 2, H / 2, 0.2, P, H)], cote, murs)
    boites('Mur derrière le public', [(0, -P - 0.1, H / 2, L, 0.2, H)], briques('Briques, entrée', 'x'), murs)
    # Structure et tuyaux apparents
    boites('Poutrelles', [b for y in (-1.6, -4.2, -6.8) for b in ((0, y, H - 0.02, L, 0.16, 0.02), (0, y, H - 0.13, L, 0.02, 0.2), (0, y, H - 0.24, L, 0.16, 0.02))], rouille, murs)
    boites('Poteaux', [b for x in (-3.1, 3.1) for b in ((x, -4.2, H / 2, 0.02, 0.16, H), (x - 0.08, -4.2, H / 2, 0.02, 0.16, H), (x + 0.08, -4.2, H / 2, 0.02, 0.16, H))], rouille, murs)
    cylindres('Tuyaux', [((-3.55, -0.15, 0), (-3.55, -0.15, H), .05, .05), ((-3.4, -0.12, 0), (-3.4, -0.12, H), .025, .025),
                         ((3.5, 0, H - 0.4), (3.5, -P, H - 0.4), .07, .07), ((-L / 2, -0.12, 3.12), (L / 2, -0.12, 3.12), .035, .035)], rouille, murs)
    cylindres('Bidons', [((3.25, -2.2, 0), (3.25, -2.2, .88), .29, .29), ((-3.3, -2.7, 0), (-3.3, -2.7, .88), .29, .29)], mat('Bidon bleu', '1f4a66', 0.45, 0.3), murs)
    # Tags peints à la main
    police = next((p for p in (r'C:\Windows\Fonts\Inkfree.ttf', r'C:\Windows\Fonts\segoescb.ttf') if os.path.exists(p)), None)
    for t, x, z, h, a, c in (('ON DANSE ICI', -2.35, 2.62, .36, .06, 'e8e2d0'), ('pas de patron', 2.45, 2.55, .3, -.05, 'd9432c'), ('RÊVE', 2.75, 1.75, .5, .12, '39b7a8'), ('ouvert', -2.9, 1.95, .34, -.1, 'e6b325')):
        cu = bpy.data.curves.new(t, 'FONT')
        cu.body, cu.size, cu.align_x, cu.offset = t, h, 'CENTER', 0.008
        if police:
            cu.font = bpy.data.fonts.load(police, check_existing=True)
        cu.materials.append(mat('Peinture ' + t, c, 0.7))
        o = poser('Tag : ' + t, cu, murs, Matrix.Translation((x, -0.004, z)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(pi / 2, 4, 'X'))
        me = bpy.data.meshes.new_from_object(o)                # la police n'est pas gardée dans le fichier
        bpy.data.objects.remove(o); poser('Tag : ' + t, me, murs, Matrix.Translation((x, -0.004, z)) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(pi / 2, 4, 'X'))
    for f in list(bpy.data.fonts):
        if not f.users:
            bpy.data.fonts.remove(f)

    # Scène : deux couches de palettes et une plaque de bois
    def palette(x, y, z):
        b = [(x, y + d, z + .011, 1.2, .1, .022) for d in (-.35, 0, .35)] + [(x + a, y + d, z + .061, .1, .1, .078) for a in (-.55, 0, .55) for d in (-.35, 0, .35)]
        return b + [(x, y + d, z + .133, 1.2, .1, .022) for d in (-.35, -.21, -.07, .07, .21, .35)] + [(x + a, y, z + .111, .1, .8, .022) for a in (-.55, 0, .55)]
    boites('Palettes', [q for x in (-1.22, 0, 1.22) for y in (-.45, -1.27) for z in (0, .145) for q in palette(x, y, z)], bois, plateau, arrondi=0.002)
    Z = 0.307
    boites('Plancher', [(x, -.86, .2985, 1.215, 1.68, .017) for x in (-1.22, 0, 1.22)], ply, plateau, arrondi=0.002)

    # Table du DJ : une planche sur des caisses, un drap noir devant
    boites('Caisses', [(x, -1.2, Z + .15 + k * .3, .42, .34, .285) for x in (-.62, .62) for k in range(3)], mat('Caisse de bière', '8a1f1a', .5), son, arrondi=0.012)
    boites('Planche', [(0, -1.2, Z + .92, 1.75, .6, .035)], ply, son, arrondi=0.003)
    T = Z + .9375
    bm = bmesh.new()
    n = 120
    v = [[bm.verts.new((-.875 + 1.75 * i / n, -1.515 - .012 * sin(i * .9) * (1 - h) - .006 * sin(i * .37), T - .02 - (1 - h) * .72)) for i in range(n + 1)] for h in (0, .5, 1)]
    for a, b in zip(v, v[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    me = bpy.data.meshes.new('Drap'); bm.to_mesh(me); bm.free(); me.materials.append(noir)
    for f in me.polygons:
        f.use_smooth = True
    poser('Drap noir', me, son)
    boites('Platines et table de mixage', [(-.42, -1.2, T + .045, .32, .4, .09), (.42, -1.2, T + .045, .32, .4, .09), (0, -1.2, T + .045, .3, .38, .09)], gris, son, arrondi=0.006)
    cylindres('Plateaux des platines', [((x, -1.23, T + .09), (x, -1.23, T + .102), .1, .097) for x in (-.42, .42)], acier, son)
    boites('Écrans', [(x, -1.06, T + .095, .16, .08, .006) for x in (-.42, .42)], mat('Écran', '4fb3ff', .3, 0, 3), son)
    cylindres('Boutons', [((-.1 + .05 * a, -1.09 - .05 * b, T + .09), (-.1 + .05 * a, -1.09 - .05 * b, T + .108), .008, .007) for a in range(5) for b in range(4)], acier, son)

    boites('Flight-cases', [(s * 1.42, -.5, Z + .33, .5, .34, .66) for s in (-1, 1)], noir, son, arrondi=0.01)
    cornieres = [(s * 1.42 + a * .245, -.5 + b * .165, Z + .33, .022, .022, .664) for s in (-1, 1) for a in (-1, 1) for b in (-1, 1)]
    boites('Cornières des flight-cases', cornieres, acier, son, arrondi=0.002)

    # Sono : un caisson et une tête de chaque côté
    for s in (-1, 1):
        x = s * 2.35
        boites('Enceintes', [(x, -.75, .36, .72, .7, .72), (x, -.78, 1.09, .5, .48, .74)], noir, son, arrondi=0.012)
        cylindres('Haut-parleurs', [((x, -1.101, .36), (x, -1.09, .36), .27, .27), ((x, -1.021, .94), (x, -1.01, .94), .165, .165)], gris, son)
        cylindres('Cônes', [((x, -1.104, .36), (x, -1.1, .36), .09, .24), ((x, -1.024, .94), (x, -1.02, .94), .05, .145)], mat('Cône', '3a3b3f', .8), son)
        boites('Pavillons', [(x, -1.022, 1.28, .34, .01, .17)], gris, son)
    # Câbles au sol et au plafond
    for a, b in ((-1, -2.3), (1, 2.3)):
        cable('Câble', [(a * .8, -1.6, .012), (a * 1.6, -1.95, .012), (b * .85, -1.5, .012), (b, -1.35, .012), (b, -1.1, .1)], .008, noir, son)

    # Le DJ
    personnage('DJ', (0.02, -.68, Z), 0, mat('T-shirt du DJ', '1b2430', .8), son, 'platines', 1.78, casque=True, penche=.09)

    # PillarLed : un donut derrière le DJ, et une colonne de quatre de chaque côté
    led = matiere_led('LED, club', 5)
    cz = Z + 1.62
    installation('Donut du DJ', anneau(6), orbite(.86, .14, 3, .45), modules, Matrix.Translation((0, -.037, cz)), led)
    for s, nom in ((-1, 'gauche'), (1, 'droite')):
        installation('Colonne ' + nom, [(0, j) for j in range(4)], barres(3 + s, 4 * PAS), modules,
                     Matrix.Translation((s * 1.42, -.5, Z + .66)) @ Matrix.Rotation(-s * .18, 4, 'Z'), led, pied=PIED_LARGE)

    # Le public
    tenues = [mat(f'Vêtement {i}', c, .85) for i, c in enumerate(('15161a', '2a1f2d', '1d2a26', '30302f', '3a1518', '12202e'))]
    r = random.Random(11)
    places = [(-2.4, -2.9), (-1.55, -2.7), (-.75, -3.0), (.62, -2.75), (1.5, -3.0), (2.4, -2.75),
              (-2.75, -3.75), (-1.75, -3.7), (1.15, -3.85), (2.05, -3.65), (2.75, -3.95), (-2.2, -4.7), (-1.25, -4.6), (1.75, -4.75), (2.6, -5.0)]
    for i, (x, y) in enumerate(places):
        personnage(f'Public {i + 1}', (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), 0), pi + r.uniform(-.35, .35), tenues[i % 6], public,
                   ('haut', 'bas', 'un', 'bas')[(i * 3 + 1) % 4], r.uniform(1.6, 1.86))

    # Guirlande d'ampoules
    verre = mat('Ampoule', 'ffb35c', .3, 0, 14)
    for y in (-2.5, -4.6):
        pts = [(-L / 2 + L * i / 16, y + .1 * sin(i), H - .42 - .22 * (1 - ((i - 8) / 8) ** 2)) for i in range(17)]
        cable('Guirlande', pts, .005, noir, lum)
        bm = bmesh.new()
        for p in pts[1:-1]:
            bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=.024, matrix=Matrix.Translation((p[0], p[1], p[2] - .05)))
        me = bpy.data.meshes.new('Ampoules'); bm.to_mesh(me); bm.free(); me.materials.append(verre)
        poser('Ampoules', me, lum)
    # Quatre projecteurs dans la fumée
    for i, (x, tx, c) in enumerate(((-2.7, -1.2, (1, .12, .35)), (-1.2, -2.6, (.1, .55, 1)), (1.2, 2.6, (.1, .55, 1)), (2.7, 1.2, (1, .12, .35)))):
        a, b = Vector((x, -1.55, H - .42)), Vector((tx, -5.2, 0))
        d = (b - a).normalized()
        cylindres(f'Projecteur {i + 1}', [(a - d * .22, a, .075, .085)], noir, lum)
        lampe(f'Faisceau {i + 1}', 'SPOT', a + d * .01, b, 900, c, lum, spot_size=radians(17), spot_blend=.35, shadow_soft_size=.03)
    lampe('Contre-jour chaud', 'AREA', (0, -7.8, 3.1), (0, -3, 1.2), 90, (1, .55, .3), lum, size=2.5)
    lampe('Rasant sur les briques', 'AREA', (0, -1.0, 3.3), (0, 0, 1.6), 32, (1, .3, .45), lum, size=3.5)
    # Fumée légère : elle rend les faisceaux visibles
    fumee = bpy.data.materials.new('Fumée')
    fumee.use_nodes = True
    n, l = fumee.node_tree.nodes, fumee.node_tree.links
    n.remove(n['Principled BSDF'])
    v = n.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value, v.inputs['Anisotropy'].default_value = .045, .45
    l.new(v.outputs[0], n['Material Output'].inputs['Volume'])
    o = boites('Fumée', [(0, -P / 2, H / 2, L - .02, P - .02, H - .02)], fumee, lum)
    o.display_type = 'WIRE'

    sc.world = bpy.data.worlds.new('Nuit')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    camera('Club, près du DJ', (1.5, -3.0, 2.0), (-.15, -.6, 1.6), 27, sc, lum, (0, -.7, 1.7), 4)
    camera('Club, depuis le public', (.1, -6.7, 2.25), (0, -.5, 1.52), 31, sc, lum, (0, -.7, 1.6), 4)

faire_club()
if os.environ.get('SEULEMENT') != 'club':
    faire_salon()
    alleger()

for sc in (salon, club):
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = 'CYCLES', 1920, 1080, 100
    r.image_settings.file_format = 'PNG'
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'GPU', 512, True
    sc.cycles.max_bounces, sc.cycles.volume_bounces = 10, 1
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
club.view_settings.exposure, salon.view_settings.exposure = 1.0, 0.6
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=SORTIE, compress=True)
print('Enregistré :', SORTIE)
for i in sorted(bpy.data.images, key=lambda i: -(i.packed_file.size if i.packed_file else 0))[:6]:
    print('Image :', i.name, tuple(i.size), (i.packed_file.size if i.packed_file else 0) // 1000, 'ko')
