"""
Rent or Buy in Geneva — moteur de simulation.

Deux ménages identiques partent avec la même épargne et dépensent le même
budget chaque année :
  - l'acheteur paie l'apport et les frais d'achat avec son épargne, et place le reste ;
  - le locataire place toute son épargne.
Chaque année, celui dont le logement coûte le moins place la différence.
On compare ensuite leur patrimoine net, année après année.
Si l'acheteur revend, il paie l'impôt genevois sur le gain immobilier (IBGI).
"""

import math
from dataclasses import dataclass

# Impôt genevois sur les bénéfices et gains immobiliers (IBGI) : taux selon la durée de détention.
# Source : État de Genève, https://www.ge.ch/impot-benefices-gains-immobiliers/calculer-montant-impot
# (taux de 2 % après 25 ans depuis le 1er janvier 2025). Données aussi dans data/brut/ibgi.csv.
BAREME_IBGI = [      # (durée de détention minimale en années, taux)
    (25, 0.02),
    (10, 0.10),
    (8, 0.15),
    (6, 0.20),
    (4, 0.30),
    (2, 0.40),
    (0, 0.50),
]


def taux_ibgi(annees: float) -> float:
    """Taux de l'IBGI pour un bien revendu après `annees` années de détention."""
    for duree_min, taux in BAREME_IBGI:
        if annees >= duree_min:
            return taux
    return BAREME_IBGI[-1][1]


@dataclass
class Hypotheses:
    # Les deux logements
    prix: float                      # prix du logement à acheter (CHF)
    loyer_mensuel: float             # loyer du logement à louer (CHF/mois)

    # Situation du ménage
    revenu_annuel: float             # revenu brut annuel (CHF)
    epargne: float                   # épargne totale disponible (CHF)

    # Financement choisi par l'utilisateur
    emprunt: float                   # montant emprunté (hypothèque, CHF)
    taux_hypo: float                 # taux hypothécaire annuel
    amort_annuel: float              # montant remboursé chaque année (CHF)
    duree_amort: int = 15            # nombre d'années de remboursement

    # Coûts
    frais_achat: float = 0.05        # notaire + droits d'enregistrement, % du prix
    frais_vente: float = 0.03        # % du prix de vente
    entretien: float = 0.01          # entretien et charges PPE, % de la valeur / an

    # Marché
    hausse_prix: float = 0.015       # hausse annuelle de la valeur du bien
    hausse_loyers: float = 0.01      # hausse annuelle des loyers
    rendement: float = 0.02          # rendement net annuel de l'épargne placée

    horizon: int = 30                # nombre d'années simulées

    # Casatax (Genève) : réduction des droits d'enregistrement pour une résidence principale
    residence_principale: bool = False
    casatax_plafond: float = 1_394_928     # prix maximum (2026)
    casatax_reduction: float = 20_924      # réduction maximale du droit de vente (2026)
    droits_enregistrement: float = 0.03    # taux genevois du droit de vente

    @property
    def apport(self) -> float:
        return self.prix - self.emprunt

    @property
    def casatax(self) -> float:
        """Montant de la réduction Casatax (0 si non applicable)."""
        # condition légale : y habiter au moins 3 ans, sinon la réduction doit être remboursée
        if self.residence_principale and self.prix <= self.casatax_plafond and self.horizon >= 3:
            return min(self.casatax_reduction, self.droits_enregistrement * self.prix)
        return 0.0

    @property
    def frais(self) -> float:
        return self.frais_achat * self.prix - self.casatax


    @property
    def dette_gardee(self) -> float:
        """Dette qui reste une fois l'amortissement terminé : ensuite, on ne paie plus que ses intérêts."""
        return max(self.emprunt - self.amort_annuel * self.duree_amort, 0.0)


DUREE_MAX = 100       # durée maximale simulée et durée maximale de remboursement (années)


def amortissement_minimum(prix: float, emprunt: float) -> float:
    """Règle des banques : la dette redescend à 2/3 du prix en 15 ans au plus."""
    return max(emprunt - 2 / 3 * prix, 0) / 15


def _plafond(x: float) -> int:
    return math.ceil(x - 1e-9)


def _plancher(x: float) -> int:
    return math.floor(x + 1e-9)


def budget_remboursement(prix: float, emprunt: float, revenu: float):
    """Remboursement annuel maximum pour que les charges théoriques restent ≤ 1/3 du revenu
    (None si le revenu n'est pas connu)."""
    if not revenu:
        return None
    return revenu / 3 - 0.01 * prix - 0.05 * emprunt


