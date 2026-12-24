Je construis PillarLed : des modules LED carrés qui s'assemblent en colonne, en mur, en donut ou en toute autre forme sur une grille, et qui réagissent au son. Aide-moi à créer le programme du boîtier maître et son interface web.

Le projet est sur GitHub : Googuytsu/PillarLed. Commence par lire README.md et visualiseur/colonne-audio.html. Les presets y sont déjà écrits en JavaScript et l'interface doit garder ce style. Si tu n'as pas accès au dépôt, demande-moi ces deux fichiers.

MATÉRIEL
- Maître : ESP32 (WROOM-32), programmé avec Arduino. Micro I2S INMP441 : SCK 26, WS 25, SD 33.
- Chaque module LED : ESP32-C3 SuperMini, matrice WS2812B de 16 x 16 pixels. LED sur GPIO 4. Fils vers les voisins : bas 0, haut 1, gauche 3, droite 5.
- Il peut aussi y avoir un module strobe, reconnu comme un type à part.
- Le maître parle aux modules en ESP-NOW. Tout doit rester sur le même canal que le Wi-Fi.

L'INTERFACE WEB
Servie par le maître, pensée d'abord pour le téléphone, en français, sans internet. Elle doit proposer :
1. Le choix du preset, avec couleurs, vitesse et luminosité.
2. La sensibilité du micro. En soirée, la salle est entre 80 et 100 dB. Le micro donne environ -26 dBFS à 94 dB, donc à peu près -40 à -20 dBFS dans cette plage. Je veux un curseur, un mode automatique, un seuil de silence et un vu-mètre en direct qui prévient si le son sature.
3. La forme détectée : une grille avec les modules reconnus, leur type et leur position.
4. Le dépôt d'images et de vidéos, affichées sur toute la forme, avec des effets qui réagissent au son : pulsation, zoom, décalage des couleurs, tremblement, vague.
5. Le strobe : un bouton d'arrêt toujours visible, un avertissement sur l'épilepsie avant le lancement, 4 flashs par seconde au maximum. Cette limite doit aussi être dans le programme du module, pas seulement dans la page.

IMAGES ET VIDÉOS
L'ESP32 ne sait pas lire un MP4 dans de bonnes conditions. Je pense que le navigateur doit faire le travail : recadrer, réduire à la taille de la forme, limiter à 10 ou 15 images par seconde, puis envoyer une petite animation que les modules gardent en mémoire. Vérifie cette idée, calcule la mémoire et le débit pour 4, 8 et 14 modules, et propose mieux si besoin.

CONTRAINTES
- Limiter chaque module à 2 A en 5 V dans le programme. La sécurité réelle viendra du matériel, ne présente pas cette limite comme suffisante.
- Si le maître ou le Wi-Fi disparaît, les modules passent sur une lumière douce et le strobe s'arrête.
- Le point d'accès Wi-Fi a un mot de passe.
- Les réglages survivent à une coupure de courant.

COMMENT TRAVAILLER AVEC MOI
Je veux comprendre et savoir le refaire seul. Explique la raison de chaque choix, avance par étapes que je peux tester, et fais-moi écrire les parties simples.
Commence par me poser tes questions, puis propose l'architecture et les messages échangés entre le maître et les modules. Vérifie les bibliothèques et leurs versions dans des sources à jour. Ensuite seulement, écris une première version avec une fausse forme et un faux son, que je peux ouvrir dans mon navigateur sans matériel.
