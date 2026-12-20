# Lignage et qualité des flux — suivre une erreur de la source au rapport

*Un projet du laboratoire public de [Syntropie](https://syntropie.netlify.app), agence de production et d'ingénierie culturelle — Paris.*
*Contact : syntropie.art@gmail.com*

---

## Français

### Ce que démontre ce projet

Les méthodes **DS02 (cartographie architecturale des flux)**, **DS03 (lignage, provenance et reproductibilité)** et **DS04 (contrats de données et contrôle automatisé de qualité)** du chantier « Science des données × Ingénierie de systèmes » de Syntropie, réunies dans le service **« Cartographie des systèmes de données »** (offre O1 du chantier) : suivre le parcours des informations d'un lieu culturel entre ses outils, identifier où elles se perdent, se dupliquent ou deviennent difficiles à expliquer — et le prouver, ligne par ligne.

Le démonstrateur assemble les trois exports qu'un lieu produit réellement — billetterie, CRM des membres, tableur de programmation — et contient la **démonstration signature** de la méthode : une erreur volontaire est semée dans la source billetterie (les tarifs de l'atelier EVT-003 saisis en centimes, 1 500 au lieu de 15,00 €). Le pipeline la détecte par la règle de plage du contrat de données, trace sa propagation jusqu'au rapport final — la recette brute de l'événement gonfle à 56 700 € — et publie la recette contrôlée, calculée sur les seules lignes conformes, avec l'écart explicite : **57 456 € d'écart total tracé**, doublon compris. Chaque chiffre du rapport cite les lignes sources dont il descend.

### Le service vendable

Un lieu, un réseau ou une agence reçoit, en dix jours ouvrés : la cartographie de ses flux entre outils, équipes et documents ; un contrat de données exécutable (schéma, complétude, plages, intégrité référentielle, doublons, cohérence) ; le journal de lignage de ses traitements au format **OpenLineage**, ingérable par DataHub ou OpenMetadata ; et un rapport d'anomalies où chaque écart est relié à sa source et à son effet. Le diagnostic archives et collections de la recherche de marché du chantier décline cette même méthode sur les corpus patrimoniaux.

### Phasage

- **Phase 1 — Jackson Cardoso Leite + IA (ce démonstrateur).** Cartographie des flux, contrat de données, contrôles automatisés, lignage OpenLineage, rapport d'anomalies et de propagation : la chaîne complète tourne sur les exports du client, en données hébergées dans son périmètre.
- **Phase 2 — Brendon Lucas Pereira da Silva, data scientist senior, dans le cadre d'un service contracté à rémunération garantie.** La phase 2 mobilise ses compétences d'industrialisation : instrumentation des traitements **PySpark** et des pipelines complexes, lignage à grande échelle sur **Databricks / Snowflake**, contrôles statistiques avancés et détection des changements de distribution, reproductibilité des plateformes de données. Son intervention démarre à la signature du contrat de service, sur des schémas et des données synthétiques, anonymisées ou publiques en phase d'ingénierie distante.

### Architecture

```
lignage-qualite-flux/
├── data/                     # trois sources synthétiques du lieu fictif
│   ├── billetterie.csv       # ventes par canal — contient l'erreur semée
│   ├── crm.csv               # réservations des membres
│   └── programmation.csv     # événements, salles, jauges
├── src/lignage_qualite/
│   ├── sources.py            # chargement en texte, formes d'origine conservées
│   ├── qualite.py            # le contrat de données : règles R1 à R6
│   ├── consolidation.py      # rapport par événement, double recette, provenance par ligne
│   ├── lignage.py            # événements OpenLineage (START / COMPLETE, facette de schéma)
│   └── rapport.py            # anomalies + propagation, rapport final, lecture HTML
├── run.py                    # point d'entrée : contrôle → consolidation → rapports
├── tests/                    # 5 tests : erreur détectée, propagation, lignage, contrat
└── output/                   # rapport_final.csv, rapport_anomalies.json, lignage.jsonl, rapport.html
```

Bibliothèque standard Python uniquement : le démonstrateur s'exécute partout, et sa structure épouse celle que la phase 2 industrialise.

### Utilisation

```bash
python run.py --data data --output-dir output
python -m unittest discover -s tests -v
```

Le rapport de démonstration annonce : 6 événements, 7 anomalies, un écart total de 57 456 € entre recette brute et recette contrôlée — chaque euro de cet écart est relié à sa ligne source dans `rapport_anomalies.json`.

### Licence

MIT — voir `LICENSE`. Données synthétiques, générées pour la démonstration ; aucune donnée personnelle.
