"""Émission d'événements de lignage au format OpenLineage (sous-ensemble).

Chaque exécution d'un job produit un événement START puis un événement
COMPLETE (ou FAIL), avec un identifiant d'exécution partagé, les jeux de
données en entrée et en sortie, et une facette de schéma pour chaque sortie.
Le format suit le modèle d'objets OpenLineage (run, job, inputs, outputs,
facets) et s'écrit en JSON Lines : un backend ouvert de type DataHub ou
OpenMetadata peut ingérer ces événements, et un lecteur humain peut suivre
la provenance de chaque résultat sans outil supplémentaire.
"""
import json
import uuid
from datetime import datetime, timezone

NAMESPACE = "syntropie.lignage-qualite-flux"
PRODUCER = "https://github.com/Syntropie-art-et-technologie/lignage-qualite-flux"
SCHEMA_URL = "https://openlineage.io/spec/1-0-5/OpenLineage.json"


def nouvel_run_id():
    return str(uuid.uuid4())


def _horodatage():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def evenement(run_id, type_evenement, job, entrees, sorties):
    """Construit un événement de lignage (dict prêt à sérialiser)."""
    return {
        "eventType": type_evenement,
        "eventTime": _horodatage(),
        "run": {"runId": run_id},
        "job": {"namespace": NAMESPACE, "name": job},
        "inputs": [{"namespace": NAMESPACE, "name": nom} for nom in entrees],
        "outputs": [
            {
                "namespace": NAMESPACE,
                "name": nom,
                "facets": {
                    "schema": {
                        "_producer": PRODUCER,
                        "_schemaURL": "https://openlineage.io/spec/facets/1-0-0/SchemaDatasetFacet.json",
                        "fields": [{"name": c, "type": "string"} for c in colonnes],
                    }
                },
            }
            for nom, colonnes in sorties
        ],
        "producer": PRODUCER,
        "schemaURL": SCHEMA_URL,
    }


class JournalLignage:
    """Accumule les événements d'une exécution et les écrit en JSON Lines."""

    def __init__(self):
        self.run_id = nouvel_run_id()
        self.evenements = []

    def demarrer(self, job, entrees):
        self.evenements.append(
            evenement(self.run_id, "START", job, entrees, [])
        )

    def terminer(self, job, entrees, sorties):
        self.evenements.append(
            evenement(self.run_id, "COMPLETE", job, entrees, sorties)
        )

    def ecrire(self, chemin):
        with open(chemin, "w", encoding="utf-8") as flux:
            for evt in self.evenements:
                flux.write(json.dumps(evt, ensure_ascii=False) + "\n")
        return chemin
