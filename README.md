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
| Module 192 mm à bords cachés | Modélisé, à essayer avec un vrai panneau |
| Loquet quatre côtés | Modélisé, essai à imprimer |
| Fixation murale | Modélisée, essai à imprimer |
| Pied modulaire | Modélisé, à imprimer après l'essai du loquet |
| Contacts entre modules | Modélisés, essai à imprimer, circuit à plots à dessiner |
| Plexi amovible | Modélisé, cadre à essayer |
| Module strobe | Concept 3D, électronique à concevoir |
| Module et socle | Modélisés, à corriger avant impression |
| Page web du socle | Utilisable avec le visualiseur ; commande des modules sous WLED, testée avec de faux modules seulement |
| Programme des puces | WLED pour commencer ; reconnaissance des voisins à écrire |

## Module 192 mm à bords cachés

![De face : sans rien, avec tissu, avec plexi](blender/rendus/sans-bord-face.png)

Nouvelle version du module, autour d'un panneau LED du commerce : HUB75 P3, 64 × 64 pixels, 192 × 192 × 14 mm. Le module fait 194 mm de côté et se répète tous les 194,4 mm. Une même base reçoit trois ceintures, qui se clipsent par l'avant et forment les vrais côtés du module :

| Ceinture | Paroi | De face |
|---|---|---|
| Nue, noire | 0,8 mm | s'arrête 0,5 mm derrière les LED ; bord noir de 1 mm par côté |
| Tissu | 0,5 mm | le tissu couvre la tranche et se colle sur les côtés |
| Plexi | 0,8 mm | le plexi opale de 194 × 194 × 2 mm couvre la tranche |

Pièces : `modele-3d/sans-bord/`. À imprimer : `stl/sans-bord/`. Scène : `blender/pillarled-sans-bord.blend`, refaite par `blender/construire_sans_bord.py`.

À savoir :

- **Rien n'est encore imprimé.** Les trous de vis du panneau sont lus sur une photo du modèle Waveshare : mesurer le panneau reçu avant d'imprimer le cadre. Les autres marques les placent ailleurs.
- **La puce change.** Ce panneau demande un ESP32-S3 par module, pas un ESP32-C3.
- **Le courant change.** Un panneau demande jusqu'à 20 W. Pour garder 4 modules par alimentation 24 V 2,5 A, le programme doit limiter chaque module à environ 10 W.
- **Reste à faire :** placer l'électronique dans le cadre, adapter le pied et le plexi existants, refaire les essais de solidité. Les images des LED sont simulées.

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

### Commander de vrais modules avec WLED

