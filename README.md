# Menus de la maison

Application web statique (GitHub Pages) pour la cuisine : recette du jour, planning sur 2 semaines, liste de courses.

- `index.html` : l'application (compatible Safari 15 / iPad Air 2).
- `menu.json` : le menu en cours, généré par `outils/planifier.py`.
- `data/recettes.json` : la bibliothèque de recettes ; `data/foyer.json` : réglages du foyer et jours de fête.

Générer un cycle de 14 jours (du lundi de retrait Drive au dimanche suivant) :

    python3 outils/planifier.py 2027-01-04 --graine 33 --soupes choufleur,carottes,butternut,minestrone [--prec idSamedi,idDimanche] [--eviter id,id] [--imposer 2026-12-22|soir=chili]
