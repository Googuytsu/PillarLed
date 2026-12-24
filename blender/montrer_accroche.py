"""PillarLed : montre où la griffe du loquet s'accroche dans le module voisin.

À lancer dans un fichier qui contient déjà les pièces (voir construire_pieces.py).
Le script AJOUTE une collection et ne modifie aucune pièce existante.

Les fentes sont sur les deux bords opposés aux loquets : en bas et à gauche, vu du dos.
Elles s'ouvrent dans la tranche du dos et restent cachées sous une peau de 3 mm.
"""
import bpy
from math import pi
from mathutils import Matrix, Vector

NOM = '4. Accroche des loquets'
if NOM in bpy.data.collections:
    raise RuntimeError('La vue « Accroche » existe déjà dans ce fichier.')

racine = bpy.data.collections['PillarLed']
def collection(nom, parent):
    c = bpy.data.collections.new(nom)
    parent.children.link(c)
    return c
COL = collection(NOM, racine)
OUTILS = collection('Volumes de coupe (accroche)', racine)

def couleur(nom, rvb):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    m.diffuse_color = (*rvb, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rvb, 1)
    return m
JAUNE, BLEU = couleur('Face coupée, jaune', (1, 0.62, 0.05)), couleur('Face coupée, bleu', (0.08, 0.35, 0.6))

copieur = bpy.data.node_groups['Copie de la pièce']
ENTREE = next(i.identifier for i in copieur.interface.items_tree if i.item_type == 'SOCKET' and i.in_out == 'INPUT')

def copie(nom, source, matrice, coupe=None):
    """Recopie une pièce sans la toucher. coupe : volume à retirer de la copie."""
    o = bpy.data.objects.new(nom, bpy.data.meshes.new(nom))
    COL.objects.link(o)
    m = o.modifiers.new('Copie de la pièce', 'NODES')
    m.node_group = copieur
    if hasattr(m, 'properties'):
        getattr(m.properties.inputs, ENTREE).value = bpy.data.objects[source]
    else:
        m[ENTREE] = bpy.data.objects[source]
    o.matrix_world = matrice
    if coupe:
        b = o.modifiers.new('Coupe', 'BOOLEAN')
        b.operation, b.solver, b.object = 'DIFFERENCE', 'MANIFOLD', coupe
        b.material_mode = 'INDEX' if source == 'Loquet tournant' else 'TRANSFER'   # le loquet reste orange, le reste prend la couleur de la coupe
    return o

def boite(nom, mini, maxi, matiere=JAUNE):
    x0, y0, z0 = mini
    x1, y1, z1 = maxi
    me = bpy.data.meshes.new(nom)
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(matiere)
    o = bpy.data.objects.new(nom, me)
    o.display_type, o.hide_render = 'WIRE', True
    OUTILS.objects.link(o)
    return o

def griffe_en_haut(recul=0):
    """Loquet du haut fermé : la griffe pointe vers le module du dessus."""
    x, z = Vector((0, 0, 1)), Vector((0, -1, 0))
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = (0, -36 + recul, 66.1)
    return Matrix.Rotation(pi, 4, 'Z') @ m

def texte(t, x, y, z, rot, taille=11):
    c = bpy.data.curves.new(t, 'FONT')
    c.body, c.size, c.align_x = t, taille, 'CENTER'
    c.materials.append(bpy.data.materials['Texte'])
    o = bpy.data.objects.new('Texte : ' + t, c)
    o.location, o.rotation_euler = (x, y, z), rot
    COL.objects.link(o)

def colonne(suffixe, x, ecart=0, coupes=(None, None, None), coupe_loquet=None):
    """Un pied et deux dos, loquets du haut fermés."""
    pied = Matrix.Translation((x, 0, -24.1))
    bas = Matrix.Translation((x, 0, 136.1 + ecart))
    haut = Matrix.Translation((x, 0, 296.3 + 2 * ecart))
    n = lambda t: f'{t} ({suffixe})'
    copie(n('Pied'), 'Pied modulaire', pied, coupes[0])
    copie(n('Dos du bas'), 'Dos du module', bas, coupes[1])
    copie(n('Dos du haut'), 'Dos du module', haut, coupes[2])
    for t, m in (('pied', pied), ('module', bas)):
        copie(n(f'Loquet du {t}, fermé'), 'Loquet tournant', m @ griffe_en_haut(), coupe_loquet)
        copie(n(f'Vis du {t}'), 'Vis M3 x 10', m @ griffe_en_haut(0.4), coupe_loquet)

DOS = (pi / 2, 0, pi)
# A. Accroché : la peau de 3 mm est enlevée devant la fente, pour voir la griffe dessous.
A = -1620
fen = [boite(f'Fenêtre {i}', (A - 32, 33, z - 1), (A + 32, 40, z + 15)) for i, z in enumerate((56, 216.2), 1)]
colonne('accroché', A, coupes=(None, *fen))
texte('ACCROCHÉ, peau ouverte', A, 120, 4, DOS)
# B. Écarté : on voit les fentes ouvertes dans la tranche du bas.
B = -1840
colonne('écarté', B, ecart=45)
texte('ÉCARTÉ, fentes visibles', B, 120, 4, DOS)
# C. Tranché de haut en bas : on voit la griffe passer derrière le rebord.
C = -2060
tr = boite('Tranche jaune', (C - 200, -200, -50), (C - 10.5, 200, 600))
tr_bas = boite('Tranche bleue', (C - 200, -200, -50), (C - 10.5, 200, 600), BLEU)   # le module du bas, en bleu
colonne('tranché', C, coupes=(tr, tr_bas, tr), coupe_loquet=tr)

def camera(nom, position, cible, focale, fin=20000):
    c = bpy.data.cameras.new(nom)
    c.lens, c.clip_start, c.clip_end = focale, 1, fin
    o = bpy.data.objects.new(nom, c)
    o.location = position
    o.rotation_euler = (Vector(cible) - Vector(position)).to_track_quat('-Z', 'Y').to_euler()
    COL.objects.link(o)

camera('Caméra accroche, vue du dos', (-1560, 1150, 420), (-1730, 30, 215), 44)
camera('Caméra accroche, fentes par-dessous', (B + 45, 170, 195), (B, 30, 300), 40)
camera('Caméra accroche, tranche', (C - 260, 30, 216), (C, 30, 216), 80, 420)

lc = bpy.context.view_layer.layer_collection.children['PillarLed'].children[OUTILS.name]
lc.exclude = True
