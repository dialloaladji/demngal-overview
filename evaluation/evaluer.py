"""Évaluation générique d'une traduction automatique avec chrF et BLEU.

Le script ne dépend d'aucune langue ni d'aucun jeu de données : il lit un fichier CSV qui
contient, pour chaque phrase, une traduction de référence (faite par un humain) et la
traduction produite par un système.

chrF compare les suites de 1 à 6 caractères de la traduction et de la référence, puis donne
une note sur 100. Il convient mieux que BLEU aux langues où un mot change de forme selon la
phrase (suffixes, classes nominales), parce qu'il donne des points pour un mot à moitié juste.

Deux commandes :

    python evaluer.py noter    resultats.csv --hyp traduction
    python evaluer.py comparer systeme_a.csv systeme_b.csv --hyp-a traduction --hyp-b traduction

- `noter` : chrF et BLEU du corpus, avec un intervalle de confiance à 95 %.
- `comparer` : écart de chrF entre deux systèmes sur les mêmes phrases, et son intervalle à
  95 %. Si l'intervalle ne contient pas 0, l'écart n'est pas dû au hasard du choix des phrases.

Le séparateur du CSV (virgule, point-virgule ou tabulation) est détecté tout seul.
"""

from __future__ import annotations

import argparse
import csv
import io
import random
import sys
from pathlib import Path

import sacrebleu

TIRAGES = 1000
GRAINE = 0


# ------------------------------------------------------------------ lecture
def lire_csv(chemin: str | Path) -> list[dict[str, str]]:
    """Lit un CSV en UTF-8 (avec ou sans BOM) et devine le séparateur d'après la ligne d'en-tête.

    Seul le séparateur est deviné. Le guillemet reste le guillemet double : beaucoup de langues
    écrivent l'apostrophe dans les mots, et un détecteur automatique la prend parfois pour un
    guillemet, ce qui recolle des morceaux de phrases et fausse les notes.
    """
    texte = Path(chemin).read_text(encoding="utf-8-sig")
    entete = texte.split("\n", 1)[0]
    separateur = max(";\t,", key=entete.count)
    return list(csv.DictReader(io.StringIO(texte, newline=""), delimiter=separateur))


def colonne(lignes: list[dict[str, str]], nom: str, chemin: str | Path) -> list[str]:
    if lignes and nom not in lignes[0]:
        sys.exit(f"Colonne « {nom} » absente de {chemin}. Colonnes : {', '.join(lignes[0])}")
    return [(l.get(nom) or "").strip() for l in lignes]


def aligner(a: list[dict[str, str]], b: list[dict[str, str]], cle: str) -> tuple[list, list]:
    """Garde les phrases présentes dans les deux fichiers, dans l'ordre du premier."""
    index_b = {l[cle]: l for l in b}
    communes = [l for l in a if l[cle] in index_b]
    return communes, [index_b[l[cle]] for l in communes]


# ------------------------------------------------------------------ mesures
def chrf(hyp: list[str], ref: list[str]) -> float:
    """chrF du corpus (réglages par défaut de sacrebleu : caractères 1 à 6, bêta = 2)."""
    return sacrebleu.corpus_chrf(hyp, [ref]).score


def bleu(hyp: list[str], ref: list[str]) -> float:
    return sacrebleu.corpus_bleu(hyp, [ref]).score


def chrf_phrase(hyp: str, ref: str) -> float:
    return sacrebleu.sentence_chrf(hyp, [ref]).score


def intervalle(hyp: list[str], ref: list[str], tirages: int = TIRAGES, graine: int = GRAINE):
    """Intervalle à 95 % du chrF : on retire les phrases au hasard, avec remise, `tirages` fois."""
    g, n, notes = random.Random(graine), len(ref), []
    for _ in range(tirages):
        idx = [g.randrange(n) for _ in range(n)]
        notes.append(chrf([hyp[i] for i in idx], [ref[i] for i in idx]))
    notes.sort()
    return notes[int(0.025 * tirages)], notes[int(0.975 * tirages) - 1]


