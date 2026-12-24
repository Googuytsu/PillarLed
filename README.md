# PillarLed

Des panneaux LED qui s'assemblent comme des briques et réagissent au son.

![Donut avec le preset Orbite, grand donut sous plexi sablé, et le dos avec ses loquets](images/colonne.png)

## Le concept

Chaque module est un carré de 16 cm avec 16 × 16 LED. On les assemble en colonne, en mur, en donut ou en toute autre forme, et l'ensemble devient un seul écran. Quand on ajoute un module, l'animation s'étend dessus, sans réglage.

1. **On accroche.** Chaque module porte deux loquets tournants, en haut et à droite, et reçoit ceux de ses voisins en bas et à gauche. La griffe passe sous une peau de 3 mm du voisin et s'accroche derrière. Aucune pièce à perdre.
2. **Ils se reconnaissent.** Chaque module a sa puce et repère ses voisins par un fil de données sur chaque côté. Le système en déduit la forme et le nombre de LED.
3. **Ça bouge avec la musique.** Un socle écoute le son et envoie le rythme à tous les modules. Chacun calcule sa part de l'image.
4. **On règle depuis le téléphone.** Le socle ouvre une page web en Wi-Fi : preset, couleurs, luminosité.

Deux usages : décoration et lumière d'ambiance de soirée. Chaque type de module a son rôle : les modules LED font l'image, un module strobe se pose en haut pour les flashs. Une plaque de plexi sablé se clipse à l'avant pour adoucir la lumière, sans aimant ni attache visible, et s'enlève à la main pour retrouver les pixels.

## Où en est le projet

| Élément | État |
|---|---|
| Visualiseur audio-réactif | Utilisable |
| Loquet quatre côtés | Modélisé, essai à imprimer |
| Fixation murale | Modélisée, essai à imprimer |
| Pied modulaire | Modélisé, à imprimer après l'essai du loquet |
| Plexi amovible | Modélisé, cadre à essayer |
| Module strobe | Concept 3D, électronique à concevoir |
| Module et socle | Modélisés, à corriger avant impression |
| Page web du socle | Utilisable avec le visualiseur, sans vrais modules |
| Programme des puces | À écrire |

## Essayer le visualiseur

Ouvrir `visualiseur/colonne-audio.html` dans Chrome ou Edge, avec une connexion internet. Choisir l'audio de l'ordinateur, le micro ou un fichier.

Onze presets : Barres, Flux, Plasma, Totem, Ondes, Orbite, Feu, Pluie, Hélice, Lave et Ambiance.

Le menu de droite a quatre panneaux : Forme, Preset, Son et Vue.

Le panneau « Forme » permet de glisser les modules LED et strobe où l'on veut, sur 8 × 6 cases. Un clic sur un module le supprime. La page estime alors l'effort dans chaque loquet, le poids et le nombre d'arrivées de courant. C'est une estimation du poids seul, sans choc ni vibration. Le bouton « Plexi sablé » simule une plaque diffusante devant les LED.

## Essayer la page web du socle

Ouvrir `interface/index.html` et `visualiseur/colonne-audio.html` dans deux fenêtres du même navigateur (Chrome ou Edge). Le visualiseur remplace le matériel : la page y lit la forme et le son, et se met à jour toute seule quand on ajoute ou retire un module. Le preset se change depuis l'une ou l'autre, et la vue 3D montre l'image exacte de la page tant que les deux fenêtres sont visibles.

- **Toute la forme :** les deux curseurs au bord règlent la lumière et la vitesse. Les touches 1 à 0 et les flèches changent de preset.
- **Un seul module :** un clic sur un module le sélectionne et les curseurs passent en bleu. Preset, lumière, vitesse, couleurs et marche n'agissent alors que sur lui. Un second clic, un clic à côté ou Échap le désélectionne. Un petit carré bleu marque les modules réglés à part.
- **Images :** les presets Image, Diaporama et Vidéo prennent un fichier, choisi ou déposé sur la page. On peut ne garder que les rouges, les verts ou les bleus, et choisir ce qui fait réagir l'image. Les images restent en mémoire, la vidéo est à redonner après fermeture.
- **Son :** le micro de l'ordinateur s'allume dans la partie « Son », et la vue 3D réagit au même son.

La page marche aussi seule et sans internet, avec la dernière forme composée et un son inventé.

## Voir les pièces

Ouvrir `visualiseur/pieces.html`, avec une connexion internet. On y choisit, met en solo ou masque chaque pièce de l'attache, du pied, du mur, du plexi, du strobe et de l'imprimante. Un curseur coupe les pièces pour voir l'intérieur. La vue Imprimante pose les pièces sur le plateau d'une Elegoo Neptune 3 Pro (225 × 225 × 280 mm) pour juger de leur taille.

