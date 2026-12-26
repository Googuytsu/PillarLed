"""Module PillarLed à bords cachés (panneau P3 64x64, 192 mm) : versions nue, tissu et plexi.
blender -b --factory-startup -P blender/construire_sans_bord.py -- [face|biais|eclate|dos ...]
Pièces : blender/pieces-sans-bord/*.stl, exportées de modele-3d/sans-bord. L'image des LED est simulée."""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector
ICI = os.path.dirname(os.path.abspath(__file__)); E = .01; PAS = 194.4
vues = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.name = 'Module bords cachés'
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = .1

def mat(nom, c, rug=.5, met=0, alpha=1):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = met
    m.diffuse_color = (*c, 1); return m
M = dict(cadre=mat('PETG cadre', (.55, .47, .34)), dos=mat('PETG dos', (.8, .76, .68)), nue=mat('PETG noir', (.012, .012, .014)),
         blanc=mat('PETG blanc', (.85, .83, .78)), loquet=mat('PETG corail', (1, .15, .07)), panneau=mat('Panneau noir', (.02, .02, .022), .4),
         carte=mat('Circuit', (.03, .16, .08)), vis=mat('Acier', (.6, .6, .62), .3, 1), tissu=mat('Tissu blanc', (.86, .84, .8), .95), plexi=mat('Plexi opale', (.9, .9, .9), .25))
PIECE = dict(cadre='cadre', dos='dos', ceinture_nue='nue', ceinture_tissu='blanc', ceinture_plexi='blanc', loquet='loquet', panneau='panneau', carte_plots='carte', carte_broches='carte', vis='vis', tissu='tissu', plexi='plexi')
maille = {}
for p, m in PIECE.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(ICI, 'pieces-sans-bord', p+'.stl'))
    o = bpy.context.object; me = o.data; me.name = p; me.materials.clear(); me.materials.append(M[m]); maille[p] = me; bpy.data.objects.remove(o)

# Image d'essai : une onde de couleur continue sur 1 x 2 modules, 64 x 128 pixels.
def onde(l):
    y, x = np.mgrid[0:128, 0:64]/64.
    t = np.sin(5*x+3*y)+np.sin(7*y-3*x+1)+np.sin(9*np.hypot(x-.5, y-1)); h = (t*.13+.62) % 1
    v = np.clip(.55+.45*np.sin(6*np.hypot(x-.5, y-1)-1), .06, 1)
    k = lambda n: np.clip(np.abs((h*6+n) % 6-3)-1, 0, 1); return np.stack([k(0), k(4), k(2)], -1)*v[..., None]
PX = onde(0)
def flou(a, s):
    r = int(3*s)+1; g = np.exp(-.5*(np.arange(-r, r+1)/s)**2); g /= g.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda q: np.convolve(np.pad(q, r, mode='edge'), g, 'valid'), ax, a)
    return a
def image(genre, rang):
    """Texture d'une face. Les LED sont au pas de 3 mm ; le jour entre deux panneaux fait 2,4 mm."""
    e = 8; n = 64*e; im = np.zeros((n, n, 3)); p = PX[64*rang:64*rang+64]
    yy, xx = np.mgrid[0:n, 0:n]; d = np.hypot((xx % e)-(e-1)/2, (yy % e)-(e-1)/2) < 2.6
    im = np.repeat(np.repeat(p, e, 0), e, 1)*d[..., None]
    if genre != 'nue':
        b = int(round(1.2/3*e)); im = np.pad(im, ((b, b), (b, b), (0, 0)))
        im = flou(im, (2.6 if genre == 'plexi' else 1.9)/3*e)*2.3 + .01
    h, w = im.shape[:2]; t = bpy.data.images.new(f'{genre} {rang}', w, h, float_buffer=False); t.colorspace_settings.name = 'sRGB'
    t.pixels.foreach_set(np.concatenate([np.clip(im, 0, 1)**.8, np.ones((h, w, 1))], -1).astype('f').ravel()); t.pack(); return t