def ecart(hyp_a: list[str], hyp_b: list[str], ref: list[str],
          tirages: int = TIRAGES, graine: int = GRAINE) -> tuple[float, float, float]:
    """Écart de chrF (a − b) et son intervalle à 95 %, par rééchantillonnage apparié."""
    base = chrf(hyp_a, ref) - chrf(hyp_b, ref)
    g, n, ecarts = random.Random(graine), len(ref), []
    for _ in range(tirages):
        idx = [g.randrange(n) for _ in range(n)]
        r = [ref[i] for i in idx]
        ecarts.append(chrf([hyp_a[i] for i in idx], r) - chrf([hyp_b[i] for i in idx], r))
    ecarts.sort()
    return base, ecarts[int(0.025 * tirages)], ecarts[int(0.975 * tirages) - 1]




# ------------------------------------------------------------------ commandes
def cmd_noter(args) -> None:
    lignes = lire_csv(args.fichier)
    ref, hyp = colonne(lignes, args.ref, args.fichier), colonne(lignes, args.hyp, args.fichier)
    vides = sum(1 for h in hyp if not h)
    bas, haut = intervalle(hyp, ref, args.tirages)
    print(f"{len(ref)} phrases ({vides} traductions vides)")
    print(f"chrF = {chrf(hyp, ref):.1f} / 100   (95 % : {bas:.1f} à {haut:.1f})")
    print(f"BLEU = {bleu(hyp, ref):.1f} / 100")
    if args.par_phrase:
        with open(args.par_phrase, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow([args.id, "chrF_phrase"])
            for l, h, r in zip(lignes, hyp, ref):
                w.writerow([l.get(args.id, ""), f"{chrf_phrase(h, r):.1f}"])
        print(f"Notes par phrase : {args.par_phrase}")


def cmd_comparer(args) -> None:
    a, b = aligner(lire_csv(args.a), lire_csv(args.b), args.id)
    ref = colonne(a, args.ref, args.a)
    hyp_a, hyp_b = colonne(a, args.hyp_a, args.a), colonne(b, args.hyp_b, args.b)
    e, bas, haut = ecart(hyp_a, hyp_b, ref, args.tirages)
    print(f"{len(ref)} phrases communes")
    print(f"A : chrF = {chrf(hyp_a, ref):.1f}   B : chrF = {chrf(hyp_b, ref):.1f}")
    print(f"Écart A − B = {e:+.1f}   (95 % : {bas:+.1f} à {haut:+.1f})")
    print("Écart solide : l'intervalle ne contient pas 0." if bas > 0 or haut < 0
          else "Écart fragile : l'intervalle contient 0.")



def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sous = p.add_subparsers(dest="commande", required=True)

    n = sous.add_parser("noter", help="chrF et BLEU d'un système")
    n.add_argument("fichier")
    n.add_argument("--ref", default="reference", help="colonne de la référence humaine")
    n.add_argument("--hyp", default="traduction", help="colonne de la traduction du système")
    n.add_argument("--id", default="id")
    n.add_argument("--par-phrase", help="écrire la note de chaque phrase dans ce CSV")
    n.add_argument("--tirages", type=int, default=TIRAGES)
    n.set_defaults(f=cmd_noter)

    c = sous.add_parser("comparer", help="écart de chrF entre deux systèmes")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--ref", default="reference", help="colonne de la référence (lue dans A)")
    c.add_argument("--hyp-a", default="traduction")
    c.add_argument("--hyp-b", default="traduction")
    c.add_argument("--id", default="id", help="colonne qui relie les phrases des deux fichiers")
    c.add_argument("--tirages", type=int, default=TIRAGES)
    c.set_defaults(f=cmd_comparer)

    args = p.parse_args(argv)
    args.f(args)


if __name__ == "__main__":
    main()
