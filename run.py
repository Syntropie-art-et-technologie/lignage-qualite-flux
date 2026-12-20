#!/usr/bin/env python3
"""Point d'entrée du pipeline lignage + qualité.

Enchaîne les trois jobs du démonstrateur, chacun journalisé en lignage
OpenLineage : controle_qualite → consolidation → rapports.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from lignage_qualite import consolidation, qualite, rapport, sources
from lignage_qualite.lignage import JournalLignage


def executer(dossier_data, dossier_sortie):
    os.makedirs(dossier_sortie, exist_ok=True)
    journal = JournalLignage()

    chargees = sources.charger_tout(dossier_data)

    journal.demarrer("controle_qualite", list(sources.COLONNES))
    anomalies = qualite.controler(chargees)
    journal.terminer("controle_qualite", list(sources.COLONNES),
                     [("anomalies", ["regle", "source", "ligne", "champ", "valeur"])])

    journal.demarrer("consolidation", list(sources.COLONNES))
    lignes_rapport = consolidation.consolider(chargees, anomalies)
    journal.terminer("consolidation", list(sources.COLONNES),
                     [("rapport_final", rapport.COLONNES_RAPPORT)])

    journal.demarrer("rapports", ["rapport_final", "anomalies"])
    chemin_final = rapport.ecrire_rapport_final(
        lignes_rapport, os.path.join(dossier_sortie, "rapport_final.csv"))
    chemin_anomalies = rapport.ecrire_anomalies(
        anomalies, lignes_rapport, os.path.join(dossier_sortie, "rapport_anomalies.json"))
    chemin_html = rapport.ecrire_lecture_html(
        lignes_rapport, anomalies, os.path.join(dossier_sortie, "rapport.html"))
    journal.terminer("rapports", ["rapport_final", "anomalies"],
                     [("rapport_final.csv", rapport.COLONNES_RAPPORT),
                      ("rapport_anomalies.json", ["contrat", "nb_anomalies", "anomalies", "propagation"]),
                      ("rapport.html", [])])

    chemin_lignage = journal.ecrire(os.path.join(dossier_sortie, "lignage.jsonl"))
    bilan = rapport.resumer(lignes_rapport, anomalies)
    bilan["fichiers"] = {
        "rapport_final": chemin_final,
        "anomalies": chemin_anomalies,
        "lecture_html": chemin_html,
        "lignage_openlineage": chemin_lignage,
    }
    return bilan


def main():
    ici = os.path.dirname(os.path.abspath(__file__))
    parseur = argparse.ArgumentParser(description="Pipeline lignage et qualité — Syntropie")
    parseur.add_argument("--data", default=os.path.join(ici, "data"))
    parseur.add_argument("--output-dir", default=os.path.join(ici, "output"))
    args = parseur.parse_args()
    bilan = executer(args.data, args.output_dir)
    print(json.dumps(bilan, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
