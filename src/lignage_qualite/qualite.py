"""Contrat de données et contrôles automatisés de qualité (méthode DS04).

Le contrat déclare, pour chaque source, ses colonnes, ses champs obligatoires
et ses règles vérifiables. Chaque contrôle produit des anomalies structurées :
règle, source, ligne, valeur observée, explication. Le pipeline signale ;
la correction relève d'une décision humaine documentée.

Règles du démonstrateur :
- R1 schéma — les colonnes déclarées sont présentes dans l'export.
- R2 complétude — les champs obligatoires portent une valeur.
- R3 plage — le tarif unitaire reste dans la plage plausible d'un billet
  de lieu culturel (0 à 120 €). C'est cette règle qui détecte l'erreur
  signature du démonstrateur : des tarifs saisis en centimes.
- R4 intégrité référentielle — chaque événement vendu existe dans la
  programmation.
- R5 doublons — deux lignes strictement identiques signalent une double
  saisie ou un double export.
- R6 cohérence — une quantité de billets vaut au moins 1.
"""
from .sources import COLONNES

TARIF_MAX_PLAUSIBLE = 120.0

OBLIGATOIRES = {
    "billetterie": ["ligne_id", "evenement_id", "tarif_eur", "quantite"],
    "crm": ["membre_id", "evenement_id", "nb_billets"],
    "programmation": ["evenement_id", "titre", "jauge"],
}


def _anomalie(regle, source, ligne_id, champ, valeur, explication):
    return {
        "regle": regle,
        "source": source,
        "ligne": ligne_id,
        "champ": champ,
        "valeur": valeur,
        "explication": explication,
    }


def controler(sources):
    """Applique le contrat aux trois sources ; renvoie la liste des anomalies."""
    anomalies = []

    # R1 — schéma
    for nom, (colonnes, _lignes) in sources.items():
        for colonne in COLONNES[nom]:
            if colonne not in colonnes:
                anomalies.append(_anomalie(
                    "R1", nom, "-", colonne, "",
                    "Colonne déclarée absente de l'export."))

    # R2 — complétude, R6 — cohérence des quantités
    for nom, (_colonnes, lignes) in sources.items():
        id_col = "ligne_id" if nom == "billetterie" else (
            "membre_id" if nom == "crm" else "evenement_id")
        for ligne in lignes:
            for champ in OBLIGATOIRES[nom]:
                if ligne.get(champ, "") == "":
                    anomalies.append(_anomalie(
                        "R2", nom, ligne.get(id_col, "?"), champ, "",
                        "Champ obligatoire vide."))
            for champ_qte in ("quantite", "nb_billets"):
                brut = ligne.get(champ_qte, "")
                if brut != "":
                    try:
                        if int(brut) < 1:
                            anomalies.append(_anomalie(
                                "R6", nom, ligne.get(id_col, "?"), champ_qte, brut,
                                "Quantité inférieure à 1."))
                    except ValueError:
                        anomalies.append(_anomalie(
                            "R6", nom, ligne.get(id_col, "?"), champ_qte, brut,
                            "Quantité illisible comme nombre entier."))

    # R3 — plage de tarif (billetterie)
    _c, billetterie = sources["billetterie"]
    for ligne in billetterie:
        brut = ligne.get("tarif_eur", "")
        if brut == "":
            continue
        try:
            tarif = float(brut.replace(",", "."))
        except ValueError:
            anomalies.append(_anomalie(
                "R3", "billetterie", ligne["ligne_id"], "tarif_eur", brut,
                "Tarif illisible comme nombre."))
            continue
        if tarif < 0 or tarif > TARIF_MAX_PLAUSIBLE:
            anomalies.append(_anomalie(
                "R3", "billetterie", ligne["ligne_id"], "tarif_eur", brut,
                "Tarif hors de la plage plausible (0 à %g €) : saisie en "
                "centimes probable (×100)." % TARIF_MAX_PLAUSIBLE))

    # R4 — intégrité référentielle vers la programmation
    _c, programmation = sources["programmation"]
    connus = {ligne["evenement_id"] for ligne in programmation}
    for nom in ("billetterie", "crm"):
        _c, lignes = sources[nom]
        id_col = "ligne_id" if nom == "billetterie" else "membre_id"
        for ligne in lignes:
            if ligne.get("evenement_id", "") not in connus:
                anomalies.append(_anomalie(
                    "R4", nom, ligne.get(id_col, "?"), "evenement_id",
                    ligne.get("evenement_id", ""),
                    "Événement absent de la programmation."))

    # R5 — doublons exacts (billetterie)
    vus = {}
    for ligne in billetterie:
        signature = tuple(ligne.get(c, "") for c in COLONNES["billetterie"][1:])
        if signature in vus:
            anomalies.append(_anomalie(
                "R5", "billetterie", ligne["ligne_id"], "-",
                "copie de " + vus[signature],
                "Ligne strictement identique à une ligne déjà présente."))
        else:
            vus[signature] = ligne["ligne_id"]

    return anomalies


def lignes_en_anomalie(anomalies, regle=None):
    """Identifiants des lignes de billetterie touchées (par règle si précisée)."""
    return {
        a["ligne"] for a in anomalies
        if a["source"] == "billetterie" and (regle is None or a["regle"] == regle)
    }