## Imprimer l'essai du loquet

Fichiers dans `stl/attache-loquet`, en PETG, sans supports, avec une vis M3 × 10 à tête fraisée.

- `loquet.stl` : 5 parois, 100 %.
- `essai_loquet.stl` et `essai_voisin.stl` : 4 parois, 25 %.

## Le pied

`stl/attache-loquet/pied_modulaire.stl` : un pied par module posé au sol, côte à côte sous un mur ou un donut. PETG, 4 parois, 20 %. Coller dessous deux fers plats de 40 × 10 mm coupés à 150 mm.

Sur un seul pied, une colonne de quatre modules bascule avec une poussée d'environ 5 N en haut, soit le poids de 500 g. En soirée, la fixer aussi à la scène ou à un mur.

## Fixer au mur

Le dos du module se détache et se visse au mur. Le reste s'accroche dessus par l'avant.

1. Visser le dos par ses quatre trous de 4,5 mm. Choisir la vis et la cheville selon le mur, tête de 9 mm au plus.
2. Présenter le module 8 mm trop haut, contre le dos, puis le laisser descendre jusqu'au clic.
3. Pour l'enlever : pousser le bouton du dessus vers le côté, soulever de 8 mm, tirer vers soi.

Monter les rangées de bas en haut, et démonter de haut en bas : le bouton doit rester accessible. Ne pas installer au-dessus du public.

Fichiers dans `stl/fixation-murale`, en PETG. Commencer par `essai_clip_dos.stl` (4 parois, 40 %) et `essai_clip_cadre.stl` (5 parois, 60 %), sans supports. `dos.stl` demande des supports dans ses deux creux ronds. `cadre_arriere.stl` est le bord arrière de la coque, pas encore intégré au module complet.

## Matériel prévu par module

Liens, prix et total : ouvrir `docs/materiel.html`. Notes d'achat : `docs/composants.md`.

- Matrice WS2812B souple 16 × 16, 5 V
- ESP32-C3 SuperMini
- Convertisseur 24 V vers 5 V
- Contacts à ressort sans aimant, un jeu par côté

Le socle contient un ESP32, un micro INMP441 et l'arrivée 24 V.

## Avant de fabriquer un module

Le modèle actuel n'est pas prêt à être construit.

- **Surchauffe :** ajouter une coupure thermique et un convertisseur limité à environ 2 A dans chaque module.
- **Surtension :** choisir un convertisseur acceptant au moins 36 V en entrée et protéger le circuit 5 V. Débrancher avant d'empiler.
- **Attache :** intégrer le nouveau loquet. Les verrous du modèle actuel ne retiennent pas vers le haut.
- **Taille :** 4 modules au plus par socle, en colonne. Les autres formes demandent un pied par module au sol ou une fixation murale, et une alimentation adaptée.
- **Flashs :** 4 par seconde au plus, sur de courtes durées, avec un avertissement à l'entrée. Ils peuvent déclencher une crise d'épilepsie.
- **Puissance :** limité à 10 W, un module LED éclaire doucement. Le strobe a sa propre alimentation, un circuit qui limite chaque flash et une coupure thermique, à faire concevoir ou vérifier par un électronicien.
- **Stabilité :** le strobe prend la place du quatrième module LED. Son poids en hauteur demande de revérifier le socle.

Faire vérifier l'électricité par une personne qualifiée avant tout usage en public ou sans surveillance.

## Dossiers

- `visualiseur` : la colonne 3D et les pièces, dans le navigateur
- `interface` : la page web que servira le socle
- `docs/architecture.html` : qui fait quoi, messages entre le socle et les modules, bibliothèques
- `modele-3d/module` : colonne complète, socle et module ouvert
- `modele-3d/attache-loquet` : le loquet, sur quatre modules, le dos détachable et le pied modulaire
- `modele-3d/plexi-amovible` : cadre, cerclage à clips et plaque de plexi
- `modele-3d/attaches` : les premières attaches, écartées
- `docs/prompt-interface-web.md` : consigne pour créer l'interface web de la puce
- `docs/materiel.html` : liste d'achat avec prix, total et temps d'impression
- `docs/composants.md` : notes d'achat
- `stl` : pièces pour un slicer ou Blender, en millimètres

Les fichiers de `modele-3d` sont écrits en Partdown, un langage de CAO en texte, pour l'éditeur 3D Builds.
