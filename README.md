# PillarLed

Panneaux LED empilables et audio-réactifs. Chaque module est une matrice de 16 × 16 pixels (16 cm) avec sa propre puce, qui trouve seule ses voisins. Un socle contient le maître, le micro et le site web de réglage.

## Dossiers

- `modele-3d/module` : la colonne complète (4 modules, socle, module ouvert).
- `modele-3d/attache-loquet` : l'attache retenue, sur quatre modules.
- `modele-3d/attaches` : les premières attaches comparées.
- `stl` : les pièces imprimées, à ouvrir dans un slicer ou dans Blender (unités : mm).
- `visualiseur` : colonne 3D qui réagit au son. Ouvrir `colonne-audio.html` dans Chrome ou Edge, avec une connexion internet.

Les fichiers de `modele-3d` sont du texte Partdown (`.part.txt`, `.asm.txt`), lus par l'éditeur 3D Builds. Pour un autre logiciel, utiliser les STL.

## Attache retenue : le loquet tournant captif

Chaque module porte quatre loquets, deux en haut et deux à droite (vu du dos), et reçoit ceux de ses voisins en bas et à gauche. Un demi-tour passe la griffe derrière l'îlot du voisin. Les loquets restent vissés au module et se rangent dans son dos quand il n'y a pas de voisin.

Essai à imprimer : `stl/attache-loquet`, avec une vis M3 x 8 fraisée. Loquet : 5 parois, 100 %. Blocs : 4 parois, 25 %.

Le loquet n'est pas encore intégré au module complet. Les essais écartés (aimants, verrou droit, clé papillon) restent dans `modele-3d/attaches`.

## À corriger avant de fabriquer un module

1. **Surchauffe** : ajouter une coupure thermique par module et un convertisseur limité à environ 2 A.
2. **24 V sur le circuit 5 V** : convertisseur 5 V fixe acceptant au moins 36 V, avec protection contre les surtensions. Toujours débrancher avant d'empiler.
3. **Verrous du module actuel** : ils ne retiennent pas vers le haut. Le loquet tournant doit les remplacer. Porter la colonne par le socle.

Limites actuelles : 4 modules par socle, en colonne seulement. Mesurer les connecteurs magnétiques avant d'imprimer les corps et le pied. Faire vérifier l'électricité par une personne qualifiée avant tout usage en public ou sans surveillance.

## Reste à faire

- Imprimer l'essai du loquet, régler le jeu, puis l'intégrer au module.
- Écrire le programme des ESP32 : détection des voisins, presets, site web.
