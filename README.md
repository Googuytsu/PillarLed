# PillarLed

Panneaux LED empilables et audio-réactifs. Chaque module est une matrice de 16 × 16 pixels (16 cm) avec sa propre puce, qui trouve seule ses voisins. Un socle contient le maître, le micro et le site web de réglage.

## Dossiers

- `modele-3d/module` : la colonne complète (4 modules, socle, module ouvert).
- `modele-3d/attaches` : trois attaches à comparer, en blocs d'essai.
- `stl` : les pièces imprimées, à ouvrir dans un slicer ou dans Blender (unités : mm).
- `visualiseur` : colonne 3D qui réagit au son. Ouvrir `colonne-audio.html` dans Chrome ou Edge, avec une connexion internet.

Les fichiers de `modele-3d` sont du texte Partdown (`.part.txt`, `.asm.txt`), lus par l'éditeur 3D Builds. Pour un autre logiciel, utiliser les STL.

## Les trois attaches

- **A** : aimants 10 × 3 mm et plots de centrage.
- **B** : verrou coulissant, la version actuelle du modèle.
- **C** : clé papillon enfoncée au dos, à cheval sur deux modules.

Choix à faire après essai d'impression.

## À corriger avant de fabriquer un module

1. **Surchauffe** : ajouter une coupure thermique par module et un convertisseur limité à environ 2 A.
2. **24 V sur le circuit 5 V** : convertisseur 5 V fixe acceptant au moins 36 V, avec protection contre les surtensions. Toujours débrancher avant d'empiler.
3. **Verrous B** : ils ne retiennent pas vers le haut. Porter la colonne par le socle.

Limites actuelles : 4 modules par socle, en colonne seulement. Mesurer les connecteurs magnétiques avant d'imprimer les corps et le pied. Faire vérifier l'électricité par une personne qualifiée avant tout usage en public ou sans surveillance.

## Reste à faire

- Choisir l'attache et l'intégrer au module.
- Écrire le programme des ESP32 : détection des voisins, presets, site web.
