# Sources et paramètres — registre de provenance

Les dates ci-dessous sont les dates de publication/extraction lorsqu'elles sont contenues dans les fichiers ; la date exacte de téléchargement par l'équipe n'est pas connue pour tous les datasets. Contrôle local : 29 novembre 2026. Les références déjà établies dans les étapes précédentes sont reprises, sans nouvelle vérification en ligne dans cette étape.

| Source | Fichier / période | Variables / transformation |
|---|---|---|
| ElCom, [Données tarifaires et visualisation](https://www.elcom.admin.ch/fr/donnees-tarifaires-et-visualisation) | Rohdaten 2027 ; tarifs annoncés | energie, abgaben, netznutzung, netzzuschlag : ct/kWh → CHF/kWh ; somme hors comptage ; sélection commune, GRD et catégorie ; lignes incomplètes exclues. C2 Lausanne : 0.29813. |
| European Commission, JRC, [PVGIS API](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en) | Dataset 2.json, 2019–2023, Lausanne 46.52/6.63, 1 kWp, 30°, sud, pertes 14%, SARAH3 | time (UTC), P (W) → kWh/kWp par créneau d'une heure ; décalage UTC+1 fixe, suppression du 29 février local. |
| JASM (2020), [CESAR, version 17 septembre](https://data.sccer-jasm.ch/demand-hourly-profile-retrofits-cesar/2020-09-17/) | commercial_hour_profile_EMPA.csv, profils simulés 8760 h | Date/Time, Building_type, Construction_period, retrofit_scenario, Electricity demand [J](Hourly) ; restaurants, normalisation par somme ; licence et fuseau non renseignés. |
| OFEN, [Prix de marché de référence](https://www.bfe.admin.ch/fr/prix-de-marche-de-reference) | ogd60_rmp_quartalspreise.csv, T3 2023–T3 2026 | Year, Period, Volume_pv_MWh, Price_pv_CHF_MWh ; moyenne pondérée T1–T3 2026 divisée par 1000 : 0.068000929 CHF/kWh, arrondie à 0.068. |
| BNS, [Taux au comptant](https://data.snb.ch/fr/topics/ziredev/chart/rendeidglfzch) | SNB1A@SNB.NSS.KZS.EID, publié 27.11.2026 08:31 | J10M0, P1D_L ; dernière valeur valide 26.11.2026 : 0.575%, divisée par 100 ; valeurs manquantes exclues. |
| Damodaran (2026, juillet), [Country risk](https://aswathdamodaran.blogspot.com/2026/07/country-risk-drivers-measures-and.html) | estimation publiée, pas de fichier Excel archivé | ERP marché mature 4.20%, bêta 1 supposé ; taux = 4.775%. |
| Bloch, Sauter & Jacqmin (2026), [Observation des prix de marché photovoltaïque 2025](https://pubdb.bfe.admin.ch/fr/publication/download/12694), p.17 | régression publiée | CAPEX = 5278 CHF + 1628 CHF/kWp × x, valable 2–75 kWp. |
| Conseil fédéral (2026), [Modification OEneR](https://pubdb.bfe.admin.ch/fr/publication/download/12906), annexe 2.1 | PDF provisoire, barèmes jusqu'au 31.03.2027 et dès 01.04.2027 | 360/300 ou 400/340 CHF/kWp par tranche ; éligibilité et versement supposés. |
| Jordan & Kurtz (2013), [Photovoltaic degradation rates](https://doi.org/10.1002/pip.1182) | benchmark scientifique | dégradation 0.5%/an. |
| Stickelberger & Bucher (2022), [Photovoltaïque et consommation propre dans les transports publics](https://www.swissolar.ch/01_wissen/photovoltaik/projekte/pv-im-oev/pv_dans_les_transport_publics_leitfaden_fr_01.pdf) | benchmark institutionnel | 0.03 CHF/kWh OPEX supposé, incluant provision onduleur. |
| Swissolar, [Potentiel énergétique](https://www.swissolar.ch/fr/connaissances/planification-et-mise-en-oeuvre/potentiel-energetique) | benchmark de dimensionnement | 0.2 kWp/m² indicatif. |

Hypothèses : restaurant fictif, C=60 000 kWh/an, budget=50 000 CHF, toiture=150 m², 25 ans, prix constants en termes nominaux, valeur résiduelle nulle, flux avant impôts, paiement de la subvention à la fin de l'année 1. Les cinq années PVGIS sont équipondérées, non des probabilités estimées.
