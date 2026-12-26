# Où acheter les composants

La liste complète, avec les prix et le total selon le nombre de modules, est dans `docs/materiel.html`.

Liens relevés le 24 décembre 2026. Prix et stocks changent : vérifier avant de commander. Rien n'a été testé.

**Commander d'abord de quoi faire deux prototypes**, pour vérifier que les modules s'attachent bien ensemble. Ils serviront aussi à mesurer les vraies tailles et la chaleur.

## Pour un module LED

| Pièce | Où | À vérifier |
|---|---|---|
| Matrice WS2812B 16 × 16, souple, 5 V | [AliExpress](https://de.aliexpress.com/item/4000544411175.html), [Bastelgarage](https://www.bastelgarage.ch/neopixel-flexmatrix-16x16-256-x-ws2812b-rgb-led) (CHF 51.90, stock à vérifier) | Taille 16 × 16 cm : certains vendeurs font 17 cm |
| ESP32-C3 SuperMini | [AliExpress](https://www.aliexpress.com/item/1005006391993583.html) | Version C3, pas S3 ni C6 |
| Convertisseur vers 5 V | [Bastelgarage, Waveshare 6-36 V](https://www.bastelgarage.ch/6-36v-auf-5v-3-3v-4a-dc-dc-buck-abwartswandler-step-down) (CHF 6.90), [DigiKey, Traco TSR 2-2450](https://www.digikey.ch/de/products/detail/traco-power/TSR-2-2450/9383726) (CHF 11.97) | Entrée 36 V au plus. Limiter les LED vers 1,6 A dans les deux cas. Le Waveshare mesure 33 × 16 mm : logement à redessiner |
| Coupure thermique KSD9700, 60 °C | [AliExpress](https://www.aliexpress.com/item/1005006066594930.html) | Choisir « NC 60C », fermée au repos. Le filament se déforme sous charge dès 68 °C |
| Contacts à ressort, 5 broches, pas de 2,54 mm, sans aimant | [AliExpress](https://www.aliexpress.com/item/1005005147271307.html), ou la référence du modèle : [Mill-Max 825-22-005-10-001101](https://www.mill-max.com/products/datasheet/sockets/825-22-005-10-001101) | Barrette de 12,7 × 2,54 mm, course de 2,3 mm, 2 A par broche au moins. Annonce AliExpress non vérifiée sur ces cotes. Deux barrettes par module |
| Carte à plots, 13 × 7,6 × 1,6 mm | À faire fabriquer, ou plaque à trous étamée pour un essai | Cinq plots au pas de 2,54 mm. Deux par module, une par pied |
| Bornes à levier Wago 221-415, 5 fils | [AliExpress](https://www.aliexpress.com/w/wholesale-wago-terminals.html) | Deux par module, pour le 24 V et sa masse |
| Bornes à levier Wago 221-413, 3 fils | [AliExpress](https://www.aliexpress.com/w/wholesale-wago-221-413.html), [RS](https://ch.rs-online.com/web/p/products/8837548) (CHF 7.14 les 10) | Deux par module, pour le 5 V et sa masse : convertisseur, LED, puce. Deux par pied. Prendre la marque Wago, pas une copie. Dénuder 11 mm |
| Vis M3 × 10 à tête fraisée | Magasin de bricolage | Deux par module, cinq par pied : le loquet et la trappe |

Protections : fusible rapide 2 A pour deux modules, puis dans chaque module un PTC 0,9 A (60 V au moins), une diode TVS 1.5KE30A et un condensateur 100 µF 50 V côté 24 V, une diode TVS 1.5KE6.8A côté 5 V. Calculs, limites et sources dans `docs/materiel.html`. Rien n'a été mesuré : faire contrôler le montage avant un usage en public ou sans surveillance.

## Pour le boîtier maître

| Pièce | Où | À vérifier |
|---|---|---|
| Carte ESP32 WROOM-32 | [BerryBase](https://www.berrybase.ch/en/esp32-nodemcu-development-board) (CHF 6.80) | Prendre une carte avec USB, pas le module nu |
| Micro INMP441 | [MikroShop](https://mikroshop.ch/Sensor.html?gruppe=6&artikel=2602) (CHF 2.35), [AliExpress](https://www.aliexpress.com/item/32934187800.html) | Alimentation 3,3 V, jamais 5 V |
| Alimentation 24 V, 1,5 A, pour deux modules au plus | [Bastelgarage, Waveshare](https://www.bastelgarage.ch/24v-dc-1500ma-netzteil-ac-dc-adapter-5-5mm-2-1mm-stecker-waveshare) (CHF 16.90) | Demander la forme de la fiche secteur |
| Alimentation 24 V, 2,5 A, une par colonne de quatre modules | [Simpex, Mean Well GST60A24-P1J](https://www.simpex.ch/en/shop/power-supplies/power-supplies-ac-dc/desktop-power-supplies/gst60a24-p1j/) (CHF 17.30 avec TVA) | Câble secteur vendu à part. La GST120A24-R7B a une fiche à 4 broches, pas la prise 5,5 × 2,1 mm du modèle |

## Où commander quoi

Deux colis pour les prototypes :

- **AliExpress :** matrices, puces, micro, contacts, protections. Le moins cher, plus lent. Tout payer en une fois, en « livraison combinée » quand elle est proposée.
- **Bastelgarage :** alimentation, convertisseurs, fils, vis, filament, fer à souder. L'alimentation est branchée au 230 V : ne pas la prendre au moins cher.

À partir de trois modules, ajouter Simpex pour une alimentation de 2,5 A par colonne de quatre.
