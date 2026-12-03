# Acheter ou louer à Genève ? — groupe 51

Outil interactif qui compare, pour un ménage genevois, le **patrimoine** qu'il aurait s'il achète son logement ou s'il continue à louer, année après année, et qui indique **à partir de quelle année acheter devient plus rentable**.

Projet du cours *Mathematics for Economics and Finance* (HEC Lausanne, automne 2026).

**Application en ligne : https://rent-or-buy-geneva.streamlit.app**

## Membres du groupe 51

- *À compléter : prénom et nom de chaque membre du groupe.*

## Ce que fait l'outil

- **Financement** : vérifie les règles des banques suisses (au moins 20 % d'apport, charges théoriques d'au plus 1/3 du revenu avec un taux théorique de 5 %) et applique automatiquement Casatax (réduction des droits d'enregistrement genevois pour une résidence principale).
- **Remboursement de l'hypothèque** : trois stratégies.
  - *Minimum de la banque* : la dette redescend à 2/3 du prix en 15 ans, puis on ne paie plus que les intérêts.
  - *Personnalisé* : montant annuel et durée au choix, dans le respect des règles bancaires.
  - *Tout rembourser* : plus aucune dette à la fin, si le revenu le permet.
- **Simulation** jusqu'à 100 ans : intérêts, remboursement, entretien, hausse des prix et des loyers. Chaque année, celui qui dépense le moins (acheteur ou locataire) place la différence.
- **Revente** : frais de vente et impôt genevois sur le gain immobilier (IBGI) selon la durée de détention.
- **Résultats** : verdict, patrimoine des deux côtés, comparaison des trois stratégies, dépenses mensuelles, scénarios (prix, taux, rendement de l'épargne) et tableau année par année téléchargeable.
- **Vérification** : l'année 1 est recalculée à la main, formule par formule, et des tests de cohérence contrôlent le modèle (bouton « Vérifier le calcul »).

## Lancer l'application en local

Il faut Python 3.10 ou plus récent.

```
pip install -r requirements.txt
streamlit run app.py
```

Le navigateur s'ouvre sur http://localhost:8501.

## Sources des données

Toutes les hypothèses par défaut viennent de sources publiques (détail et fichiers bruts dans l'app : « Voir les données », et dans le dossier `data/`).

| Donnée | Source |
| --- | --- |
| Taux hypothécaires (fixe 5 et 10 ans) | Banque nationale suisse (BNS), série *zikrepro*, lue en direct |
| Rendement de l'épargne (obligations de la Confédération à 10 ans) | BNS, lu en direct |
| Hausse des prix de l'immobilier | OCSTAT, tableau T 05.05.1.4.01 (19.11.2026) : prix médian au m² des appartements en PPE, 2016 → 2025, selon la catégorie (neuf, non neuf, ensemble du marché libre, prix contrôlés) |
| Hausse des loyers | OCSTAT, statistique cantonale des loyers (loyers libres) |
| Droits d'enregistrement, Casatax, IBGI | Lois genevoises et État de Genève (ge.ch, silgeneve.ch) |
| Règles de financement | Pratique des banques suisses (apport, charges théoriques, amortissement des 2/3 en 15 ans) |

Pour mettre à jour le fichier de secours des taux : `python data/preparer_donnees.py --telecharger`.

## Fichiers

| Fichier | Contenu |
| --- | --- |
| `app.py` | L'interface Streamlit |
| `model.py` | Le modèle : simulation année par année, règles de financement, stratégies de remboursement, IBGI |
| `validation.py` | Calcul à la main de l'année 1 et tests de cohérence |
| `graphique.py` | Graphique animé du patrimoine |
| `marche.py` | Lecture en direct des taux BNS et du bandeau de marché |
| `data/` | Données brutes, paramètres calculés et script de préparation |
| `requirements.txt` | Les bibliothèques nécessaires |

## Limites

Outil pédagogique, pas un conseil financier. Taux, hausse des prix et des loyers constants ; impôt sur le revenu et sur la fortune non modélisés (la valeur locative est supprimée dès le 1er janvier 2029) ; amortissement direct uniquement.
