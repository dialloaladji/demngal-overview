# Ɗemngal — traduction automatique français → pular de Guinée

Ɗemngal est un **projet de recherche** en traduction automatique du français vers le **pular
du Fouta-Djalon**, la variété peule parlée en Guinée (code ISO 639-3 : `fuf`).

**Résultat (novembre 2026)** : sur 300 phrases de test jamais vues, la meilleure méthode de
Ɗemngal atteint un **chrF de 53,8 sur 100**, contre **32,8** pour un grand modèle de langue
généraliste et **18,8** pour un modèle de traduction multilingue.

Ce dépôt présente le problème, les résultats et le code d'évaluation. La méthode de Ɗemngal
n'est pas publique.

---

## Le problème

- Le pular est parlé par plusieurs millions de personnes, mais il est **presque absent du web**.
  Les modèles en ont vu très peu.
- Les modèles le **confondent avec d'autres variétés peules** : le pulaar du Sénégal ou le
  fulfulde du Nigeria. Par exemple, NLLB-200, un modèle de traduction de Meta qui couvre
  200 langues, n'a pas de code pour le pular de Guinée. Il faut passer par celui du fulfulde
  du Nigeria (`fuv_Latn`).
- L'orthographe moderne utilise des lettres spéciales (`ɓ ɗ ƴ ŋ ñ`) et des voyelles longues
  doublées. Un système qui ne les maîtrise pas produit un texte illisible pour un locuteur.

## Un projet de recherche, avec les acteurs du pular

Ɗemngal ne se construit pas seul. Le projet cherche à travailler avec celles et ceux qui font
vivre le pular écrit :

- des **auteurs et des spécialistes du pular**, dont les ouvrages font référence ;
- des **universitaires**, en Guinée et à l'étranger, qui ont publié sur la langue ;
- des **locuteurs**, les seuls à pouvoir dire si une traduction est juste.

Ces échanges sont en cours. Vous travaillez sur le pular et souhaitez contribuer ? Écrivez-nous
via le profil GitHub de l'auteur du dépôt.

## Résultats

**Jeu de test** : 300 phrases avec leur traduction faite par un humain. Elles n'ont jamais
servi pendant le développement. Sens de traduction : français → pular.

**chrF** compare les suites de 1 à 6 caractères de la traduction et de la référence humaine,
et donne une note sur 100. Il convient mieux que BLEU au pular, où un mot change de forme selon
la phrase : un mot à moitié juste rapporte des points. **BLEU** compare des mots entiers, il est
donc plus sévère.

| Méthode | chrF | Intervalle à 95 % | BLEU |
|---|---:|:---:|---:|
| *Référence* : NLLB-200 600M (Meta), sans adaptation | 18,8 | 17,5 – 20,2 | 1,5 |
| *Référence* : GPT-6 Sol (OpenAI) seul | 32,8 | 31,1 – 34,5 | 5,4 |
| Ɗemngal — NLLB affiné | 40,9 | 38,2 – 43,5 | 17,2 |
| Ɗemngal — RAG | 47,7 | 45,3 – 50,0 | 18,1 |
| **Ɗemngal — Livres** | **53,8** | **51,4 – 56,3** | **24,4** |

**L'intervalle à 95 %** montre si le score dépend du hasard des phrases choisies. Nous avons
tiré 1 000 fois des échantillons de phrases au hasard : dans 95 % des cas, le score reste dans
cet intervalle. Aucun intervalle n'en chevauche un autre.

Ce qu'il faut retenir :

- **La méthode Livres est la meilleure.** Elle dépasse le RAG de 6,2 points de chrF. Comparé
  sur les mêmes phrases tirées au hasard, cet écart reste entre +4,4 et +7,8 dans 95 % des cas :
  il ne doit rien au hasard.
- **Les trois méthodes de Ɗemngal battent les deux références.** Même NLLB affiné, qui tourne
  en local sans coût d'API, fait mieux que GPT-6 Sol seul.

Limites, à lire avant de citer ces chiffres :

- chrF mesure la **ressemblance avec une seule traduction humaine**, pas la justesse. Une
  traduction correcte, mais formulée autrement, perd des points.
- Les sorties de Ɗemngal **n'ont pas encore été relues par un locuteur**.
- Les phrases du test viennent d'ouvrages pédagogiques : elles sont courtes et soignées. Les
  scores seraient sans doute plus bas sur des textes de la vie courante.
- Avec la méthode Livres, 2 traductions sur 300 ont été récupérées à la main, à cause d'un
  problème de format. En les comptant comme vides, son score est 53,5.

## Exemples de traductions

Trois phrases réelles du jeu de test, traduites par la méthode Livres. Elles ne sont pas les meilleures : elles montrent
l'éventail des notes. Sur les 300 phrases, 248 font moins bien que la première, 132 que la
deuxième (un peu sous la médiane) et 22 que la troisième. **Ces trois phrases sont retirées du
jeu de test pour les évaluations futures.**

| | Français | Référence humaine | Sortie de Ɗemngal | chrF |
|---|---|---|---|---:|
| Note haute | Il est assis au milieu. | Himo jooɗii hakkunde . | Himo jooɗii ka hakkunde. | 81,6 |
| Note moyenne | De nos jours un analphabet est un homme perdu. | Fewendo ɗoo mo janngaa ko majjuɗo. | Hannde-hannde, mo janngaali ko neɗɗo majjuɗo. | 50,1 |
| Note basse | Il avait promis de ne pas durer là-bas. | Ɓe innuno ɓe neeɓoytaa. | O fodunoo wonnde o neeɓataa ton. | 22,6 |

Une note basse veut dire que la sortie et la référence n'emploient presque pas les mêmes mots.
chrF ne dit pas laquelle des deux traduit le mieux le français : seul un locuteur peut trancher.

## Principes

- Le jeu de test n'est jamais utilisé pendant le développement.
- Une traduction n'est considérée comme juste qu'après la relecture d'un locuteur.
- Chaque ressource est utilisée avec une licence claire ou l'accord de ses auteurs.

## Code d'évaluation

`evaluation/evaluer.py` est générique : il fonctionne pour n'importe quelle paire de langues.
Il lit un CSV qui contient une colonne de référence humaine et une colonne de traduction. Le
séparateur (virgule, point-virgule ou tabulation) est détecté tout seul. C'est le même calcul
que celui qui a produit les chiffres ci-dessus (sacrebleu 2.6.0, réglages par défaut).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# chrF et BLEU d'un système, avec un intervalle à 95 %
python evaluation/evaluer.py noter resultats.csv --ref reference --hyp traduction

# Écart entre deux systèmes sur les mêmes phrases, et sa solidité
python evaluation/evaluer.py comparer systeme_a.csv systeme_b.csv --id id --hyp-a traduction --hyp-b traduction
```

Tests : `pip install pytest && pytest tests`.

## Ce que ce dépôt ne contient pas

La méthode, les données et les modèles de Ɗemngal ne sont pas publics. Le jeu de
test reste privé lui aussi : un modèle qui l'aurait lu sur le web obtiendrait de faux bons
scores.

## Références

- Popović (2015). *chrF: character n-gram F-score for automatic MT evaluation*.
- NLLB Team (2022). *No Language Left Behind: Scaling Human-Centered Machine Translation*.