[WLED](https://kno.wled.ge) est un programme libre pour les puces ESP32. Il en faut un par module, en version 16 ou plus.

1. Installer WLED sur la puce depuis [install.wled.me](https://install.wled.me), puis la relier au Wi-Fi.
2. Dans WLED, « LED Preferences » : 256 LED, broche 4, et une **limite de courant de 1600 mA**. Cette limite est indispensable : la page ne bride pas les effets joués par WLED.
3. Dans WLED, « 2D Configuration » : une matrice de 16 × 16, dans le sens réel du câblage. Un panneau HUB75 demande un ESP32-S3 et une version HUB75 de WLED.
4. Ouvrir `interface/index.html` sur l'ordinateur, partie « Vrais modules », et écrire l'adresse de la puce. « Chercher les autres modules » ajoute les suivants.
5. Toucher un module, puis les flèches « Place dans la forme », pour le mettre à sa vraie place. WLED ne reconnaît pas les voisins tout seul.

Deux façons de jouer, pour toute la forme ou module par module :

- **Notre image :** nos presets, images et vidéos, en une seule image sur toute la forme. La page doit rester ouverte. Sans elle, WLED reprend son effet après 2,5 secondes.
- **Effet WLED :** la puce joue seule, même page fermée. Chaque module joue de son côté. Les effets qui réagissent au son demandent un micro sur une puce. Les effets de flash sont retirés de la liste.

Limites : nos presets sont calculés en 16 × 16 par module, puis agrandis sur un panneau de 64 × 64. La lumière d'un tel panneau est bridée à la moitié par la page, pas par WLED. Les modules et l'ordinateur doivent être sur le même Wi-Fi, et une page ouverte en `https` ne peut pas leur parler.

Pour essayer sans matériel : `node interface/faux-wled.mjs`, puis ajouter `127.0.0.1:8101` dans la page.

## Voir les pièces

Ouvrir `visualiseur/pieces.html`, avec une connexion internet. On y choisit, met en solo ou masque chaque pièce de l'attache, du pied, du mur, du plexi, du strobe et de l'imprimante. Un curseur coupe les pièces pour voir l'intérieur. La vue Imprimante pose les pièces sur le plateau d'une Elegoo Neptune 3 Pro (225 × 225 × 280 mm) pour juger de leur taille.

## Imprimer l'essai du loquet

Fichiers dans `stl/attache-loquet`, en PETG, sans supports, avec une vis M3 × 10 à tête fraisée.

- `loquet.stl` : 5 parois, 100 %.
- `essai_loquet.stl` et `essai_voisin.stl` : 4 parois, 25 %.

## Le pied

`stl/attache-loquet/pied_modulaire.stl` : un pied par module posé au sol, côte à côte sous un mur ou un donut. PETG, 4 parois, 20 %. Coller dessous deux fers plats de 40 × 10 mm coupés à 150 mm.

Sur un seul pied, une colonne de quatre modules bascule avec une poussée d'environ 5 N en haut, soit le poids de 500 g. En soirée, la fixer aussi à la scène ou à un mur.

Le bloc du pied est creux : l'embase 24 V et le fusible se vissent au dos, les fils montent vers la carte à plots du sommet. `trappe_pied.stl` ferme le dessous avec quatre vis M3 × 10.

## Relier les modules

Haut, bas, gauche et droite : tout est vu **du dos**, comme dans les fichiers 3D. Vu de face, gauche et droite s'échangent.

Les modules sont en parallèle sur le 24 V : chacun prend son courant et passe le reste au suivant.

![Circuit électrique, de l'alimentation aux LED](docs/circuit.svg)

Dans chaque module, les quatre contacts sont reliés aux mêmes bornes. Le même module marche donc en colonne, en ligne ou en angle, jusqu'à quatre par alimentation.

| En ligne | En colonne |
|---|---|
| ![Circuit en ligne](blender/rendus/circuit-ligne.png) | ![Circuit en colonne](blender/rendus/circuit-colonne.png) |

![Circuit à l'intérieur d'un module](blender/rendus/circuit-module.png)

Quatre modules en carré : le courant passe vers le haut et vers la droite. [Voir le courant animé](blender/rendus/courant-deux-axes.mp4).

![Le courant dans les deux axes](blender/rendus/circuit-deux-axes.png)

| Contact vertical | Contact horizontal |
|---|---|
| ![Coupe du contact vertical](blender/rendus/contact-vertical.png) | ![Coupe du contact horizontal](blender/rendus/contact-horizontal.png) |

Les composants sont aussi modélisés en volume, à leur taille, et montés dans un module ouvert par `blender/construire_composants.py` :

![Composants montés dans un module](blender/rendus/composants-module.png)

Ils tiennent dans les 14 mm entre la coque et le dos. Pour les fils et les soudures, le cadre a besoin de deux encoches de 11 × 4,4 mm et de quatre fentes élargies à 12,4 mm, et le pied d'une fente élargie. Ces découpes sont dans Blender seulement : les ajouter aux fichiers à imprimer, puis recalculer la solidité, avant d'imprimer le cadre.

Ces vues viennent de `blender/pillarled-circuits.blend`, construit par `blender/construire_circuits.py`. Le script vérifie que chaque réseau est relié et que deux fils différents ne se touchent pas.

- **En haut et à droite :** une carte à cinq plots plats. **En bas et à gauche :** une carte à cinq broches à ressort. Le pied a une carte à plots au sommet.
- **Brochage :** `+24 V | masse | données | masse | +24 V`. Il est symétrique, donc le sens de la carte ne compte pas. Chaque fil de données va à sa puce par une résistance de 1 kΩ, il ne traverse pas le module.
- **Sur les côtés, les broches sont rangées dans la profondeur.** Quand un module descend de 8 mm sur son dos, chaque broche reste dans sa voie.
- **Côté sans voisin :** clipser un `cache_contact.stl`, car les contacts y sont sous 24 V.

Toujours débrancher avant d'ajouter ou d'enlever un module. Au mur, face au mur, monter de bas en haut et **de gauche à droite** : le couloir des broches ne s'ouvre que dans ce sens. Pour un donut sur pieds, assembler chaque rangée à plat, puis poser la rangée entière.

Au-delà de quatre modules, une alimentation par groupe de quatre. À la limite entre deux groupes, ne pas souder les deux fils +24 V de la carte, mais garder la masse et les données.

À imprimer d'abord, dans `stl/contacts`, en PETG, sans supports : `essai_contact_droite.stl` et `essai_contact_gauche.stl` (5 parois, 60 %), puis `cache_contact.stl` (4 parois, 100 %). Les cotes suivent la barrette Mill-Max 825-22-005-10-001101, soudée sur une plaque de 13 × 7,6 × 1,6 mm : mesurer les contacts achetés avant d'imprimer le cadre.

## Fixer au mur

Le dos du module se détache et se visse au mur. Le reste s'accroche dessus par l'avant.

1. Visser le dos par ses quatre trous de 4,5 mm. Choisir la vis et la cheville selon le mur, tête de 9 mm au plus.
2. Présenter le module 8 mm trop haut, contre le dos, puis le laisser descendre jusqu'au clic.
3. Pour l'enlever : pousser le bouton du dessus vers le côté, soulever de 8 mm, tirer vers soi.

Monter les rangées de bas en haut et, face au mur, de gauche à droite, et démonter dans l'ordre inverse : le bouton doit rester accessible. Ne pas installer au-dessus du public.

Fichiers dans `stl/fixation-murale`, en PETG. Commencer par `essai_clip_dos.stl` (4 parois, 40 %) et `essai_clip_cadre.stl` (5 parois, 60 %), sans supports. `dos.stl` demande des supports dans ses deux creux ronds. `cadre_arriere.stl` est le bord arrière de la coque, pas encore intégré au module complet.

## Matériel prévu par module

**[Composants, liens et prix](docs/composants.md)**, par module et par pied. Pour calculer un autre nombre de modules : ouvrir `docs/materiel.html` dans un navigateur.

- Matrice WS2812B souple 16 × 16, 5 V
- ESP32-C3 SuperMini
- Convertisseur 24 V vers 5 V
- Contacts à ressort sans aimant, un jeu par côté

L'arrivée 24 V est dans chaque pied. Un seul pied contient aussi le cerveau : un ESP32 et un micro INMP441.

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
- `modele-3d/attache-loquet` : le loquet, sur quatre modules, le dos détachable, le pied modulaire et les contacts (`contacts.asm.txt`)
- `modele-3d/plexi-amovible` : cadre, cerclage à clips et plaque de plexi
- `modele-3d/attaches` : les premières attaches, écartées
- `docs/prompt-interface-web.md` : consigne pour créer l'interface web de la puce
- `docs/materiel.html` : calcul du panier selon le nombre de modules, protections 24 V et temps d'impression
- `docs/composants.md` : composants, liens et prix, lisible sur GitHub
- `stl` : pièces pour un slicer ou Blender, en millimètres

Les fichiers de `modele-3d` sont écrits en Partdown, un langage de CAO en texte, pour l'éditeur 3D Builds.
