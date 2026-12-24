# Où acheter les composants

Liens relevés le 24 décembre 2026. Prix et stocks changent : vérifier avant de commander. Rien n'a été testé.

**Commander d'abord de quoi faire un seul module.** Il servira à mesurer les vraies tailles et la chaleur.

## Pour un module LED

| Pièce | Où | À vérifier |
|---|---|---|
| Matrice WS2812B 16 × 16, souple, 5 V | [AliExpress](https://de.aliexpress.com/item/4000544411175.html), [Bastelgarage](https://www.bastelgarage.ch/neopixel-flexmatrix-16x16-256-x-ws2812b-rgb-led) (CHF 51.90, stock à vérifier) | Taille 16 × 16 cm : certains vendeurs font 17 cm |
| ESP32-C3 SuperMini | [AliExpress](https://www.aliexpress.com/item/1005006391993583.html) | Version C3, pas S3 ni C6 |
| Convertisseur vers 5 V fixe, 2 à 3 A | [AliExpress, recherche](https://www.aliexpress.com/w/wholesale-dc-dc-converter-5v.html) | Entrée 36 V ou plus. Ceux de Bastelgarage que j'ai vus s'arrêtent à 24 ou 27 V : trop juste |
| Coupure thermique KSD9700, 70 °C | [AliExpress](https://www.aliexpress.com/item/1005006066594930.html) | Choisir « NC 70C », fermée au repos |
| Contacts à ressort, 5 broches, 2 A, sans aimant | [AliExpress](https://www.aliexpress.com/item/1005005147271307.html) | Prendre aussi les plots en face |
| Vis M3 × 16 à tête fraisée | Magasin de bricolage | Deux par module, une par pied |

Ajouter un fusible réarmable (PTC) et une diode de protection (TVS). Leur valeur est à faire choisir ou vérifier par un électronicien.

## Pour le boîtier maître

| Pièce | Où | À vérifier |
|---|---|---|
| Carte ESP32 | [Digitec](https://www.digitec.ch/en/s1/product/espressif-development-board-esp32-devkitm-1-development-boards-kits-21611155) | Celle-ci est une DevKitM-1, pas une WROOM-32 : broches à revérifier |
| Micro INMP441 | [AliExpress](https://www.aliexpress.com/item/32934187800.html) | Alimentation 3,3 V, jamais 5 V |
| Alimentation 24 V, 5 A | [Digitec, Mean Well GST120A24-R7B](https://www.digitec.ch/de/s1/product/meanwell-gst120a24-r7b-power-supply-voltage-converter-universal-chargers-17895125), [Galaxus, Exsys](https://galaxus.ch/de/s1/product/exsys-tischnetzteil-24v5a-universalladegeraet-59423260) | Prendre un bloc fermé de marque, pas un modèle sans nom |

## Où commander quoi

- **Alimentation :** Digitec ou Galaxus. C'est la pièce branchée au 230 V, à ne pas prendre au moins cher.
- **Matrices, puces, micro, contacts :** AliExpress, le moins cher, plus lent.
- **Dépannage rapide :** Bastelgarage, boutique suisse.
