# Où acheter les composants

La liste complète, avec les prix et le total selon le nombre de modules, est dans `docs/materiel.html`.

Liens relevés le 24 décembre 2026. Prix et stocks changent : vérifier avant de commander. Rien n'a été testé.

**Commander d'abord de quoi faire un seul module.** Il servira à mesurer les vraies tailles et la chaleur.

## Pour un module LED

| Pièce | Où | À vérifier |
|---|---|---|
| Matrice WS2812B 16 × 16, souple, 5 V | [AliExpress](https://de.aliexpress.com/item/4000544411175.html), [Bastelgarage](https://www.bastelgarage.ch/neopixel-flexmatrix-16x16-256-x-ws2812b-rgb-led) (CHF 51.90, stock à vérifier) | Taille 16 × 16 cm : certains vendeurs font 17 cm |
| ESP32-C3 SuperMini | [AliExpress](https://www.aliexpress.com/item/1005006391993583.html) | Version C3, pas S3 ni C6 |
| Convertisseur vers 5 V fixe, 2 A | [DigiKey, Traco TSR 2-2450](https://www.digikey.ch/de/products/detail/traco-power/TSR-2-2450/9383726) (CHF 11.97) | Entrée 36 V au plus. Ses 2 A alimentent aussi la puce : limiter les LED vers 1,6 A |
| Coupure thermique KSD9700, 70 °C | [AliExpress](https://www.aliexpress.com/item/1005006066594930.html) | Choisir « NC 70C », fermée au repos |
| Contacts à ressort, 5 broches, 2 A, sans aimant | [AliExpress](https://www.aliexpress.com/item/1005005147271307.html) | Prendre aussi les plots en face |
| Vis M3 × 10 à tête fraisée | Magasin de bricolage | Deux par module, une par pied |

Ajouter un fusible réarmable (PTC) et une diode de protection (TVS). Leur valeur est à faire choisir ou vérifier par un électronicien.

## Pour le boîtier maître

| Pièce | Où | À vérifier |
|---|---|---|
| Carte ESP32 WROOM-32 | [BerryBase](https://www.berrybase.ch/en/esp32-nodemcu-development-board) (CHF 6.80) | Prendre une carte avec USB, pas le module nu |
| Micro INMP441 | [MikroShop](https://mikroshop.ch/Sensor.html?gruppe=6&artikel=2602) (CHF 2.35), [AliExpress](https://www.aliexpress.com/item/32934187800.html) | Alimentation 3,3 V, jamais 5 V |
| Alimentation 24 V, 2,5 A, une par colonne de quatre modules | [Simpex, Mean Well GST60A24-P1J](https://www.simpex.ch/en/shop/power-supplies/power-supplies-ac-dc/desktop-power-supplies/gst60a24-p1j/) (CHF 17.30 avec TVA) | Câble secteur vendu à part. La GST120A24-R7B a une fiche à 4 broches, pas la prise 5,5 × 2,1 mm du modèle |

## Où commander quoi

- **Alimentation :** Simpex. C'est la pièce branchée au 230 V, à ne pas prendre au moins cher.
- **Matrices, puces, micro, contacts :** AliExpress, le moins cher, plus lent.
- **Dépannage rapide :** Bastelgarage, boutique suisse.
