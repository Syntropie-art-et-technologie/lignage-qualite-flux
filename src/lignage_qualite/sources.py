"""Chargement des sources du lieu culturel fictif.

Trois exports tels qu'un lieu les produit réellement : la billetterie
(ventes par canal), le CRM (réservations des membres) et le tableur de
programmation (événements, salles, jauges). Les lectures restent en texte :
chaque valeur garde sa forme d'origine jusqu'au contrôle, pour que le
rapport d'anomalies cite exactement ce que la source contient.
"""
import csv
import os

COLONNES = {
    "billetterie": ["ligne_id", "evenement_id", "canal", "tarif_eur", "quantite", "date_vente"],
    "crm": ["membre_id", "evenement_id", "nb_billets", "date_reservation"],
    "programmation": ["evenement_id", "titre", "date", "salle", "jauge"],
}


def charger(dossier, nom):
    """Lit un CSV source et renvoie (colonnes, lignes en dicts de chaînes)."""
    chemin = os.path.join(dossier, nom + ".csv")
    with open(chemin, newline="", encoding="utf-8") as flux:
        lecteur = csv.DictReader(flux)
        colonnes = lecteur.fieldnames or []
        lignes = [dict(ligne) for ligne in lecteur]
    return colonnes, lignes


def charger_tout(dossier):
    return {nom: charger(dossier, nom) for nom in COLONNES}
