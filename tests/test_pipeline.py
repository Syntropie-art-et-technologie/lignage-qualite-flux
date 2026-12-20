"""Tests du pipeline lignage + qualité.

Le cœur de la démonstration tient en trois affirmations vérifiées ici :
l'erreur injectée (tarifs en centimes sur EVT-003) est détectée par la
règle R3 ; sa propagation jusqu'au rapport final est tracée ligne à ligne ;
le lignage OpenLineage couvre chaque job et chaque livrable.
"""
import json
import os
import sys
import tempfile
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "src"))
sys.path.insert(0, RACINE)

from lignage_qualite import consolidation, qualite, sources  # noqa: E402
import run as lanceur  # noqa: E402


class TestErreurInjectee(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = sources.charger_tout(os.path.join(RACINE, "data"))
        cls.anomalies = qualite.controler(cls.sources)
        cls.rapport = consolidation.consolider(cls.sources, cls.anomalies)

    def test_tarifs_en_centimes_detectes_par_r3(self):
        r3 = [a for a in self.anomalies if a["regle"] == "R3"]
        self.assertEqual({a["ligne"] for a in r3}, {"B-009", "B-010", "B-011", "B-012"})
        self.assertTrue(all(a["valeur"] in ("1500", "1200") for a in r3))

    def test_autres_regles_du_contrat(self):
        regles = {}
        for a in self.anomalies:
            regles.setdefault(a["regle"], set()).add(a["ligne"])
        self.assertIn("B-023", regles.get("R4", set()))   # événement inconnu
        self.assertIn("B-022", regles.get("R5", set()))   # doublon de B-001
        self.assertIn("B-024", regles.get("R2", set()))   # quantité manquante

    def test_propagation_jusqua_au_rapport(self):
        evt3 = next(l for l in self.rapport if l["evenement_id"] == "EVT-003")
        # Recette brute gonflée par les centimes : 1500×12 + 1500×9 + 1200×14 + 1200×7
        self.assertEqual(evt3["recette_brute_eur"], 56700.0)
        # Recette contrôlée : les quatre lignes fautives sont écartées
        self.assertEqual(evt3["recette_controlee_eur"], 0.0)
        self.assertEqual(evt3["ecart_eur"], 56700.0)
        for fautive in ("B-009", "B-010", "B-011", "B-012"):
            self.assertIn(fautive, evt3["lignage_sources"])

    def test_ecarts_des_autres_evenements(self):
        par_id = {l["evenement_id"]: l for l in self.rapport}
        # Le doublon B-022 (18 € × 42) est écarté de la recette contrôlée
        self.assertEqual(par_id["EVT-001"]["ecart_eur"], 756.0)
        for eid in ("EVT-002", "EVT-004", "EVT-005", "EVT-006"):
            self.assertEqual(par_id[eid]["ecart_eur"], 0.0, eid)


class TestExecutionComplete(unittest.TestCase):
    def test_lignage_et_livrables(self):
        with tempfile.TemporaryDirectory() as tmp:
            bilan = lanceur.executer(os.path.join(RACINE, "data"), tmp)
            self.assertEqual(bilan["evenements"], 6)
            self.assertEqual(bilan["ecart_total_eur"], 57456.0)
            with open(os.path.join(tmp, "lignage.jsonl"), encoding="utf-8") as flux:
                evenements = [json.loads(l) for l in flux if l.strip()]
            types = [(e["job"]["name"], e["eventType"]) for e in evenements]
            for job in ("controle_qualite", "consolidation", "rapports"):
                self.assertIn((job, "START"), types)
                self.assertIn((job, "COMPLETE"), types)
            sorties = {o["name"] for e in evenements for o in e["outputs"]}
            self.assertIn("rapport_final", sorties)
            with open(os.path.join(tmp, "rapport_anomalies.json"), encoding="utf-8") as flux:
                doc = json.load(flux)
            impacts = {p["ligne"]: p["impacte"] for p in doc["propagation"]}
            self.assertIn("EVT-003", impacts["B-009"])


if __name__ == "__main__":
    unittest.main()