def lumineux(genre, rang):
    m = bpy.data.materials.new(f'Lumière {genre} {rang}'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = image(genre, rang); L.new(t.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.6 if genre == 'nue' else 1.1
    b.inputs['Base Color'].default_value = (.015, .015, .017, 1) if genre == 'nue' else (.5, .5, .5, 1); b.inputs['Roughness'].default_value = .25 if genre == 'plexi' else .9; return m
def coll(nom):
    c = bpy.data.collections.new(nom); sc.collection.children.link(c); return c
# CAO (dos vers -Y) -> scène (face vers -Y)
DEMI = Matrix.Rotation(math.pi, 4, 'Z')
def pose(o, z, x): 
    z = Vector(z); x = Vector(x); return Matrix.Translation(o) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
def module(genre, cx, cz, rang, ou, ecl=0, ferme=(True, False), ty=0, rot=0):
    base = Matrix.Translation((cx*E, ty*E, cz*E)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(E, 4) @ DEMI
    def met(p, m=Matrix(), k=0):
        o = bpy.data.objects.new(p.replace('_', ' '), maille[p]); ou.objects.link(o); o.matrix_world = base @ Matrix.Translation((0, k*ecl, 0)) @ m; return o
    met('dos', k=-1.7); met('cadre', k=-.55); met('panneau', k=.55); met('ceinture_'+genre, k=1.6)
    if genre != 'nue': met(genre, k=2.4)
    for (o, x, a) in (((0, -46.1, 83.2), (0, 0, -1), ferme[0]), ((83.2, -46.1, 0), (-1, 0, 0), ferme[1])):
        T = pose(o, (0, -1, 0), x); met('loquet', T @ Matrix.Rotation(math.pi if a else 0, 4, 'Z'), -2.1); met('vis', T, -2.35)
    for p, o, z, x in (('carte_plots', (96.8, -26.7, 0), (1, 0, 0), (0, 1, 0)), ('carte_plots', (0, -27.2, 96.8), (0, 0, 1), (1, 0, 0)),
                       ('carte_broches', (-90.93, -26.7, 0), (-1, 0, 0), (0, 1, 0)), ('carte_broches', (0, -27.2, -90.93), (0, 0, -1), (1, 0, 0))): met(p, pose(o, z, x), -.55)
    # face lumineuse, 0,05 mm devant
    r = 96 if genre == 'nue' else 97 if genre == 'plexi' else 96.95; y = {'nue': .05, 'tissu': 6.3, 'plexi': 8.05}[genre]
    me = bpy.data.meshes.new('Lumière'); me.from_pydata([(r, y, -r), (-r, y, -r), (-r, y, r), (r, y, r)], [], [(0, 1, 2, 3)])
    u = me.uv_layers.new(); [setattr(u.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    me.materials.append(lumineux(genre, rang)); o = bpy.data.objects.new('LED allumées', me); ou.objects.link(o)
    o.matrix_world = base @ Matrix.Translation((0, (.55 if genre == 'nue' else 2.4)*ecl, 0))
cols = coll('Trois versions'); X = 270
for i, g in enumerate(('nue', 'tissu', 'plexi')):
    for r in (0, 1): module(g, (i-1)*X, (r+.5)*PAS, r, cols, ferme=(r == 0, False))
ecl = coll('Module éclaté'); module('plexi', 1500, 120, 0, ecl, ecl=60)
def texte(s, x, y, z, t=17, ou=cols):
    c = bpy.data.curves.new(s, 'FONT'); c.body = s; c.size = t*E; c.align_x = 'CENTER'; c.materials.append(M['blanc']); o = bpy.data.objects.new(s, c); ou.objects.link(o)
    o.location = (x*E, y*E, z*E); o.rotation_euler = (math.pi/2, 0, 0)
for i, s in enumerate(('Sans rien', 'Tissu', 'Plexi')): texte(s, (i-1)*X, -10, 405)
sol = bpy.data.meshes.new('Sol'); sol.from_pydata([(-60, -40, 0), (60, -40, 0), (60, 40, 0), (-60, 40, 0)], [], [(0, 1, 2, 3)]); sol.materials.append(mat('Sol', (.09, .09, .1), .5)); sc.collection.objects.link(bpy.data.objects.new('Sol', sol))
w = bpy.data.worlds.new('Fond'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.20, .21, .24, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
for p, e, s in (((-7, -9, 10), 500, 5), ((8, 8, 9), 500, 5), ((11, -9, 9), 420, 5), ((22, -7, 8), 420, 5)):
    l = bpy.data.lights.new('Lampe', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('Lampe', l); sc.collection.objects.link(o); o.location = p
    o.rotation_euler = (Vector((15 if p[0] > 10 else 0, 0, 1.5))-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
def cam(n, p, c, f):
    d = bpy.data.cameras.new(n); d.lens = f; o = bpy.data.objects.new(n, d); sc.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(c)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); return o
CAM = dict(face=cam('De face', (0, -26, 2.1), (0, 0, 2.1), 100), biais=cam('De biais', (-9, -9.5, 4.2), (-.2, 0, 1.9), 48),
           eclate=cam('Éclaté', (10.0, -7.8, 4.2), (14.9, .1, 1.15), 42), dos=cam('Dos', (7.5, 11, 4.6), (0, 0, 1.9), 48))
sc.camera = CAM['face']
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x = 1500; sc.render.resolution_y = 1000; sc.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ICI, 'pillarled-sans-bord.blend')) if not vues else None
for v in vues:
    sc.camera = CAM[v]; sc.render.filepath = os.path.join(ICI, 'rendus', f'sans-bord-{v}.png'); bpy.ops.render.render(write_still=True)
