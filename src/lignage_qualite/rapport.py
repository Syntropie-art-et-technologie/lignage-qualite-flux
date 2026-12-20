"""Rapports : anomalies structurées, propagation tracée, lecture humaine.

Le rapport d'anomalies relie chaque anomalie à son effet : pour les règles
qui touchent la billetterie, il nomme l'événement du rapport final dont le
chiffre descend de la ligne fautive. La chaîne source → contrôle →
consolidation → rapport se parcourt dans les deux sens.
"""
import csv
import html
import json
import os

COLONNES_RAPPORT = [
    "evenement_id", "titre", "date", "salle", "jauge", "billets_vendus",
    "taux_remplissage_pct", "billets_membres_crm", "recette_brute_eur",
    "recette_controlee_eur", "ecart_eur", "lignage_sources",
]


def ecrire_rapport_final(rapport, chemin):
    with open(chemin, "w", newline="", encoding="utf-8") as flux:
        ecr = csv.DictWriter(flux, fieldnames=COLONNES_RAPPORT)
        ecr.writeheader()
        for ligne in rapport:
            ecr.writerow(ligne)
    return chemin


def propagation(anomalies, rapport):
    """Pour chaque anomalie de billetterie, l'événement du rapport impacté."""
    par_ligne = {}
    for ligne in rapport:
        for source in ligne["lignage_sources"].split(";"):
            if source:
                par_ligne[source] = ligne["evenement_id"]
    effets = []
    for anomalie in anomalies:
        if anomalie["source"] != "billetterie":
            continue
        evt = par_ligne.get(anomalie["ligne"])
        effets.append({
            **anomalie,
            "impacte": ("rapport_final.csv / evenement " + evt) if evt
                       else "aucune ligne du rapport (ligne écartée en amont)",
        })
    return effets


def ecrire_anomalies(anomalies, rapport, chemin_json):
    document = {
        "contrat": "lignage-qualite-flux — contrat de données v1",
        "nb_anomalies": len(anomalies),
        "anomalies": anomalies,
        "propagation": propagation(anomalies, rapport),
    }
    with open(chemin_json, "w", encoding="utf-8") as flux:
        json.dump(document, flux, ensure_ascii=False, indent=2)
    return chemin_json


def ecrire_lecture_html(rapport, anomalies, chemin):
    effets = {(e["regle"], e["ligne"]): e["impacte"]
              for e in propagation(anomalies, rapport)}
    lignes_anomalies = "\n".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            html.escape(a["regle"]), html.escape(a["source"]),
            html.escape(a["ligne"]), html.escape(a["champ"]),
            html.escape(a["valeur"]),
            html.escape(effets.get((a["regle"], a["ligne"]), "—")))
        for a in anomalies)
    lignes_rapport = "\n".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{:,.2f}</td><td>{:,.2f}</td><td>{:,.2f}</td></tr>".format(
            html.escape(l["evenement_id"]), html.escape(l["titre"]),
            l["billets_vendus"], l["recette_brute_eur"],
            l["recette_controlee_eur"], l["ecart_eur"])
        for l in rapport)
    page = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Lignage et qualité des flux — rapport de démonstration</title>
<style>body{{font-family:Georgia,serif;margin:2rem auto;max-width:62rem;color:#14213d}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{border:1px solid #9db4d0;padding:.35rem .5rem;text-align:left}}
h1,h2{{color:#0b3d91}}</style></head><body>
<h1>Lignage et qualité des flux — lieu culturel fictif</h1>
<p>Rapport généré par le pipeline : trois sources, un contrat de données,
une consolidation dont chaque chiffre cite ses lignes sources.</p>
<h2>Rapport par événement</h2>
<table><tr><th>Événement</th><th>Titre</th><th>Billets</th><th>Recette brute (€)</th><th>Recette contrôlée (€)</th><th>Écart (€)</th></tr>
{rapport}</table>
<h2>Anomalies détectées et propagation</h2>
<table><tr><th>Règle</th><th>Source</th><th>Ligne</th><th>Champ</th><th>Valeur</th><th>Impact dans le rapport final</th></tr>
{anomalies}</table>
<p>Syntropie — démonstrateur des méthodes DS02, DS03 et DS04. Données synthétiques.</p>
</body></html>""".format(rapport=lignes_rapport, anomalies=lignes_anomalies)
    with open(chemin, "w", encoding="utf-8") as flux:
        flux.write(page)
    return chemin


def resumer(rapport, anomalies):
    return {
        "evenements": len(rapport),
        "anomalies": len(anomalies),
        "ecart_total_eur": round(sum(l["ecart_eur"] for l in rapport), 2),
    }