def plan_minimum(prix: float, emprunt: float) -> tuple[float, int]:
    """Stratégie « minimum de la banque » : (remboursement annuel, durée).
    La dette redescend à 2/3 du prix en 15 ans, puis on ne paie plus que les intérêts.
    Si l'apport atteint déjà 1/3 du prix : aucun amortissement obligatoire."""
    a = amortissement_minimum(prix, emprunt)
    return (a, 15) if a > 0 else (0.0, 0)


def durees_personnalise(prix: float, emprunt: float, amort: float) -> tuple[int, int]:
    """Stratégie personnalisée, remboursement annuel `amort` fixé : (durée minimale, durée maximale).
    Minimale : la dette doit être redescendue à 2/3 du prix au plus tard après 15 ans.
    Maximale : le temps de tout rembourser (la dernière année, on ne rembourse que ce qui reste), au plus DUREE_MAX ans."""
    if amort <= 0:
        return 0, 0
    excedent = max(emprunt - 2 / 3 * prix, 0)
    n_hi = min(DUREE_MAX, _plafond(emprunt / amort))
    n_lo = max(1, _plafond(excedent / amort))
    return min(n_lo, n_hi), n_hi


def durees_integral(prix: float, emprunt: float, revenu: float = None) -> tuple[int, int]:
    """Stratégie « tout rembourser » (remboursement annuel = emprunt / n) : (durée minimale, durée maximale).
    Minimale : charges théoriques ≤ 1/3 du revenu. Maximale : dette à 2/3 du prix en 15 ans au plus, et DUREE_MAX.
    Si la durée minimale dépasse la maximale, le revenu ne permet pas de tout rembourser."""
    if emprunt <= 0:
        return 0, 0
    excedent = max(emprunt - 2 / 3 * prix, 0)
    n_hi = min(DUREE_MAX, _plancher(15 * emprunt / excedent)) if excedent > 0 else DUREE_MAX
    budget = budget_remboursement(prix, emprunt, revenu)
    if budget is None:
        n_lo = 1
    elif budget <= 0:
        n_lo = DUREE_MAX + 1
    else:
        n_lo = max(1, _plafond(emprunt / budget))
    return n_lo, n_hi


def dette_apres(h, annees: int) -> float:
    """Dette restante après un nombre d'années donné."""
    return max(h.emprunt - h.amort_annuel * min(annees, h.duree_amort), 0.0)


def controle_financement(h: Hypotheses) -> dict:
    """Règles usuelles des banques suisses."""
    charges = 0.05 * h.emprunt + 0.01 * h.prix + h.amort_annuel
    ratio = charges / h.revenu_annuel if h.revenu_annuel > 0 else float("inf")
    part_apport = h.apport / h.prix if h.prix > 0 else 0
    amort_min = amortissement_minimum(h.prix, h.emprunt)

    erreurs, avertissements = [], []
    if h.emprunt > h.prix:
        erreurs.append("Le montant emprunté ne peut pas dépasser le prix.")
    if part_apport < 0.20:
        erreurs.append(
            f"Apport trop faible : {part_apport:.1%} du prix. Les banques demandent au moins 20 %, "
            f"donc un emprunt de {fmt(0.8 * h.prix)} au maximum."
        )
    if h.epargne < h.apport + h.frais:
        erreurs.append(
            f"Épargne insuffisante : il faut {fmt(h.apport + h.frais)} "
            f"(apport {fmt(h.apport)} + frais d'achat {fmt(h.frais)})."
        )
    if ratio > 1 / 3:
        erreurs.append(f"Charges théoriques trop élevées : {ratio:.1%} du revenu (max. 33,3 %).")
    if h.amort_annuel > 0 and h.amort_annuel * (h.duree_amort - 1) >= h.emprunt + 1:
        erreurs.append("Vous remboursez plus que le montant emprunté.")    # la dernière année peut être partielle
    if dette_apres(h, 15) > 2 / 3 * h.prix + 1:
        avertissements.append(
            f"Amortissement inférieur au minimum des banques : après 15 ans, la dette serait de "
            f"{fmt(dette_apres(h, 15))}, au-dessus de 2/3 du prix ({fmt(2 / 3 * h.prix)}). "
            f"Il faut rembourser au moins {fmt(amort_min)} par an pendant 15 ans."
        )
    return {
        "apport": h.apport,
        "part_apport": part_apport,
        "frais": h.frais,
        "casatax": h.casatax,
        "reste_epargne": h.epargne - h.apport - h.frais,
        "charges_theoriques": charges,
        "ratio": ratio,
        "revenu_minimum": 3 * charges,
        "amort_min": amort_min,
        "ok": not erreurs,
        "erreurs": erreurs,
        "avertissements": avertissements,
    }


def charges_theoriques(prix: float, emprunt: float, amort: float) -> float:
    """Charges calculées par la banque : intérêts au taux théorique de 5 % + entretien 1 % + remboursement."""
    return 0.05 * emprunt + 0.01 * prix + amort


