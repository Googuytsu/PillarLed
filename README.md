# PillarLed

Des panneaux LED qui s'assemblent comme des briques et réagissent au son.

![Donut avec le preset Orbite, grand donut sous plexi sablé, et le dos avec ses loquets](images/colonne.png)

## Le concept

Chaque module est un carré de 16 cm avec 16 × 16 LED. On les assemble en colonne, en mur, en donut ou en toute autre forme, et l'ensemble devient un seul écran. Quand on ajoute un module, l'animation s'étend dessus, sans réglage.

1. **On accroche.** Chaque module porte deux loquets tournants, en haut et à droite, et reçoit ceux de ses voisins en bas et à gauche. Aucune pièce à perdre.
2. **Ils se reconnaissent.** Chaque module a sa puce et repère ses voisins par un fil de données sur chaque côté. Le système en déduit la forme et le nombre de LED.
3. **Ça bouge avec la musique.** Un socle écoute le son et envoie le rythme à tous les modules. Chacun calcule sa part de l'image.
4. **On règle depuis le téléphone.** Le socle ouvre une page web en Wi-Fi : preset, couleurs, luminosité.

Deux usages : décoration et lumière d'ambiance de soirée. Chaque type de module a son rôle : les modules LED font l'image, un module strobe se pose en haut pour les flashs. Une plaque de plexi sablé se clipse à l'avant pour adoucir la lumière, sans aimant ni attache visible, et s'enlève à la main pour retrouver les pixels.

## Où en est le projet

| Élément | État |
|---|---|
| Visualiseur audio-réactif | Utilisable |
| Loquet quatre côtés | Modélisé, essai à imprimer |
| Plexi amovible | Modélisé, cadre à essayer |
| Module strobe | Concept 3D, électronique à concevoir |
| Module et socle | Modélisés, à corriger avant impression |
| Programme des puces et page web | À écrire |

## Essayer le visualiseur

Ouvrir `visualiseur/colonne-audio.html` dans Chrome ou Edge, avec une connexion internet. Choisir l'audio de l'ordinateur, le micro ou un fichier.

Onze presets : Barres, Flux, Plasma, Totem, Ondes, Orbite, Feu, Pluie, Hélice, Lave et Ambiance.

La grille « Composer la forme » permet de glisser les modules LED et strobe où l'on veut, sur 8 × 6 cases. La page estime alors l'effort dans chaque loquet, le poids et le nombre d'arrivées de courant. C'est une estimation du poids seul, sans choc ni vibration. Le bouton « Plexi sablé » simule une plaque diffusante devant les LED.

## Voir les pièces

Ouvrir `visualiseur/pieces.html`, avec une connexion internet. On y choisit, isole ou masque chaque pièce de l'attache, du plexi et du strobe. La vue Imprimante pose les pièces sur le plateau d'une Elegoo Neptune 3 Pro (225 × 225 × 280 mm) pour juger de leur taille.

## Imprimer l'essai du loquet

Fichiers dans `stl/attache-loquet`, en PETG, sans supports, avec une vis M3 × 8 à tête fraisée.

- `loquet.stl` : 5 parois, 100 %.
- `essai_loquet.stl` et `essai_voisin.stl` : 4 parois, 25 %.

## Matériel prévu par module

- Matrice WS2812B souple 16 × 16, 5 V
- ESP32-C3 SuperMini
- Convertisseur 24 V vers 5 V
- Connecteurs magnétiques à contacts, un par côté

Le socle contient un ESP32, un micro INMP441 et l'arrivée 24 V.

## Avant de fabriquer un module

Le modèle actuel n'est pas prêt à être construit.

- **Surchauffe :** ajouter une coupure thermique et un convertisseur limité à environ 2 A dans chaque module.
- **Surtension :** choisir un convertisseur acceptant au moins 36 V en entrée et protéger le circuit 5 V. Débrancher avant d'empiler.
- **Attache :** intégrer le nouveau loquet. Les verrous du modèle actuel ne retiennent pas vers le haut.
- **Taille :** 4 modules au plus par socle, en colonne. Les autres formes demandent un socle large ou une fixation murale, et une alimentation adaptée.
- **Flashs :** 4 par seconde au plus, sur de courtes durées, avec un avertissement à l'entrée. Ils peuvent déclencher une crise d'épilepsie.
- **Puissance :** limité à 10 W, un module LED éclaire doucement. Le strobe a sa propre alimentation, un circuit qui limite chaque flash et une coupure thermique, à faire concevoir ou vérifier par un électronicien.
- **Stabilité :** le strobe prend la place du quatrième module LED. Son poids en hauteur demande de revérifier le socle.

Faire vérifier l'électricité par une personne qualifiée avant tout usage en public ou sans surveillance.

## Dossiers

- `visualiseur` : la colonne 3D et les pièces, dans le navigateur
- `modele-3d/module` : colonne complète, socle et module ouvert
- `modele-3d/attache-loquet` : le loquet, sur quatre modules
- `modele-3d/plexi-amovible` : cadre, cerclage à clips et plaque de plexi
- `modele-3d/attaches` : les premières attaches, écartées
- `docs/prompt-interface-web.md` : consigne pour créer l'interface web de la puce
- `stl` : pièces pour un slicer ou Blender, en millimètres

Les fichiers de `modele-3d` sont écrits en Partdown, un langage de CAO en texte, pour l'éditeur 3D Builds.
