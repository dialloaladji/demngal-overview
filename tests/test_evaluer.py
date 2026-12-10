"""Tests du script d'évaluation générique. Données factices en français, aucune donnée réelle."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluation"))
import evaluer as E  # noqa: E402


def ecrire(chemin, lignes, separateur=";"):
    with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=separateur)
        w.writeheader()
        w.writerows(lignes)
    return chemin


REF = ["le chat dort sur le toit", "il pleut depuis ce matin", "nous partons demain"]


def test_traduction_parfaite_vaut_100():
    assert E.chrf(REF, REF) == pytest.approx(100.0)
    assert E.chrf_phrase(REF[0], REF[0]) == pytest.approx(100.0)


def test_traduction_vide_vaut_0():
    assert E.chrf_phrase("", REF[0]) == 0.0


def test_note_partielle_entre_0_et_100():
    note = E.chrf_phrase("le chat dort", REF[0])
    assert 0 < note < 100


@pytest.mark.parametrize("separateur", [";", ",", "\t"])
def test_separateur_detecte(tmp_path, separateur):
    lignes = [{"id": "1", "reference": "a b", "traduction": "a b"}]
    lu = E.lire_csv(ecrire(tmp_path / "f.csv", lignes, separateur))
    assert lu == lignes


def test_apostrophes_ne_sont_pas_des_guillemets(tmp_path):
    """Régression : un détecteur automatique prenait l'apostrophe pour un guillemet."""
    lignes = [{"id": str(i), "reference": f"l'eau n'est pas là {i}", "traduction": f"'{i} c'est l'heure"}
              for i in range(20)]
    lu = E.lire_csv(ecrire(tmp_path / "f.csv", lignes))
    assert lu == lignes


def test_colonne_absente_arrete_le_script(tmp_path):
    lignes = E.lire_csv(ecrire(tmp_path / "f.csv", [{"id": "1", "reference": "a"}]))
    with pytest.raises(SystemExit):
        E.colonne(lignes, "traduction", "f.csv")


def test_intervalle_contient_la_note():
    hyp = ["le chat dort", "il pleut ce matin", "nous partons"]
    bas, haut = E.intervalle(hyp, REF, tirages=200)
    assert bas <= E.chrf(hyp, REF) <= haut


def test_ecart_meilleur_systeme_positif():
    bon = ["le chat dort sur le toit", "il pleut depuis ce matin", "nous partons demain"]
    mauvais = ["un chien", "soleil", "hier"]
    ecart, bas, haut = E.ecart(bon, mauvais, REF, tirages=200)
    assert ecart > 0 and bas <= ecart <= haut


def test_ecart_reproductible():
    hyp_a, hyp_b = ["le chat", "il pleut", "nous"], ["chat", "pleut", "demain"]
    assert E.ecart(hyp_a, hyp_b, REF, tirages=100) == E.ecart(hyp_a, hyp_b, REF, tirages=100)


def test_aligner_garde_les_phrases_communes():
    a = [{"id": "1", "t": "x"}, {"id": "2", "t": "y"}, {"id": "3", "t": "z"}]
    b = [{"id": "3", "t": "Z"}, {"id": "1", "t": "X"}]
    ga, gb = E.aligner(a, b, "id")
    assert [l["id"] for l in ga] == ["1", "3"] and [l["t"] for l in gb] == ["X", "Z"]


def test_commandes_de_bout_en_bout(tmp_path, capsys):
    a = ecrire(tmp_path / "a.csv", [{"id": str(i), "reference": r, "traduction": r} for i, r in enumerate(REF)])
    b = ecrire(tmp_path / "b.csv", [{"id": str(i), "traduction": "autre chose"} for i in range(3)], ",")
    E.main(["noter", str(a), "--tirages", "50", "--par-phrase", str(tmp_path / "p.csv")])
    E.main(["comparer", str(a), str(b), "--tirages", "50"])
    sortie = capsys.readouterr().out
    assert "chrF = 100.0" in sortie and "Écart solide" in sortie
    assert (tmp_path / "p.csv").exists()
