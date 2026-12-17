# Menus de la maison

Application web statique (GitHub Pages) pour la cuisine : recette du jour, planning sur 2 semaines, liste de courses.

- `index.html` : l'application (compatible Safari 15 / iPad Air 2).
- `menu.json` : le menu en cours, généré par `outils/planifier.py`.
- `data/recettes.json` : la bibliothèque de recettes ; `data/foyer.json` : réglages du foyer et jours de fête.

Générer un cycle de 14 jours (du lundi de retrait Drive au dimanche suivant) :

    python3 outils/planifier.py 2027-01-04 --graine 33 --soupes choufleur,carottes,butternut,minestrone [--prec idSamedi,idDimanche] [--reserve idMer1,idMer2,idVen] [--eviter id,id] [--imposer 2026-12-22|soir=chili]

## Fournées de 4 ou 6 parts

Chaque semaine : lundi et mardi on cuisine 6 parts (ce soir, un déjeuner, un deuxième soir trois jours plus tard, une part au congélateur) ; samedi et dimanche 4 parts (ce soir, déjeuner du lundi ou du mardi, une part au congélateur). Jeudi et vendredi soir on réchauffe. Le mercredi soir de la semaine 2 (et de la semaine 1 si `--reserve` est donné) se fait avec la réserve du congélateur. `menu.json` donne dans `suite` les valeurs `--prec` et `--reserve` du cycle suivant.