def emprunt_max_revenu(prix: float, revenu: float, mode: str, amort: float = None, duree: int = 15) -> float:
    """Emprunt maximum pour que les charges théoriques restent ≤ 1/3 du revenu.
    mode : "minimum" (dette ramenée à 2/3 du prix en 15 ans), "tout" (tout rembourser en `duree` ans)
    ou "libre" (remboursement annuel fixe `amort`)."""
    budget = revenu / 3 - 0.01 * prix          # ce qui reste pour les intérêts théoriques et le remboursement
    if budget <= 0:
        return 0.0
    if mode == "tout":
        return budget / (0.05 + 1 / duree)
    if mode == "libre":
        return max((budget - (amort or 0)) / 0.05, 0.0)
    d = budget / 0.05                          # sans remboursement obligatoire (dette ≤ 2/3 du prix)
    if d <= 2 / 3 * prix:
        return d
    return (budget + 2 / 3 * prix / 15) / (0.05 + 1 / 15)


def prix_max_apport_20(revenu: float, mode: str, amort: float = None, duree: int = 15,
                       pas: int = 1_000, limite: float = 30_000_000) -> float:
    """Prix le plus élevé pour lequel le revenu permet d'emprunter 80 % du prix (apport minimum de 20 %)."""
    meilleur, p = 0.0, pas
    while p <= limite:
        if 0.8 * p <= emprunt_max_revenu(p, revenu, mode, amort, duree):
            meilleur = p
        p += pas
    return meilleur


def simuler(h: Hypotheses) -> list[dict]:
    """Simulation année par année. Renvoie une ligne par année."""
    dette = h.emprunt
    epargne_locataire = h.epargne                         # le locataire place tout
    epargne_acheteur = h.epargne - h.apport - h.frais     # l'acheteur place le reste

    lignes = []
    for t in range(1, h.horizon + 1):
        valeur_debut = h.prix * (1 + h.hausse_prix) ** (t - 1)
        valeur_fin = h.prix * (1 + h.hausse_prix) ** t

        interets = h.taux_hypo * dette
        amort = min(h.amort_annuel, dette) if t <= h.duree_amort else 0.0
        entretien = h.entretien * valeur_debut
        cout_acheteur = interets + amort + entretien

        loyer = 12 * h.loyer_mensuel * (1 + h.hausse_loyers) ** (t - 1)

        dette -= amort

        # Même budget : celui qui paie le moins place la différence
        epargne_locataire = epargne_locataire * (1 + h.rendement) + max(cout_acheteur - loyer, 0)
        epargne_acheteur = epargne_acheteur * (1 + h.rendement) + max(loyer - cout_acheteur, 0)

        # Revente à la fin de l'année t : impôt genevois sur le gain immobilier (IBGI)
        prix_vente_net = valeur_fin * (1 - h.frais_vente)
        # Casatax exige d'habiter le logement au moins 3 ans : revendu avant, la réduction doit être remboursée
        # (règlement Casatax, art. 3 al. 2 et art. 6 al. 2)
        reprise_casatax = h.casatax if t < 3 else 0.0
        gain = max(prix_vente_net - h.prix - h.frais - reprise_casatax, 0.0)   # pas d'impôt en cas de perte
        ibgi = gain * taux_ibgi(t)

        patrimoine_acheteur = prix_vente_net - dette - ibgi - reprise_casatax + epargne_acheteur
        patrimoine_locataire = epargne_locataire

        lignes.append({
            "annee": t,
            "valeur_bien": valeur_fin,
            "dette": dette,
            "interets": interets,
            "amortissement": amort,
            "entretien": entretien,
            "cout_acheteur": cout_acheteur,
            "loyer": loyer,
            "epargne_acheteur": epargne_acheteur,
            "gain_immobilier": gain,
            "ibgi": ibgi,
            "reprise_casatax": reprise_casatax,
            "patrimoine_acheteur": patrimoine_acheteur,
            "patrimoine_locataire": patrimoine_locataire,
            "ecart": patrimoine_acheteur - patrimoine_locataire,
        })
    return lignes


def fin_amortissement(lignes: list[dict]) -> int:
    """Dernière année où l'acheteur rembourse quelque chose (0 s'il ne rembourse jamais).
    Les années suivantes, il ne paie plus que les intérêts sur la dette gardée et l'entretien."""
    return max((l["annee"] for l in lignes if l["amortissement"] > 0), default=0)


def annee_equilibre(lignes: list[dict]):
    """Première année à partir de laquelle acheter reste plus rentable."""
    for i, l in enumerate(lignes):
        if all(x["ecart"] >= 0 for x in lignes[i:]):
            return l["annee"]
    return None


def fmt(x: float) -> str:
    return f"{x:,.0f} CHF".replace(",", "'")
