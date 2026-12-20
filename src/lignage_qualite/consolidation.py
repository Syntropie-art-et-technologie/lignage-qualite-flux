"""Consolidation : du flux de ventes au rapport par événement.

Chaque ligne du rapport final porte la liste des lignes sources dont elle
descend : la provenance se lit dans le livrable lui-même. Deux recettes
coexistent, et leur écart raconte la qualité des données :
- recette brute — la somme telle que les sources la donnent ;
- recette contrôlée — la même somme, calculée sur les seules lignes qui
  passent les règles bloquantes du contrat (R3 plage, R4 référence,
  R5 doublon, R2 complétude de la quantité).
"""
from .qualite import lignes_en_anomalie

REGLES_BLOQUANTES = ("R2", "R3", "R4", "R5")


def _nombre(brut, defaut=0.0):
    try:
        return float(str(brut).replace(",", "."))
    except (TypeError, ValueError):
        return defaut


def consolider(sources, anomalies):
    _c, programmation = sources["programmation"]
    _c, billetterie = sources["billetterie"]
    _c, crm = sources["crm"]

    bloquees = set()
    for regle in REGLES_BLOQUANTES:
        bloquees |= lignes_en_anomalie(anomalies, regle)

    membres = {}
    for ligne in crm:
        membres[ligne["evenement_id"]] = membres.get(ligne["evenement_id"], 0) + int(
            _nombre(ligne.get("nb_billets")))

    rapport = []
    for evenement in programmation:
        eid = evenement["evenement_id"]
        lignes_evt = [l for l in billetterie if l["evenement_id"] == eid]
        billets = sum(int(_nombre(l.get("quantite"))) for l in lignes_evt)
        recette_brute = sum(
            _nombre(l.get("tarif_eur")) * _nombre(l.get("quantite")) for l in lignes_evt)
        lignes_ok = [l for l in lignes_evt if l["ligne_id"] not in bloquees]
        recette_controlee = sum(
            _nombre(l.get("tarif_eur")) * _nombre(l.get("quantite")) for l in lignes_ok)
        jauge = int(_nombre(evenement.get("jauge"))) or 0
        rapport.append({
            "evenement_id": eid,
            "titre": evenement["titre"],
            "date": evenement["date"],
            "salle": evenement["salle"],
            "jauge": jauge,
            "billets_vendus": billets,
            "taux_remplissage_pct": round(100.0 * billets / jauge, 1) if jauge else 0.0,
            "billets_membres_crm": membres.get(eid, 0),
            "recette_brute_eur": round(recette_brute, 2),
            "recette_controlee_eur": round(recette_controlee, 2),
            "ecart_eur": round(recette_brute - recette_controlee, 2),
            "lignage_sources": ";".join(sorted(l["ligne_id"] for l in lignes_evt)),
        })
    return rapport
