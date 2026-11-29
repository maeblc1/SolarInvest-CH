# SolarInvest CH — prototype, étape 4

Application Streamlit en anglais pour un projet de mathématiques financières HEC. Le moteur utilise les données originales, sans résultats de démonstration codés en dur. Le périmètre est un restaurant indépendant sous 100 000 kWh/an, sans batterie, puissance continue de 2–75 kWp (ou zéro), flux nominaux avant impôts.

## Installation locale (Mac / Windows / Linux)

1. Décompresser l'archive. Installer Python 3.10–3.12 si nécessaire. Ouvrir un terminal dans `SolarInvest_CH_app`.
2. Créer un environnement : `python3 -m venv .venv` (Windows : `py -m venv .venv`). Activer : `source .venv/bin/activate` (Windows PowerShell : `.venv\Scripts\Activate.ps1`).
3. Installer : `python -m pip install -r requirements.txt`.
4. Créer le dossier `data/` et copier **les cinq fichiers originaux déjà téléchargés** avec leurs noms exacts :

```
 data/
   Dataset 2.json
   commercial_hour_profile_EMPA.csv
   Rohdaten-Tarife-Standard-Produkt 2027.csv
   ogd60_rmp_quartalspreise.csv
   snb-data-SNB1A@SNB.NSS.KZS.EID-fr-selection-20261127_0831.csv
```

Les fichiers sources ne sont pas redistribués dans cette archive. Le fichier CESAR doit rester local tant que la licence n'est pas confirmée. Conserver aussi les autres années ElCom, les métadonnées et les PDF de l'étape 2 dans le dossier de recherche, même s'ils ne sont pas requis pour lancer le prototype. Si les cinq fichiers se trouvent ailleurs, entrer leur dossier dans la barre latérale ou définir `SOLARINVEST_DATA` (Mac : `export SOLARINVEST_DATA=/chemin/vers/dossier`).

5. Lancer : `python -m streamlit run app.py`. Ouvrir l'adresse locale affichée par Streamlit. Une connexion internet est facultative, sauf pour la récupération PVGIS par coordonnées.
6. Tests : `python -m pytest -q` (définir SOLARINVEST_DATA si le dossier par défaut n'est pas utilisé). Les tests numériques ont été exécutés avec les fichiers originaux. L'interface Streamlit et la requête réseau PVGIS n'ont pas pu être exécutées dans l'environnement de création ; à tester localement.

## Démonstration suggérée

- Baseline Lausanne, C2, 60 000 kWh/an, 150 m², CHF 50 000, taux 4.775%, revente 0.068 CHF/kWh : résultat attendu 27.470516 kWp, NPV CHF 56 237.18.
- Augmenter le budget à CHF 100 000 et la toiture à 250 m² : optimum intérieur ~36.09 kWp, NPV ~CHF 58 123.
- Mettre le prix d'achat à CHF 0.10/kWh : ne pas investir.
- Mettre le budget à CHF 8 000 : aucune installation admissible.
- Dans Sensitivity & methods : seuil de prix de référence ~12.83 ct/kWh, calcul direct et comparaison annuelle. Les graphes incluent les tailles théoriques hors contraintes pour montrer l'intérêt de l'optimisation.

## Structure du code

- `data_processing.py` : vérifie et harmonise les observations (UTC+1 fixe par défaut, passage d'année cyclique, 29 février local retiré), normalise les profils CESAR, lit les tarifs et calcule les références financières.
- `model.py` : fonction NPV, dérivées unilatérales, dichotomie, flux directs et seuil de rentabilité. Accélération via tri des points de rupture k=D/z et sommes cumulées : A_PV(x)=sum_{k<=x} c*k + x sum_{k>x} c, c=z/(J*(1+r)^t). La fonction exacte est affine par morceaux. La dichotomie recherche le changement de signe des pentes, puis les bornes et zéro sont comparés.
- `app.py` : interface, scénarios, graphiques, téléchargements des flux calculés.
- `test_model.py` : neuf tests, dont un calcul direct indépendant des sommes cumulées, une grille à 0.01 kWp, un cas invalide, un budget insuffisant, un cas non rentable.

## Précautions

Le modèle principal utilise un prix de reprise constant, pas le régime réglementaire exact au quart d'heure de 2027 ni un plancher dépendant de la capacité. Les tarifs ElCom sont des proxys du coût marginal évitable ; remplacer par la facture si possible. Les données PVGIS sont des estimations, CESAR est simulé (fuseau horaire inconnu). Les coûts et le taux de référence ne sont pas des devis/WACC individuels. Vérifier l'éligibilité et le texte juridique définitif. La puissance est continue : faire vérifier le nombre réel de modules par un installateur. Les données et les paramètres doivent être revalidés avant toute diffusion publique.

IA : ChatGPT a assisté la conception, la rédaction du code et les tests. Les étudiants doivent comprendre, vérifier et assumer le modèle, et documenter ces contributions dans les livrables. Voir SOURCES.md.
