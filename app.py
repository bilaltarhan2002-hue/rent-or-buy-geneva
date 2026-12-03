"""
Rent or Buy in Geneva — application Streamlit.
Lancer avec :  streamlit run app.py
"""

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from datetime import date, timedelta

import csv
import importlib
import os
import threading
import re
from pathlib import Path

import graphique as _graphique
import marche as _marche
import model as _model
import validation as _validation



@st.cache_resource
def _etat_modules():
    """Partagé par toutes les sessions : un verrou et la date de modification de chaque module."""
    return {"verrou": threading.Lock(), "dates": {}}


def _recharger_si_modifie():
    """Recharge les modules seulement si leur fichier a changé (mise à jour du code), une session à la fois.
    Recharger à chaque visite faisait planter l'app quand deux fenêtres s'ouvraient en même temps."""
    etat = _etat_modules()
    with etat["verrou"]:
        mods = (_model, _marche, _graphique, _validation)   # model d'abord : les autres l'importent
        dates = {m.__name__: os.path.getmtime(m.__file__) for m in mods}
        if etat["dates"] and dates != etat["dates"]:
            for m in mods:
                importlib.reload(m)
        etat["dates"] = dates


_recharger_si_modifie()

from graphique import graphique_anime
from marche import CSS as CSS_MARCHE, bandeau, serie_bns, taux_hypothecaires, taux_rss
from validation import calcul_main_annee1, tests_coherence
from model import (DUREE_MAX, Hypotheses, amortissement_minimum, annee_equilibre, budget_remboursement,
                   charges_theoriques, controle_financement, durees_integral, durees_personnalise,
                   emprunt_max_revenu, fin_amortissement, plan_minimum, prix_max_apport_20, simuler)

st.set_page_config(page_title="Acheter ou louer à Genève ?", page_icon="🏠", layout="wide")

# Paramètres par défaut préparés à partir des données publiques brutes (data/preparer_donnees.py)
with open(Path(__file__).resolve().parent / "data" / "parametres.csv", encoding="utf-8") as _f:
    PARAMS = {r["parametre"]: float(r["valeur"]) for r in csv.DictReader(_f)}

BLEU, ORANGE = "#338ced", "#e76624"   # Acheter, Louer (palette validée daltonisme, mode sombre)
TEXTE, TEXTE2, GRILLE = "#efefef", "#b0b0b0", "#3d4148"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp li,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp td, .stApp th,
.stApp div[data-testid="stMetricValue"], .stApp div[data-testid="stMarkdownContainer"],
.stApp div[data-baseweb="select"], .stApp div[data-baseweb="tab-list"] button {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
  letter-spacing: -0.005em;}
.hero h1 {letter-spacing: -0.02em; font-weight: 800;}
.footer {margin-top: 0; padding: 18px 22px; border-radius: 14px; background: rgba(30,33,38,.90);
         border: 1px solid #474c55; color: #b0b0b0; font-size: .82rem; line-height: 1.55;}
.footer b {color: #efefef;}
.block-container {padding-top: 2rem; max-width: 1150px;}
#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"], [data-testid="stAppViewContainer"], [data-testid="stMain"] {background: transparent;}
.stApp {background:
         linear-gradient(rgba(20,22,26,.45), rgba(20,22,26,.60)),
         url("https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/Jet_d%27eau_from_Lake_Geneva.jpg/1920px-Jet_d%27eau_from_Lake_Geneva.jpg") center 35% / cover fixed no-repeat, #2b2e34;}
.hero {position: relative; color: #fff; border-radius: 20px; padding: 40px 38px 36px 38px; background-color: rgba(10,28,52,.35);
       margin-bottom: 22px; min-height: 220px; overflow: hidden;
       background: linear-gradient(100deg, rgba(10,28,52,.70) 0%, rgba(10,28,52,.35) 50%, rgba(10,28,52,0) 100%);
       border: 1px solid rgba(255,255,255,.18); backdrop-filter: blur(1px);
       box-shadow: 0 10px 30px rgba(0,0,0,.25);}
/* Panneaux : chaque section sur un fond sombre, la photo reste visible autour */
[data-testid="stMain"] div[class*="st-key-panneau-"] {
  background: #1d2025; border: 1px solid rgba(255,255,255,.10); border-radius: 20px;
  padding: 26px 30px 28px 30px; margin-bottom: 26px;
  box-shadow: 0 18px 40px rgba(0,0,0,.28);}
[data-testid="stMain"] div[class*="st-key-panneau-"] p {text-shadow: none;}
.section {background: none; padding: 0; width: auto;}
div[data-baseweb="tab-list"] {background: rgba(255,255,255,.04); border-radius: 12px; padding: 4px 8px; gap: 2px;}
div[data-baseweb="tab-panel"] {background: transparent; border-radius: 0; padding: 16px 2px 4px 2px;}
/* Textes explicatifs : lignes moins longues, plus lisibles */
[data-testid="stMain"] div[data-testid="stCaptionContainer"] p {color: #d6dae0; font-size: .98rem; line-height: 1.65; max-width: 78ch;}
[data-testid="stMain"] div[data-testid="stMarkdownContainer"] p, [data-testid="stMain"] li {font-size: 1.02rem; line-height: 1.6;}
[data-testid="stMain"] [data-testid="stMetricLabel"] p {color: #d6dae0 !important; font-size: .95rem !important; font-weight: 500;}
[data-testid="stMain"] div[data-testid="stMetric"] {background: #2a2e35; border-color: #3d424b; padding: 16px 20px;}
[data-testid="stMain"] [data-testid="stHorizontalBlock"] {gap: 14px;}
[data-testid="stMain"] div[data-baseweb="tab-list"] button p {font-size: 1rem; font-weight: 600;}
[data-testid="stMain"] div[data-baseweb="tab-list"] button[aria-selected="true"] p {color: #8cc0f5;}
/* Cartes : titres, montants et variations sur plusieurs lignes plutôt que coupés par « … » */
[data-testid="stMain"] div[data-testid="stMetric"] {height: 100%;}
[data-testid="stMain"] [data-testid="stMetricLabel"], [data-testid="stMain"] [data-testid="stMetricLabel"] *,
[data-testid="stMain"] [data-testid="stMetricDelta"], [data-testid="stMain"] [data-testid="stMetricDelta"] * {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
[data-testid="stMain"] div[data-testid="stMetricValue"], [data-testid="stMain"] div[data-testid="stMetricValue"] * {
  overflow: visible !important; text-overflow: clip !important;}
[data-testid="stMain"] div[data-testid="stMetricValue"] {font-size: clamp(1.3rem, 2.1vw, 1.75rem); font-weight: 700;}
[data-testid="stMain"] div[data-testid="stMetricValue"] p, [data-testid="stMain"] div[data-testid="stMetricValue"] div {
  font-size: inherit !important; font-weight: 700 !important; line-height: 1.25;}
[data-testid="stMain"] [data-testid="stMetricDelta"] p {font-size: .9rem !important;}
div[data-testid="stExpander"] details {background: rgba(30,33,38,.90); border-radius: 12px;}
div[data-testid="stAlert"] {background: rgba(30,33,38,.88); border-radius: 12px;}
.hero h1, .hero p {text-shadow: 0 2px 10px rgba(0,0,0,.45);}
.hero .credit {position: absolute; right: 14px; bottom: 8px; font-size: .68rem; color: rgba(255,255,255,.7);}
.hero .credit a {color: rgba(255,255,255,.7);}
.hero h1 {color: #fff; font-size: 2.4rem; margin: 0 0 8px 0; padding: 0; line-height: 1.2;}
.hero p {color: #eaf1fa; font-size: 1.1rem; line-height: 1.55; margin: 0; max-width: 62ch;}
.chips {margin-top: 16px;}
.chip {display: inline-block; background: rgba(255,255,255,.14); color: #fff; border-radius: 999px;
       padding: 4px 12px; font-size: .82rem; margin: 0 6px 6px 0;}
.section {display: flex; align-items: center; gap: 12px; margin: 0 0 16px 0;}
.section .num {background: #24364d; color: #8cc0f5; font-weight: 700; border-radius: 10px;
               width: 34px; height: 34px; display: flex; align-items: center; justify-content: center;}
.section .titre {font-size: 1.5rem; font-weight: 700; color: #fff;}
div[data-testid="stMetric"] {background: #363a41; border: 1px solid #474c55; border-radius: 14px;
       padding: 14px 18px;}
div[data-testid="stMetricLabel"] p {color: #b0b0b0; font-size: .86rem;}
div[data-testid="stMetricValue"] {font-size: 1.55rem; color: #efefef;}
.checks {display: flex; flex-wrap: wrap; gap: 10px; margin: 6px 0 4px 0;}
.check {border-radius: 12px; padding: 11px 16px; font-size: 1rem; border: 1px solid;}
.check.ok {background: #1f3a2a; border-color: #1f5a37; color: #8be0a9;}
.check.ko {background: #4a2526; border-color: #6b2a2c; color: #f5a3a3;}
.verdict {border-radius: 16px; padding: 28px 30px; margin: 0 0 20px 0; border: 1px solid #474c55;}
.verdict .big {font-size: clamp(1.5rem, 2.8vw, 2.15rem); font-weight: 800; color: #fff; line-height: 1.18;
               letter-spacing: -0.02em; max-width: 26ch;}
.verdict .small {color: #c9d3df; margin-top: 10px; font-size: 1.05rem; max-width: 70ch; line-height: 1.5;}
.verdict .small b {color: #fff; font-size: 1.12em;}
.verdict.achat {background: #24364d; border-left: 6px solid #338ced;}
.verdict.loc {background: #45301f; border-left: 6px solid #e76624;}
.etapes {display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 6px;}
.etape {background: #363a41; border: 1px solid #474c55; border-radius: 14px; padding: 18px;}
.etape b {display: block; color: #8cc0f5; margin-bottom: 4px;}
section[data-testid="stSidebar"] h2 {font-size: 1.02rem; color: #8cc0f5; margin-top: .6rem;}
.aide {font-size: .82rem; line-height: 1.4; border-radius: 10px; padding: 7px 10px; margin: -4px 0 12px 0; border: 1px solid;}
.aide.ok {background: #1f3a2a; border-color: #1f5a37; color: #8be0a9;}
.aide.ko {background: #4a2526; border-color: #6b2a2c; color: #f5a3a3;}
.aide.warn {background: #45391f; border-color: #6b5a2a; color: #f2c879;}
.aide.info {background: #24364d; border-color: #2f4a6b; color: #b9d6f5;}
</style>
""", unsafe_allow_html=True)
st.markdown(f"<style>{CSS_MARCHE}</style>", unsafe_allow_html=True)


DOSSIER_DATA = Path(__file__).resolve().parent / "data"
FICHIERS_BRUTS = [
    ("Taux hypothécaires (BNS)", "bns_hypotheques_zikrepro.csv"),
    ("Obligations de la Confédération (BNS)", "bns_obligations_confederation.csv"),
    ("Prix des appartements (OCSTAT)", "ocstat_prix_ppe.csv"),
    ("Prix des villas (OCSTAT)", "ocstat_prix_villas.csv"),
    ("Loyers (OCSTAT)", "ocstat_loyers.csv"),
    ("Frais et règles bancaires", "frais_et_regles.csv"),
    ("Casatax (Genève)", "casatax.csv"),
    ("Impôt sur le gain immobilier (IBGI)", "ibgi.csv"),
]


def _avec_liens(df):
    """Sépare le texte de la source et son lien, pour afficher un lien cliquable."""
    if "source" in df.columns:
        df = df.copy()
        df["lien"] = df["source"].map(lambda t: (re.findall(r"https?://\S+", str(t)) or [None])[0])
        df["source"] = df["source"].map(lambda t: re.sub(r"\s*https?://\S+", "", str(t)).strip(" ;,") or "voir le lien")
    return df


@st.dialog("Les données utilisées", width="large")
def fenetre_donnees():
    st.markdown("Toutes les hypothèses par défaut viennent de **sources publiques**. "
                "Voici les chiffres bruts, puis les paramètres calculés à partir d'eux.")
    onglets = st.tabs(["Paramètres calculés"] + [nom for nom, _ in FICHIERS_BRUTS])
    with onglets[0]:
        p = pd.read_csv(DOSSIER_DATA / "parametres.csv")
        p = p.rename(columns={"parametre": "Paramètre", "valeur": "Valeur", "unite": "Unité",
                              "formule": "Calcul", "source": "source"})
        st.dataframe(_avec_liens(p), hide_index=True, use_container_width=True,
                     column_config={"lien": st.column_config.LinkColumn("Lien", display_text="ouvrir")})
        st.caption("Ces valeurs sont calculées à partir des données brutes (onglets suivants) et préremplies dans l'outil. "
                   "Les taux BNS sont en plus relus en direct à chaque visite.")
    for onglet, (nom, fichier) in zip(onglets[1:], FICHIERS_BRUTS):
        with onglet:
            d = pd.read_csv(DOSSIER_DATA / "brut" / fichier)
            st.dataframe(_avec_liens(d), hide_index=True, use_container_width=True,
                         column_config={"lien": st.column_config.LinkColumn("Lien", display_text="ouvrir")})
            st.download_button("Télécharger ce fichier (CSV)", (DOSSIER_DATA / "brut" / fichier).read_bytes(),
                               fichier, "text/csv", key=f"dl_{fichier}")
    if st.button("Fermer", type="primary", key="fermer_donnees"):
        st.rerun()


@st.dialog("Vérification du calcul", width="large")
def fenetre_verification(h):
    st.markdown("**1. L'année 1 refaite à la main**, formule par formule, avec vos chiffres, "
                "puis comparée au résultat de l'outil.")
    lignes = calcul_main_annee1(h)
    tab = pd.DataFrame([{"Étape": n, "Formule": f, "Calcul à la main": chf(m), "Outil": chf(o),
                         "": "✓" if abs(m - o) < 1 else "✗"} for n, f, m, o in lignes])
    st.dataframe(tab, hide_index=True, use_container_width=True)
    ok = all(abs(m - o) < 1 for _, _, m, o in lignes)
    (st.success if ok else st.error)("Le calcul à la main et l'outil donnent les mêmes résultats."
                                     if ok else "Différence entre le calcul à la main et l'outil.")
    st.markdown("**2. Tests de cohérence** : l'outil réagit-il dans le bon sens quand on change une hypothèse ?")
    tests = tests_coherence(h)
    for txt, r in tests:
        st.markdown(f"{'✅' if r else '❌'} {txt}")
    st.caption(f"{sum(r for _, r in tests)} tests réussis sur {len(tests)}.")
    st.markdown("**3. Comparaison avec un outil externe (calculateur location/achat d'UBS)**")
    st.markdown("Avec l'exemple de la démo (prix 1'200'000, apport 240'000, taux 2,20 %), le calculateur d'UBS donne "
                "un coût d'achat de **3'649 CHF par mois** (amortissement 889, intérêts 1'760, entretien 1'000), "
                "exactement le coût mensuel de la 1re année calculé par notre outil avec un taux de 2,20 %. ✓ "
                "Le coût affiché plus haut peut être un peu différent : le taux par défaut suit le dernier taux publié par la BNS.")
    st.caption("Vérifié le 27.11.2026 sur ubs.com. UBS conclut « la location est moins chère » parce qu'il compare seulement "
               "les coûts mensuels ; notre outil compare le patrimoine (remboursement de la dette, hausse de la valeur, rendement "
               "de l'épargne), d'où une conclusion différente sur plusieurs années.")
    if st.button("Fermer", type="primary", key="fermer_verif"):
        st.rerun()


OUTILS = [
    ("Notre outil", None),
    ("Moneyland<br><small>louer ou acheter</small>", "https://www.moneyland.ch/fr/louer-ou-acheter-calculateur"),
    ("UBS<br><small>calculateur hypothécaire</small>", "https://www.ubs.com/ch/fr/services/mortgages-and-financing/calculators/mortgage-calculator.html"),
    ("UBS<br><small>calculateur location/achat</small>", "https://www.ubs.com/ch/fr/services/mortgages-and-financing/calculators/rent-or-buy-calculator.html"),
    ("BCGE<br><small>simulateur hypothécaire</small>", "https://bcge.ch/calculateur-hypothecaire"),
    ("MyFinanceTools<br><small>louer ou acheter</small>", "https://myfinancetools.io/fr/rent-vs-buy-calculator/"),
]
# ✓ oui (vérifié) · ✗ non · ~ en partie · ? pas pu vérifier
COMPARAISON = [
    ("Vérifie si la banque vous prêterait l'argent", ["✓", "✗", "✓", "✗", "✓", "✗"]),
    ("Compare l'achat avec la location",             ["✓", "✓", "✗", "~", "✗", "✓"]),
    ("Donne l'année à partir de laquelle acheter devient rentable", ["✓", "✗", "✗", "✗", "✗", "✓"]),
    ("Tient compte du rendement de l'épargne (coût d'opportunité)", ["✓", "✓", "✗", "✗", "✗", "✓"]),
    ("Tient compte des impôts",                      ["~", "✓", "✗", "✗", "✗", "~"]),
    ("Applique Casatax (aide genevoise)",            ["✓", "✗", "✗", "✗", "✗", "✗"]),
    ("Hypothèses par défaut tirées de données publiques genevoises", ["✓", "✗", "✗", "✗", "✗", "✗"]),
    ("Sources visibles et calcul vérifiable à la main", ["✓", "~", "✗", "~", "✗", "~"]),
    ("Neutre : ne vend pas d'hypothèque",            ["✓", "~", "✗", "✗", "✗", "✓"]),
]
COUL_SYMB = {"✓": "#8be0a9", "✗": "#f5a3a3", "~": "#f2c879", "?": "#9c9c9c"}


@st.dialog("Comparaison avec les outils existants", width="large")
def fenetre_comparaison():
    def entete(n, u):
        if not u:
            return f"<th>{n}</th>"
        return f'<th><a href="{u}" target="_blank" style="color:#8cc0f5">{n}</a></th>'
    entetes = "".join(entete(n, u) for n, u in OUTILS)
    lignes = "".join(
        "<tr><td class='crit'>" + crit + "</td>" + "".join(
            f"<td class='{'nous' if i == 0 else ''}' style='color:{COUL_SYMB[v]}'>{v}</td>" for i, v in enumerate(vals))
        + "</tr>" for crit, vals in COMPARAISON)
    st.markdown(f"""
<style>
.comp {{width: 100%; border-collapse: collapse; font-size: .9rem;}}
.comp th {{text-align: center; padding: 10px 6px; border-bottom: 1px solid #474c55; font-weight: 600; line-height: 1.2;}}
.comp th small {{font-weight: 400; color: #b0b0b0;}}
.comp td {{text-align: center; padding: 9px 6px; border-bottom: 1px solid #3a3e45; font-size: 1.1rem; font-weight: 700;}}
.comp td.crit {{text-align: left; font-size: .9rem; font-weight: 400; color: #efefef;}}
.comp td.nous, .comp th:nth-child(2) {{background: rgba(51,140,237,.14);}}
</style>
<table class="comp"><tr><th></th>{entetes}</tr>{lignes}</table>
""", unsafe_allow_html=True)
    st.caption("✓ oui · ✗ non · ~ en partie. "
               "Établi le 27.11.2026 à partir de la description publique de chaque outil ; nous ne les avons pas tous testés en détail. "
               "Moneyland ne vérifie pas la capacité financière et donne un résultat pour une durée choisie ; MyFinanceTools ne compte que l'impôt foncier (pas l'impôt sur le revenu) et contient des liens d'affiliation ; le simulateur BCGE (vérifié par notre groupe) demande le revenu pour juger la capacité financière, mais ne compte pas les impôts. "
               "Le calculateur location/achat d'UBS compare seulement les coûts du premier mois (amortissement, intérêts, entretien) au loyer, sans hausse des prix, sans rendement de l'épargne et, selon UBS, sans tenir compte des implications fiscales.")
    st.markdown("**En résumé** : Moneyland reste plus complet sur la fiscalité. Notre outil se distingue par "
                "Casatax, des hypothèses genevoises issues de données publiques "
                "et un calcul entièrement transparent et vérifiable.")
    if st.button("Fermer", type="primary", key="fermer_comp"):
        st.rerun()


def sources_et_methode():
    t5, t10 = TAUX_BNS["Fixe 5 ans"], TAUX_BNS["Fixe 10 ans"]
    d_obl = ".".join(reversed(oblig["date"].split("-"))) if oblig else "26.11.2026"
    with st.expander("Sources et méthode"):
        st.markdown(f"""
**Toutes les hypothèses par défaut viennent de sources publiques.** L'utilisateur peut les modifier dans la barre de gauche.

| Hypothèse | Valeur par défaut | Source publique | Comment on l'obtient |
|---|---|---|---|
| Taux hypothécaire fixe 5 ans | {t5:.2f} % | Banque nationale suisse (BNS), [data.snb.ch](https://data.snb.ch), série *zikrepro* | Moyenne des taux publiés pour les nouvelles hypothèques, {MOIS_TAUX}. Lu automatiquement. |
| Taux hypothécaire fixe 10 ans | {t10:.2f} % | BNS, série *zikrepro* | Idem. |
| Hausse des prix de l'immobilier | {PARAMS["hausse_prix"]:.2f} % / an | Office cantonal de la statistique (OCSTAT), statistique des transactions immobilières | Prix médian au m² des appartements non neufs à Genève : 8 535 CHF (2016) → 10 853 CHF (2024), soit (10 853 / 8 535)^(1/8) − 1. Les résultats 2025 (publiés le 19.11.2026) ne séparent plus les appartements neufs et non neufs (11 022 CHF/m² pour le marché libre, tous états) : on garde donc la série 2016-2024, qui est cohérente. |
| Hausse des prix des villas | {PARAMS["hausse_prix_villa"]:.2f} % / an | OCSTAT, statistique des transactions immobilières | Prix médian des villas non neuves : 1,690 million (2016) → 2,197 millions (2024), même méthode. Pour un logement neuf (appartement ou villa), on reprend la hausse du même type non neuf : les chiffres « neufs » de 2016 et 2024 ne sont pas comparables (zones de développement, forte variation sur un an). Choix dans « Type de logement acheté ». |
| Hausse des loyers | {PARAMS["hausse_loyers"]:.2f} % / an | OCSTAT, statistique cantonale des loyers | Loyers libres non neufs à Genève : +1,8 % (mai 2024 → mai 2025) et +1,3 % (mai 2025 → mai 2026). Moyenne géométrique des deux. |
| Rendement de l'épargne | {REND_DEFAUT:.2f} % | BNS, flux « taux actuels » (R10, taux au comptant 10 ans) | Rendement des obligations de la Confédération à 10 ans (placement sans risque), {d_obl}. Lu automatiquement. |
| Frais d'achat | {PARAMS["frais_achat"]:.1f} % du prix | Loi genevoise sur les droits d'enregistrement (rsGE D 3 30) | Droits d'enregistrement 3 % + registre foncier 0,3 % + notaire 0,6 % (milieu de la fourchette 0,5–0,7 %). |
| Frais de vente | 3 % du prix | Pratique du marché | Commission de courtage usuelle (2 à 3 %). |
| Entretien | 1 % de la valeur / an | Règles des banques suisses (p. ex. calculateur UBS) | Valeur utilisée par les banques pour les frais d'entretien. |
| Impôt sur le gain immobilier (IBGI) | 50 % avant 2 ans → 10 % de 10 à 25 ans → 2 % dès 25 ans | État de Genève, [ge.ch – calculer le montant de l'impôt](https://www.ge.ch/impot-benefices-gains-immobiliers/calculer-montant-impot) | Barème officiel selon la durée de détention (2 % après 25 ans depuis le 1er janvier 2025), appliqué au gain en cas de revente. |
| Casatax (résidence principale) | −{PARAMS["casatax_reduction"]:,.0f} CHF de droits d'enregistrement si prix ≤ {PARAMS["casatax_plafond"]:,.0f} CHF | Loi genevoise sur les droits d'enregistrement, art. 8A ; règlement rsGE D 3 30.03 (montants 2026) | Réduction = min(20 924 CHF ; 3 % du prix). La réduction de moitié des frais de cédule hypothécaire n'est pas comptée (calcul prudent). |
| Règles de financement | 20 % d'apport, charges ≤ 1/3 du revenu au taux théorique de 5 %, dette ramenée à 2/3 du prix en 15 ans | Directives de l'Association suisse des banquiers ; calculateur UBS | Appliquées telles quelles dans « Votre financement est-il possible ? » et dans le choix de la stratégie de remboursement. |
| Bandeau défilant | Les valeurs utilisées par le modèle : taux hypothécaires, rendement de l'épargne, hausse des prix et des loyers, Casatax, IBGI, taux théorique | BNS (*zikrepro*, flux « taux actuels » R10), OCSTAT, lois genevoises | Taux relus toutes les 3 heures ; les autres valeurs viennent du dossier `data/`. |

**Préparation des données** : chaque paramètre est calculé à partir des chiffres bruts publiés par les sources (formules ci-dessus). Cliquez sur **« Voir les données »** pour afficher les données brutes, les calculs et les liens vers les sources.

**Méthode de calcul**
- **Même départ** : les deux ménages ont la même épargne. L'acheteur paie l'apport et les frais d'achat avec, et place le reste ; le locataire place tout.
- **Frais d'achat** : droits d'enregistrement, registre foncier et notaire, moins Casatax si le logement est une résidence principale sous le plafond.
- **Même budget** : chaque année, celui dont le logement coûte le moins place la différence au rendement de l'épargne.
- **Acheteur** : paie les intérêts, le remboursement annuel et l'entretien. Patrimoine = valeur du bien − frais de vente − dette restante − IBGI + épargne placée.
- **IBGI (impôt sur le gain immobilier)** : gain = prix de vente net (après frais de vente) − prix d'achat − frais d'achat, ramené à 0 en cas de perte. Impôt = gain × taux selon la durée de détention : 50 % (moins de 2 ans), 40 %, 30 %, 20 %, 15 % (8 à 10 ans), 10 % (10 à 25 ans), 2 % (25 ans et plus).
- **Remboursement (amortissement)** : trois stratégies. *Minimum de la banque* : la dette redescend à 2/3 du prix en 15 ans (rien à rembourser si l'apport atteint 1/3). *Personnalisé* : montant annuel et durée au choix, avec une dette d'au plus 2/3 du prix après 15 ans. *Tout rembourser* : plus de dette à la fin, si le revenu le permet. Une fois le remboursement terminé, l'acheteur ne paie plus que les intérêts sur la dette gardée et l'entretien ; la simulation continue jusqu'à la durée choisie.
- **Locataire** : paie le loyer, qui augmente chaque année. Patrimoine = épargne placée.
- **Année d'équilibre** : première année à partir de laquelle le patrimoine de l'acheteur reste supérieur à celui du locataire.

**Limites**
- Impôt sur le revenu : volontairement non modélisé. Dès le 1er janvier 2029, la valeur locative est supprimée, tout comme la déduction des intérêts hypothécaires et des frais d'entretien (sauf une déduction limitée et temporaire pour les personnes qui achètent leur premier logement). L'achat ne change donc presque plus l'impôt sur le revenu ; les années avant 2029 et la déduction pour premier logement sont ignorées. Pas d'impôt sur la fortune, pas de 2e pilier. Sont comptés : les droits d'enregistrement (avec Casatax) et, en cas de revente, l'impôt genevois sur le gain immobilier (IBGI), déduit du patrimoine de l'acheteur. Le report de l'IBGI en cas de rachat d'une nouvelle résidence principale (remploi) n'est pas pris en compte.
- Frais liés à la cédule hypothécaire (inscription du gage) non comptés ; la réduction Casatax suppose d'habiter le logement au moins 3 ans.
- Taux hypothécaire constant (renouvellement supposé au même taux).
- Amortissement direct, du même montant chaque année (pas d'amortissement indirect par le 3e pilier).
- Hausses des prix et des loyers constantes, tirées du passé : elles ne prédisent pas l'avenir.
- Pas de risque : le rendement du placement et la hausse des prix sont appliqués chaque année comme s'ils étaient garantis.
- Le logement acheté et le logement loué sont supposés comparables : c'est à l'utilisateur de choisir deux logements équivalents.
- La vérification du financement applique les règles usuelles des banques suisses ; chaque banque peut appliquer ses propres critères.
""")


def pied_de_page():
    panneau("outils")
    c1, c2, c3 = st.columns([1, 1, 1.3])
    if c1.button("Voir les données", use_container_width=True, key="btn_donnees"):
        fenetre_donnees()
    h_courant = globals().get("h")
    if c2.button("Vérifier le calcul", use_container_width=True, key="btn_verif", disabled=h_courant is None,
                 help=None if h_courant else "Remplissez d'abord vos chiffres (ou cliquez sur « Voir une démo »)."):
        fenetre_verification(h_courant)
    if c3.button("Comparer avec les autres outils", use_container_width=True, key="btn_comp"):
        fenetre_comparaison()
    sources_et_methode()
    fermer_panneau()
    st.markdown(f"""
<div class="footer">
  <b>Avertissement.</b> Cet outil a été développé à des fins pédagogiques dans le cadre d'un projet universitaire.
  Les résultats reposent sur des hypothèses simplifiées (IBGI compté, mais pas d'impôt sur le revenu ni sur la fortune, taux constant,
  hausse des prix et des loyers constante) et ne constituent en aucun cas un conseil financier, fiscal ou hypothécaire. Les conditions réelles
  dépendent de votre banque et de votre situation personnelle : consultez un professionnel avant toute décision.<br>
  Données : Banque nationale suisse, Office cantonal de la statistique (Genève). Taux hypothécaires : {MOIS_TAUX}.
</div>""", unsafe_allow_html=True)

_PANNEAUX = []


def panneau(nom):
    """Ouvre un panneau (fond sombre, lisible sur la photo) ; ferme le précédent.
    Tout ce qui est affiché ensuite avec st.… va dans ce panneau. La barre latérale n'est pas concernée."""
    fermer_panneau()
    c = st.container(key=f"panneau-{nom}")
    c.__enter__()
    _PANNEAUX.append(c)


def fermer_panneau():
    while _PANNEAUX:
        _PANNEAUX.pop().__exit__(None, None, None)


def section(num, titre):
    panneau(f"s{num}")
    st.markdown(f'<div class="section"><div class="num">{num}</div><div class="titre">{titre}</div></div>',
                unsafe_allow_html=True)


def chf(x: float) -> str:
    return f"{x:,.0f} CHF".replace(",", "'")


def pc(x: float) -> str:
    """0.0209 -> « 2,09 % »."""
    return f"{100 * x:.2f} %".replace(".", ",")


# ---------------------------------------------------------------- Démo
TYPES_BIEN = {   # hausse par défaut, texte d'aide
    "Appartement (PPE) non neuf": ("hausse_prix",
        "OCSTAT, prix médian au m² des appartements non neufs à Genève : 8 535 CHF en 2016 → 10 853 CHF en 2024."),
    "Appartement (PPE) neuf": ("hausse_prix",
        "Pas de série comparable pour les appartements neufs : le chiffre 2024 de l'OCSTAT (10 284 CHF/m²) exclut les "
        "zones de développement, celui de 2016 (6 219 CHF/m²) non. On reprend donc la hausse des appartements non neufs "
        "(8 535 → 10 853 CHF/m²), car un logement neuf devient un logement « non neuf » après quelques années."),
    "Villa non neuve": ("hausse_prix_villa",
        "OCSTAT, prix médian des villas non neuves à Genève : 1,690 million en 2016 → 2,197 millions en 2024."),
    "Villa neuve": ("hausse_prix_villa",
        "Pas de série fiable pour les villas neuves (forte hausse sur une seule année : 2,030 → 2,190 millions entre "
        "2023 et 2024). On reprend la hausse des villas non neuves (1,690 → 2,197 millions entre 2016 et 2024)."),
}


def _maj_hausse():
    """Quand le type de logement change, la hausse revient à l'estimation OCSTAT de ce type."""
    st.session_state["hausse_prix"] = round(PARAMS[TYPES_BIEN[st.session_state["type_bien"]][0]], 2)


DEMO = {"prix": 1_200_000, "loyer": 2_700, "revenu": 220_000, "apport": 240_000,
        "epargne": 300_000}
CLES_REMB = ("strategie", "amort_perso", "_amort_perso_min", "annees_perso", "annees_tout")
STRATEGIES = {"Minimum de la banque": "minimum", "Personnalisé": "personnalise", "Tout rembourser": "integral"}


def _reset_remb():
    for k in CLES_REMB:
        st.session_state.pop(k, None)
    for k in [k for k in st.session_state if str(k).startswith("taux_")]:
        st.session_state.pop(k, None)      # le taux hypothécaire revient au taux BNS du moment


def charger_demo():
    for k, v in DEMO.items():
        st.session_state[k] = v
    _reset_remb()
    st.session_state["type_bien"] = next(iter(TYPES_BIEN))     # la démo : un appartement non neuf
    _maj_hausse()


def effacer():
    for k in DEMO:
        st.session_state[k] = None
    _reset_remb()
    st.session_state.pop("hausse_prix", None)                  # revient à l'estimation du type choisi


# ---------------------------------------------------------------- Saisie
sb = st.sidebar
b1, b2 = sb.columns(2)
b1.button("Voir une démo", on_click=charger_demo, type="primary", use_container_width=True)
b2.button("Effacer", on_click=effacer, use_container_width=True)
sb.header("1. Vos deux logements")
prix = sb.number_input("Prix du logement à acheter (CHF)", min_value=0, value=None, key="prix", step=10_000,
                       placeholder="ex. 1200000")
aide_prix = sb.empty()
type_bien = sb.selectbox("Type de logement acheté", list(TYPES_BIEN), key="type_bien", on_change=_maj_hausse,
                         help="Fixe la hausse annuelle de la valeur par défaut, d'après l'OCSTAT. Vous pouvez la modifier plus bas.")
loyer = sb.number_input("Loyer du logement à louer (CHF/mois)", min_value=0, value=None, key="loyer", step=50,
                        placeholder="ex. 2700")

sb.header("2. Votre revenu")
revenu = sb.number_input("Revenu brut du ménage (CHF/an)", min_value=0, value=None, key="revenu", step=5_000,
                         placeholder="ex. 220000")
aide_revenu = sb.empty()

sb.header("3. Votre financement")
ss = st.session_state
# Ces réglages sont saisis plus bas : on reprend leur dernière valeur pour calculer les minimums tout de suite.
def frais_de(p):
    """Frais d'achat en CHF pour un prix p (Casatax compris), avec les hypothèses de la barre de gauche."""
    return Hypotheses(prix=p, loyer_mensuel=0, revenu_annuel=0, epargne=0, emprunt=0, taux_hypo=0, amort_annuel=0,
                      frais_achat=ss.get("frais_achat", round(PARAMS["frais_achat"], 2)) / 100,
                      horizon=ss.get("horizon", 30), residence_principale=ss.get("horizon", 30) >= 3,
                      casatax_plafond=PARAMS["casatax_plafond"], casatax_reduction=PARAMS["casatax_reduction"]).frais


def valeur_auto(cle, minimum):
    """Met le champ au minimum s'il est vide, sous le minimum, ou s'il suivait déjà le minimum précédent."""
    prec = ss.get(f"_{cle}_min")
    v = ss.get(cle)
    if v is None or v < minimum or (prec is not None and v == prec):
        ss[cle] = minimum
    ss[f"_{cle}_min"] = minimum


emprunt_max_rev = None
if prix:
    if revenu:
        emprunt_max_rev = emprunt_max_revenu(prix, revenu, "minimum")
    emprunt_max = min(0.8 * prix, emprunt_max_rev) if emprunt_max_rev is not None else 0.8 * prix
    apport_min = min(int(-(-(prix - emprunt_max) // 1)), prix)          # arrondi au franc supérieur
    valeur_auto("apport", apport_min)
    if ss["apport"] > prix:
        ss["apport"] = prix
    apport = sb.number_input("Votre apport (CHF)", min_value=apport_min, max_value=int(prix), value=None,
                             key="apport", step=10_000,
                             help="Rempli automatiquement avec le minimum demandé par la banque. "
                                  "Vous pouvez l'augmenter, pas le baisser.")
    emprunt = prix - apport
    sb.caption(f"➡️ Vous empruntez **{chf(emprunt)}** ({emprunt / prix:.0%} du prix).")
    if apport_min > 0.2 * prix + 0.5:
        sb.markdown(f'<div class="aide warn">⚠ Votre revenu limite l’emprunt à {chf(emprunt_max)} : '
                    f'l’apport minimum passe de 20 % à <b>{chf(apport_min)}</b> ({apport_min / prix:.0%} du prix).</div>',
                    unsafe_allow_html=True)

    epargne_min = int(-(-(apport + frais_de(prix)) // 1))
    valeur_auto("epargne", epargne_min)
    epargne = sb.number_input("Votre épargne (CHF)", min_value=epargne_min, value=None, key="epargne", step=5_000,
                              help="Au minimum l'apport + les frais d'achat. Si vous avez plus, entrez-le : "
                                   "le surplus est placé (pour l'acheteur comme pour le locataire).")
    sb.caption(f"➡️ Minimum : apport {chf(apport)} + frais d'achat {chf(frais_de(prix))}"
               + (f" · il vous reste {chf(epargne - epargne_min)} à placer." if epargne > epargne_min else "."))
else:
    for _c in ("apport", "epargne"):
        ss[_c] = None
    sb.number_input("Votre apport (CHF)", min_value=0, value=None, key="apport", disabled=True,
                    placeholder="entrez d'abord le prix")
    sb.number_input("Votre épargne (CHF)", min_value=0, value=None, key="epargne", disabled=True,
                    placeholder="entrez d'abord le prix")
    apport = epargne = emprunt = None

# Taux moyens publiés pour les nouvelles hypothèques : BNS, cube zikrepro (D0 = "M" moyenne,
# D1 = "50" fixe 5 ans / "10" fixe 10 ans), lus en direct. Valeurs de secours : septembre 2026.
TAUX_BNS, MOIS_TAUX = taux_hypothecaires({"Fixe 5 ans": round(PARAMS["taux_fixe_5_ans"], 2),
                                            "Fixe 10 ans": round(PARAMS["taux_fixe_10_ans"], 2)})
type_hypo = sb.selectbox("Type d'hypothèque", list(TAUX_BNS), index=1)
taux = sb.number_input("Taux hypothécaire (%)", min_value=0.0, max_value=15.0,
                       value=TAUX_BNS[type_hypo], step=0.05, format="%.2f",
                       key=f"taux_{type_hypo}",
                       help=f"Taux moyen des nouvelles hypothèques publié par la BNS ({MOIS_TAUX}). "
                            "Modifiez-le si votre banque vous propose un autre taux.")
amort_min = amortissement_minimum(prix, emprunt) if prix and emprunt is not None else None
sb.markdown("**Comment voulez-vous rembourser le prêt ?**")
amort, duree_amort = 0.0, 0
if emprunt:
    seuil = 2 / 3 * prix                                   # la dette doit redescendre à 2/3 du prix en 15 ans
    excedent = max(emprunt - seuil, 0)                     # = hypothèque de 2e rang
    budget = budget_remboursement(prix, emprunt, revenu)   # remboursement max. pour charges ≤ 1/3 du revenu
    if ss.get("strategie") not in STRATEGIES:
        ss["strategie"] = "Minimum de la banque"
    strategie = STRATEGIES[sb.radio(
        "Stratégie de remboursement", list(STRATEGIES), key="strategie",
        help="Minimum de la banque : la dette redescend à 2/3 du prix en 15 ans, puis vous ne payez plus que les intérêts. "
             "Personnalisé : vous choisissez le montant par an et la durée (en respectant la règle des 2/3 en 15 ans). "
             "Tout rembourser : plus aucune dette à la fin, si votre revenu le permet.")]

    if strategie == "minimum":
        amort, duree_amort = plan_minimum(prix, emprunt)
        if amort > 0:
            sb.caption(f"➡️ **{chf(amort)} par an pendant 15 ans** : la dette redescend de {chf(emprunt)} "
                       f"à {chf(seuil)} (2/3 du prix). Dès l'année 16, vous ne payez plus que les intérêts "
                       f"sur {chf(seuil)}.")
        else:
            sb.caption(f"➡️ Votre apport atteint déjà 1/3 du prix : **pas d'amortissement obligatoire**. "
                       f"Vous payez seulement les intérêts sur {chf(emprunt)}.")

    elif strategie == "personnalise":
        a_lo = int(-(-amort_min // 1))                     # minimum de la banque, arrondi au franc supérieur
        a_hi = int(min(budget, emprunt) if budget is not None else emprunt)
        a_hi = max(a_hi, a_lo)
        valeur_auto("amort_perso", a_lo)
        ss["amort_perso"] = min(ss["amort_perso"], a_hi)
        if a_lo < a_hi:
            amort = sb.slider("Remboursement par an (CHF)", min_value=a_lo, max_value=a_hi, step=1, key="amort_perso",
                              help=(f"Au moins {chf(a_lo)} (règle des 2/3 en 15 ans)" if a_lo > 0 else
                                    "Pas de minimum : votre apport atteint déjà 1/3 du prix")
                                   + (f", au plus {chf(a_hi)} (charges ≤ 1/3 du revenu)." if budget is not None else "."))
        else:
            amort = float(a_lo)
            sb.caption(f"Montant imposé par la banque et votre revenu : **{chf(amort)} par an**.")
        if 0 < amort_min and amort <= a_lo:
            amort = amort_min                              # au minimum : exactement ce qu'il faut pour revenir à 2/3
        if amort > 0:
            n_lo, n_hi = durees_personnalise(prix, emprunt, amort)
            if ss.get("annees_perso") is None:
                ss["annees_perso"] = min(max(15, n_lo), n_hi)
            ss["annees_perso"] = min(max(ss["annees_perso"], n_lo), n_hi)
            if n_lo < n_hi:
                duree_amort = sb.slider("Pendant combien d'années ?", min_value=n_lo, max_value=n_hi, key="annees_perso",
                                        help=(f"Au moins {n_lo} ans pour que la dette soit à 2/3 du prix après 15 ans. "
                                              if excedent > 0 else "")
                                             + f"Au plus {n_hi} ans (au-delà, le prêt serait déjà remboursé).")
            else:
                duree_amort = n_hi
                sb.caption(f"Durée imposée : **{n_hi} ans**.")
            garde = max(emprunt - amort * duree_amort, 0)
            derniere = emprunt - amort * (duree_amort - 1)          # ce qui reste à rembourser la dernière année
            sb.caption(f"➡️ **{chf(amort)} par an pendant {duree_amort} ans**"
                       + (f" (la dernière année : {chf(derniere)}, le solde). " if garde <= 0.5 and derniere < amort - 0.5 else ". ")
                       + (f"Dès l'année {duree_amort + 1}, vous ne payez plus que les intérêts sur **{chf(garde)}**."
                          if garde > 0.5 else "Ensuite, il ne reste plus de dette."))
        else:
            sb.caption(f"➡️ Vous ne remboursez rien : vous payez seulement les intérêts sur {chf(emprunt)}.")

    else:  # tout rembourser
        n_lo, n_hi = durees_integral(prix, emprunt, revenu)
        if n_lo > n_hi:
            duree_amort = n_hi
            sb.markdown(f'<div class="aide ko">✗ Avec votre revenu, tout rembourser prendrait au moins '
                        f'{"plus de " + str(DUREE_MAX) if n_lo > DUREE_MAX else n_lo} ans '
                        f'(charges ≤ 1/3 du revenu), alors que la banque exige 2/3 du prix en 15 ans '
                        f'(au plus {n_hi} ans pour tout rembourser). Choisissez une autre stratégie.</div>',
                        unsafe_allow_html=True)
        else:
            if ss.get("annees_tout") is None:
                ss["annees_tout"] = min(max(25, n_lo), n_hi)
            ss["annees_tout"] = min(max(ss["annees_tout"], n_lo), n_hi)
            if n_lo < n_hi:
                duree_amort = sb.slider("En combien d'années ?", min_value=n_lo, max_value=n_hi, key="annees_tout",
                                        help=(f"Au moins {n_lo} ans (sinon trop lourd pour votre revenu). " if n_lo > 1 else "")
                                             + f"Au plus {n_hi} ans"
                                             + (" (règle des 2/3 en 15 ans)." if n_hi < DUREE_MAX else "."))
            else:
                duree_amort = n_hi
                sb.caption(f"Durée imposée : **{n_hi} ans**.")
        amort = emprunt / duree_amort
        sb.caption(f"➡️ **{chf(amort)} par an pendant {duree_amort} ans** : plus aucune dette "
                   f"après l'année {duree_amort}.")
aide_remb = sb.empty()

sb.header("4. Votre projet")
horizon = sb.slider("Combien d'années comptez-vous rester ?", 1, DUREE_MAX, 30, key="horizon")
# Casatax (Genève) : automatique dès qu'on reste au moins 3 ans (résidence principale)
residence = horizon >= 3
if prix:
    if not residence:
        sb.caption("Casatax : non, il faut habiter le logement au moins 3 ans.")
    elif prix > PARAMS["casatax_plafond"]:
        sb.caption(f"Casatax : non, le prix dépasse le plafond de {chf(PARAMS['casatax_plafond'])}.")
    else:
        sb.caption(f"✓ Casatax appliqué automatiquement : −{chf(min(PARAMS['casatax_reduction'], 0.03 * prix))} "
                   "de droits d'enregistrement (résidence principale, au moins 3 ans).")

HAUSSE_ESTIMEE = round(PARAMS[TYPES_BIEN[type_bien][0]], 2)
if ss.get("hausse_prix") is None:
    ss["hausse_prix"] = HAUSSE_ESTIMEE
hausse_prix = sb.slider("Hausse annuelle de la valeur du logement (%)", min_value=-3.0, max_value=6.0,
                        step=0.05, format="%.2f %%", key="hausse_prix",
                        help=f"{type_bien} — estimation par défaut : {pc(HAUSSE_ESTIMEE / 100)} par an. "
                             + TYPES_BIEN[type_bien][1] + " Cette période a connu des taux très bas : mettez 0 % pour "
                             "voir ce qui se passe si le logement ne prend pas de valeur.")
if prix:
    valeur_finale = prix * (1 + hausse_prix / 100) ** horizon
    sb.caption(f"➡️ Valeur du logement après {horizon} ans : **{chf(valeur_finale)}**"
               + (f" (estimation OCSTAT : {HAUSSE_ESTIMEE:.2f} %)." if abs(hausse_prix - HAUSSE_ESTIMEE) > 1e-9
                  else " (tendance 2016-2024, OCSTAT)."))
if hausse_prix > PARAMS["hausse_loyers"] + 0.5:
    sb.caption(f"⚠ Hypothèse optimiste : les prix montent plus vite que les loyers ({PARAMS['hausse_loyers']:.2f} % par an).")
    aide_prix_loyers = sb.empty()      # rempli plus bas, une fois la simulation possible
else:
    aide_prix_loyers = None

sb.divider()
sb.caption("Hypothèses (préremplies, modifiables)")
# Valeurs par défaut tirées de données publiques (voir README) :
# Toutes ces valeurs sont calculées par data/preparer_donnees.py et lues dans data/parametres.csv :
# - hausse des prix : OCSTAT, appartements PPE non neufs, prix médian au m2 : 8 535 CHF (2016) -> 10 853 CHF (2024)
# - hausse des loyers : OCSTAT, loyers libres non neufs, +1,8 % (2024-25) et +1,3 % (2025-26) -> 1,5 % par an
# - rendement : BNS, obligations de la Confédération à 10 ans (dernière valeur, lue en direct ; 0,575 % au 26.11.2026)
# - frais d'achat : droits d'enregistrement 3 % (LDE, Genève) + registre foncier 0,3 % + notaire 0,6 %
oblig = taux_rss("R10")
REND_DEFAUT = round(float(oblig["valeur"]), 2) if oblig else round(PARAMS["rendement_epargne"], 2)

with sb.expander("Marché", expanded=False):
    hausse_loyers = st.number_input("Hausse annuelle des loyers (%)", -5.0, 10.0, round(PARAMS["hausse_loyers"], 2), 0.1,
                                    help="OCSTAT, loyers libres à Genève : +1,8 % (2024-2025) et +1,3 % (2025-2026).")
    rendement = st.number_input("Rendement de l'épargne placée (%)", -5.0, 15.0, REND_DEFAUT, 0.05,
                                help="BNS, rendement des obligations de la Confédération à 10 ans (placement sans risque), dernière valeur publiée.")

with sb.expander("Frais", expanded=False):
    frais_achat = st.number_input("Frais d'achat (% du prix)", 0.0, 15.0, round(PARAMS["frais_achat"], 2), 0.5, key="frais_achat",
                                  help="Droits d'enregistrement genevois 3 % (loi D 3 30) + registre foncier 0,3 % + notaire 0,6 %.")
    frais_vente = st.number_input("Frais de vente (% du prix de vente)", 0.0, 10.0, round(PARAMS["frais_vente"], 2), 0.5,
                                  help="Commission de courtage usuelle (2 à 3 %).")
    entretien = st.number_input("Entretien et charges (% de la valeur/an)", 0.0, 5.0, round(PARAMS["entretien"], 2), 0.1,
                                help="Règle des banques suisses (ex. calculateur UBS) : environ 1 % de la valeur par an.")


# ---------------------------------------------------------------- Aide à la saisie
def aide(ph, etat, txt):
    ph.markdown(f'<div class="aide {etat}">{txt}</div>', unsafe_allow_html=True)


# Prix : le plus cher qu'on peut acheter avec ce revenu et seulement 20 % d'apport
if revenu:
    pmax = prix_max_apport_20(revenu, "minimum")
    if not prix:
        aide(aide_prix, "info", f"Avec votre revenu et 20 % d'apport, vous pouvez viser <b>jusqu'à {chf(pmax)}</b> environ.")
    elif prix <= pmax:
        aide(aide_prix, "ok", f"✓ Avec 20 % d'apport, votre revenu suffit jusqu'à {chf(pmax)} environ.")
    else:
        aide(aide_prix, "warn", f"⚠ Au-delà de {chf(pmax)} environ, votre revenu ne suffit plus avec 20 % d'apport : "
                                f"il faut un apport plus grand (calculé automatiquement plus bas).")

if prix:
    # Revenu : ce qu'il faudrait pour n'apporter que 20 %
    d80 = 0.8 * prix
    a80 = amortissement_minimum(prix, d80)
    r80 = 3 * charges_theoriques(prix, d80, a80)
    if revenu is None:
        aide(aide_revenu, "info", f"Pour emprunter 80 % du prix, il faut un revenu d'<b>au moins {chf(r80)}</b> par an.")
    elif revenu >= r80:
        aide(aide_revenu, "ok", f"✓ Suffisant pour emprunter 80 % du prix (minimum {chf(r80)} par an).")
    else:
        aide(aide_revenu, "warn", f"⚠ Pour n'apporter que 20 %, il faudrait <b>{chf(r80)}</b> par an "
                                  f"(il manque {chf(r80 - revenu)}). Sinon, l'apport minimum augmente.")

    if emprunt and revenu and 3 * charges_theoriques(prix, emprunt, amort) > revenu + 1:
        aide(aide_remb, "ko", "✗ Remboursement trop rapide pour votre revenu : choisissez plus d'années.")

# ---------------------------------------------------------------- En-tête
ticker = bandeau(TAUX_BNS, [
    ("Hausse des prix des appartements", f"{PARAMS['hausse_prix']:.2f} % / an".replace(".", ","), "OCSTAT, 2016-2024"),
    ("Hausse des prix des villas", f"{PARAMS['hausse_prix_villa']:.2f} % / an".replace(".", ","), "OCSTAT, 2016-2024"),
    ("Hausse des loyers", f"{PARAMS['hausse_loyers']:.2f} % / an".replace(".", ","), "OCSTAT"),
    ("Casatax", f"−{chf(PARAMS['casatax_reduction'])}", f"jusqu'à {chf(PARAMS['casatax_plafond'])}"),
    ("IBGI", "50 % → 2 %", "selon la durée de détention"),
    ("Taux théorique des banques", "5 %", "charges ≤ 1/3 du revenu"),
])
if ticker:
    st.markdown(ticker, unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>Acheter ou louer à Genève ?</h1>
  <p>Entrez le logement que vous pourriez acheter, celui que vous pourriez louer et votre situation.
  L'outil compare votre <b>patrimoine</b> dans les deux cas, année après année, et vous dit
  <b>à partir de quand acheter devient plus rentable</b>.</p>
  <div class="chips"><span class="chip">Règles des banques suisses</span>
  <span class="chip">Taux BNS</span><span class="chip">Marché genevois</span></div>
  <div class="credit">Photo : Jurate Daugelaite, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank">CC BY-SA 4.0</a>, via Wikimedia Commons</div>
</div>
""", unsafe_allow_html=True)

manquants = [nom for nom, v in [
    ("le prix du logement", prix), ("le loyer", loyer), ("votre revenu", revenu),
] if v is None or (nom in ("le prix du logement", "le loyer") and v == 0)]
if manquants:
    st.markdown("""
<div class="etapes">
  <div class="etape"><b>1 · Les deux logements</b>Le prix de l'appartement à acheter et le loyer de celui à louer.</div>
  <div class="etape"><b>2 · Votre revenu</b>Votre revenu brut annuel.</div>
  <div class="etape"><b>3 · Votre financement</b>L'apport minimum et l'épargne nécessaire se remplissent tout seuls ; vous pouvez les augmenter.</div>
</div>
""", unsafe_allow_html=True)
    liste = manquants[0] if len(manquants) == 1 else ", ".join(manquants[:-1]) + " et " + manquants[-1]
    st.info("Entrez " + liste + ".")
    st.button("Pas d'idée ? Voir une démo", on_click=charger_demo, type="primary", key="demo_main")
    pied_de_page()
    st.stop()

h = Hypotheses(
    prix=prix, loyer_mensuel=loyer, revenu_annuel=revenu, epargne=epargne,
    emprunt=emprunt, taux_hypo=taux / 100,
    amort_annuel=amort, duree_amort=duree_amort,
    frais_achat=frais_achat / 100, frais_vente=frais_vente / 100, entretien=entretien / 100,
    hausse_prix=hausse_prix / 100, hausse_loyers=hausse_loyers / 100, rendement=rendement / 100,
    horizon=horizon,
    residence_principale=residence,
    casatax_plafond=PARAMS["casatax_plafond"], casatax_reduction=PARAMS["casatax_reduction"],
)

if aide_prix_loyers is not None:
    _ll = simuler(Hypotheses(**{**h.__dict__, "hausse_prix": h.hausse_loyers}))
    _e = annee_equilibre(_ll)
    aide_prix_loyers.caption(
        f"Si les prix montaient comme les loyers ({pc(h.hausse_loyers)} par an), "
        + (f"acheter deviendrait rentable à partir de la **{_e}e année**." if _e else
           f"acheter ne deviendrait pas rentable en {horizon} ans."))

# ---------------------------------------------------------------- Financement
fin = controle_financement(h)
section(1, "Votre financement est-il possible ?")

regles = [
    (fin["part_apport"] >= 0.20, f"Apport de {fin['part_apport']:.0%} du prix (min. 20 %)"),
    (h.epargne >= h.apport + h.frais, f"Épargne suffisante ({chf(h.apport + h.frais)} nécessaires)"),
    (fin["ratio"] <= 1 / 3, f"Charges théoriques : {100 * fin['ratio']:.1f} % du revenu (max. 1/3, soit 33,3 %)".replace(".", ",", 1)),
]
st.markdown('<div class="checks">' + "".join(
    f'<div class="check {"ok" if ok else "ko"}">{"✓" if ok else "✗"} {txt}</div>' for ok, txt in regles
) + "</div>", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Votre apport", chf(fin["apport"]))
c2.metric("Frais d'achat", chf(fin["frais"]),
          f"-{chf(fin['casatax'])} grâce à Casatax" if fin["casatax"] else None, delta_color="inverse")
c3.metric("Hypothèque", chf(h.emprunt))
c4.metric(f"Remboursement / an ({h.duree_amort} ans)" if h.amort_annuel > 0 else "Remboursement / an",
          chf(h.amort_annuel),
          help="Montant remboursé chaque année, selon la stratégie choisie dans « Comment voulez-vous rembourser le prêt ? ». "
               + ("Vous n'empruntez rien : rien à rembourser, pas d'intérêts." if h.emprunt <= 0 else
                  "Aucun remboursement : on paie chaque année les intérêts sur toute l'hypothèque." if h.amort_annuel <= 0 else
                  f"Après {h.duree_amort} ans, le prêt est entièrement remboursé : plus d'intérêts à payer, "
                  "seulement l'entretien." if h.dette_gardee <= 0.5 else
                  f"Après {h.duree_amort} ans, on ne paie plus que les intérêts sur la dette gardée ({chf(h.dette_gardee)})."))

if fin["casatax"]:
    st.markdown(f'<div class="check ok" style="margin:8px 0">✓ <b>Casatax</b> : comme résidence principale à moins de '
                f'{chf(h.casatax_plafond)}, vous économisez <b>{chf(fin["casatax"])}</b> de droits d\'enregistrement '
                f'(aide genevoise, à condition d\'y habiter au moins 3 ans).</div>', unsafe_allow_html=True)
elif residence and h.horizon < 3:
    st.caption("Pas de Casatax : il faut habiter le logement au moins 3 ans, sinon la réduction doit être remboursée.")
elif residence and h.prix > h.casatax_plafond:
    st.caption(f"Pas de Casatax : le prix dépasse le plafond de {chf(h.casatax_plafond)}.")
for a in fin["avertissements"]:
    st.warning(a)
if not fin["ok"]:
    for e in fin["erreurs"]:
        st.error(e)
    st.info(f"Revenu minimum pour ce logement : **{chf(fin['revenu_minimum'])}** par an.")
    st.warning("**La banque refuserait ce financement.** Les résultats ci-dessous sont affichés "
               "à titre de comparaison seulement : en pratique, cet achat ne serait pas possible "
               "avec ces chiffres.")

# ---------------------------------------------------------------- Simulation
lignes = simuler(h)
df = pd.DataFrame(lignes)
eq = annee_equilibre(lignes)
fin_h = lignes[-1]

section(2, "Le verdict" if fin["ok"] else "Le verdict (si la banque acceptait)")
if eq:
    st.markdown(f"""
<div class="verdict achat">
  <div class="big">Acheter devient plus rentable à partir de la {eq}<sup>e</sup> année.</div>
  <div class="small">Si vous restez moins de {eq} ans, louer vous laisse plus de patrimoine.
  Après {horizon} ans, l'achat vous rapporte <b>{chf(fin_h['ecart'])}</b> de plus.</div>
</div>""", unsafe_allow_html=True)
else:
    st.markdown(f"""
<div class="verdict loc">
  <div class="big">Sur {horizon} ans, louer reste plus avantageux.</div>
  <div class="small">Après {horizon} ans, la location vous laisse <b>{chf(-fin_h['ecart'])}</b> de plus que l'achat.</div>
</div>""", unsafe_allow_html=True)

fin_amort = fin_amortissement(lignes)           # dernière année de remboursement (0 = aucun)
montre_apres = 0 < fin_amort < horizon          # l'amortissement s'arrête pendant la période simulée
if montre_apres:
    c1, c_apres, c2 = st.columns(3)
else:
    c1, c2 = st.columns(2)
c1.metric("Achat : coût par mois (1re année)", chf(lignes[0]["cout_acheteur"] / 12),
          help="1re année : intérêts + remboursement + entretien, divisés par 12. "
               "Ce coût change ensuite : voir l'onglet « Dépenses mensuelles ».")
if montre_apres:
    l_apres = lignes[fin_amort]                 # première année sans remboursement
    baisse = (lignes[fin_amort - 1]["cout_acheteur"] - l_apres["cout_acheteur"]) / 12
    c_apres.metric(f"Achat : par mois dès l'année {l_apres['annee']}", chf(l_apres['cout_acheteur'] / 12),
                   f"-{chf(baisse)} par mois", delta_color="inverse",   # signe moins ASCII : Streamlit y reconnaît une baisse
                   help=(f"Plus de remboursement : seulement les intérêts sur {chf(l_apres['dette'])} et l'entretien."
                         if l_apres["dette"] > 1 else "Prêt remboursé : seulement l'entretien.")
                        + f" Baisse par rapport à l'année {fin_amort}, la dernière année de remboursement.")
c2.metric("Location : loyer par mois (1re année)", chf(loyer))
c3, c4 = st.columns(2)
c3.metric(f"Patrimoine après {horizon} ans", f"{chf(fin_h['patrimoine_acheteur'])}",
          f"{chf(fin_h['ecart'])} vs location", delta_color="normal")
# Part du prix d'achat payée à la fin : apport + tout ce qui a été remboursé (= prix − dette restante)
rembourse_total = h.emprunt - fin_h["dette"]
part_payee = (h.prix - fin_h["dette"]) / h.prix
c4.metric(f"Part du bien payée après {horizon} ans", f"{100 * part_payee:.1f} %".replace(".", ","),
          help=f"Apport {chf(h.apport)} + remboursements {chf(rembourse_total)} = {chf(h.prix - fin_h['dette'])}, "
               f"sur un prix d'achat de {chf(h.prix)}. "
               + (f"Il reste {chf(fin_h['dette'])} de dette ({100 * fin_h['dette'] / h.prix:.1f} % du prix)."
                  .replace(".", ",", 1) if fin_h["dette"] > 1 else
                  "Pas d'emprunt : le bien est payé entièrement avec l'apport." if h.emprunt <= 0 else
                  "Le prêt est entièrement remboursé."))
c4.caption(f"Apport {100 * h.apport / h.prix:.1f} % + remboursé {100 * rembourse_total / h.prix:.1f} % du prix d'achat."
           .replace(".", ",", 2))

if h.emprunt <= 0:
    st.caption("Vous n'empruntez rien : pas d'intérêts ni de remboursement. Chaque année, l'acheteur ne paie que l'entretien.")
elif fin_amort == 0:
    st.caption(f"Aucun amortissement : chaque année, l'acheteur paie seulement les intérêts sur {chf(h.emprunt)} "
               "et l'entretien. La dette est remboursée avec le prix de vente si vous vendez.")
elif fin_amort < horizon:
    apres = lignes[fin_amort]                   # première année sans remboursement
    debut = (f"À partir de l'année {apres['annee']}, les remboursements sont terminés : le coût de l'acheteur "
             f"descend à environ {chf(apres['cout_acheteur'] / 12)} par mois "
             f"({'intérêts + entretien' if apres['dette'] > 1 else 'entretien seulement'}), "
             f"contre un loyer d'environ {chf(apres['loyer'] / 12)} cette année-là "
             f"({chf(loyer)} au départ, + {pc(h.hausse_loyers)} par an). ")
    if apres["dette"] > 1:
        texte_fin = (f"Vous ne payez plus que les intérêts sur la dette gardée ({chf(apres['dette'])}) : en Suisse, "
                     "on la garde en général, et on la rembourse avec le prix de vente si on vend. "
                     + ("Pour en rembourser davantage, augmentez le montant ou la durée, ou choisissez « Tout rembourser »."
                        if strategie == "personnalise" else
                        "Pour la rembourser aussi, choisissez « Tout rembourser » ou « Personnalisé »."))
    else:
        texte_fin = "Le prêt est entièrement remboursé : il n'y a plus d'intérêts à payer."
    st.caption(debut + texte_fin)
else:
    if fin_h["dette"] <= 1:
        st.caption(f"Le prêt est entièrement remboursé à la fin de la période simulée (année {horizon}).")
    elif h.duree_amort > horizon:
        st.caption(f"Le remboursement dure {h.duree_amort} ans, plus longtemps que les {horizon} ans simulés : "
                   f"après {horizon} ans, il reste {chf(fin_h['dette'])} de dette, remboursés avec le prix de vente.")
    else:
        st.caption(f"Le remboursement se termine à la fin de la période simulée (année {horizon}) : il reste "
                   f"{chf(fin_h['dette'])} de dette, remboursés avec le prix de vente si vous vendez.")

# ---------------------------------------------------------------- Graphiques
section(3, "L'évolution année par année")

AXES = dict(gridColor=GRILLE, domain=False, tickColor=GRILLE,
            labelColor=TEXTE2, titleColor=TEXTE2, labelFontSize=12, titleFontSize=12)

def style(ch):
    return (ch.configure(font="Inter", background="transparent").configure_axis(**AXES).configure_view(stroke=None)
              .configure_legend(orient="top", labelColor=TEXTE, titleColor=TEXTE2, labelFontSize=13))

large = df[["annee", "patrimoine_acheteur", "patrimoine_locataire", "ecart"]]
long = large.melt(id_vars="annee", value_vars=["patrimoine_acheteur", "patrimoine_locataire"],
                  var_name="option", value_name="patrimoine")
long["option"] = long["option"].map({"patrimoine_acheteur": "Acheter", "patrimoine_locataire": "Louer"})
couleurs = alt.Scale(domain=["Acheter", "Louer"], range=[BLEU, ORANGE])

survol = alt.selection_point(fields=["annee"], nearest=True, on="mouseover", empty=False)
base = alt.Chart(long).encode(
    x=alt.X("annee:Q", title="Années", axis=alt.Axis(tickMinStep=1, format="d")),
    y=alt.Y("patrimoine:Q", title="Patrimoine net (CHF)", axis=alt.Axis(format="~s")),
    color=alt.Color("option:N", scale=couleurs, legend=alt.Legend(title=None, orient="top", direction="horizontal")),
)
courbes = base.mark_line(strokeWidth=2.5, interpolate="monotone")
points = base.mark_point(filled=True, size=80, stroke="#2b2e34", strokeWidth=2).encode(
    opacity=alt.condition(survol, alt.value(1), alt.value(0)))
curseur = alt.Chart(large).mark_rule(strokeWidth=16, color="#ffffff").encode(
    x="annee:Q",
    opacity=alt.condition(survol, alt.value(0.08), alt.value(0)),
    tooltip=[alt.Tooltip("annee:Q", title="Année"),
             alt.Tooltip("patrimoine_acheteur:Q", title="Acheter (CHF)", format=",.0f"),
             alt.Tooltip("patrimoine_locataire:Q", title="Louer (CHF)", format=",.0f"),
             alt.Tooltip("ecart:Q", title="Écart (CHF)", format="+,.0f")],
).add_params(survol)
etiquettes = base.transform_filter(alt.datum.annee == horizon).mark_text(
    align="left", dx=8, fontSize=13, fontWeight="bold").encode(text="option:N", color=alt.value(TEXTE))
couches = [courbes, points, curseur, etiquettes]
if eq:
    seuil = pd.DataFrame({"annee": [eq], "txt": [f"Équilibre : année {eq}"]})
    couches.insert(0, alt.Chart(seuil).mark_rule(strokeDash=[5, 5], color=TEXTE2).encode(x="annee:Q"))
    couches.append(alt.Chart(seuil).mark_text(align="left", dx=6, dy=-6, color=TEXTE2, fontSize=12)
                   .encode(x="annee:Q", y=alt.value(12), text="txt:N"))

onglet1, onglet_strat, onglet_dep, onglet2, onglet3, onglet4 = st.tabs(
    ["📈 Patrimoine", "🏦 Stratégies", "💸 Dépenses mensuelles", "📊 Écart par année", "🔀 Scénarios", "📋 Tableau"])

with onglet_strat:
    if not h.emprunt:
        st.info("Vous n'empruntez rien : il n'y a pas de stratégie de remboursement à comparer.")
    else:
        # Les trois stratégies, avec les chiffres de l'utilisateur (la stratégie choisie garde ses réglages)
        a_min, n_min = plan_minimum(h.prix, h.emprunt)
        if strategie == "personnalise":
            a_pers, n_pers = h.amort_annuel, h.duree_amort
        else:   # exemple : on continue d'amortir (au moins 1 % de l'emprunt par an) jusqu'à la fin de la période
            budget_s = budget_remboursement(h.prix, h.emprunt, h.revenu_annuel)
            a_pers = max(a_min, round(0.01 * h.emprunt, -2))
            if budget_s is not None:
                a_pers = max(a_min, min(a_pers, budget_s))
            lo, hi = durees_personnalise(h.prix, h.emprunt, a_pers)
            n_pers = min(max(horizon, lo), hi)
        lo_t, hi_t = durees_integral(h.prix, h.emprunt, h.revenu_annuel)
        if strategie == "integral":
            n_tout, origine_tout = h.duree_amort, "choisie"
        elif ss.get("annees_tout") is not None and lo_t <= ss["annees_tout"] <= hi_t:
            n_tout, origine_tout = ss["annees_tout"], "choisie"     # durée choisie plus tôt dans « Tout rembourser »
        else:
            n_tout, origine_tout = min(max(horizon, lo_t), hi_t), "exemple"
        variantes = [("Minimum de la banque", a_min, n_min), ("Personnalisé", a_pers, n_pers),
                     ("Tout rembourser", h.emprunt / n_tout, n_tout)]
        COUL_STRAT = {"Minimum de la banque": BLEU, "Personnalisé": "#3fae6b", "Tout rembourser": "#a07ce8",
                      "Location": ORANGE}
        res, recap = {}, []
        for nom, a_s, n_s in variantes:
            hv = Hypotheses(**{**h.__dict__, "amort_annuel": a_s, "duree_amort": n_s})
            ll = simuler(hv)
            res[nom] = ll
            ok_s = controle_financement(hv)["ok"]
            e_s = annee_equilibre(ll)
            recap.append({
                "Stratégie": nom + ("" if ok_s else " ⚠"),
                "Remboursement": f"{chf(a_s)} / an pendant {n_s} ans" if a_s > 0 else "aucun",
                "Ensuite : intérêts sur": ("—" if n_s > horizon else
                                           "rien (prêt remboursé)" if hv.dette_gardee <= 0.5 else chf(hv.dette_gardee)),
                f"Dette après {horizon} ans": chf(ll[-1]["dette"]),
                f"Patrimoine après {horizon} ans": chf(ll[-1]["patrimoine_acheteur"]),
                "Écart vs location": f"{'+' if ll[-1]['ecart'] >= 0 else '−'}{chf(abs(ll[-1]['ecart']))}",
                "Acheter gagne après": f"{e_s} ans" if e_s else "jamais",
            })
        ref = res["Minimum de la banque"]
        cles = {"Minimum de la banque": "m", "Personnalisé": "p", "Tout rembourser": "t"}
        large_s = pd.DataFrame({"annee": [l["annee"] for l in ref],
                                **{c: [l["patrimoine_acheteur"] for l in res[n]] for n, c in cles.items()},
                                **{"d" + c: [l["dette"] for l in res[n]] for n, c in cles.items()},
                                "loc": [l["patrimoine_locataire"] for l in ref]})
        # le patrimoine du locataire dépend aussi de la stratégie (il place la différence) : on montre celui du minimum
        pat = pd.DataFrame([{"annee": l["annee"], "option": n, "valeur": l["patrimoine_acheteur"]}
                            for n in cles for l in res[n]]
                           + [{"annee": l["annee"], "option": "Location", "valeur": l["patrimoine_locataire"]}
                              for l in ref])
        echelle_s = alt.Scale(domain=list(COUL_STRAT), range=list(COUL_STRAT.values()))
        survol_s = alt.selection_point(fields=["annee"], nearest=True, on="mouseover", empty=False)

        def graphe_strat(donnees, titre_y, champs_tooltip, avec_location, ligne_ref=None):
            enc = dict(x=alt.X("annee:Q", title="Années", axis=alt.Axis(tickMinStep=1, format="d")),
                       y=alt.Y("valeur:Q", title=titre_y, axis=alt.Axis(format="~s"), scale=alt.Scale(zero=True)),
                       color=alt.Color("option:N", scale=echelle_s,
                                       legend=alt.Legend(title=None, orient="top", direction="horizontal")))
            ach = alt.Chart(donnees).transform_filter(alt.datum.option != "Location")
            couches_s = [ach.mark_line(strokeWidth=2.5).encode(**enc),
                         ach.mark_point(filled=True, size=60, stroke="#2b2e34", strokeWidth=2).encode(
                             **enc, opacity=alt.condition(survol_s, alt.value(1), alt.value(0)))]
            if avec_location:
                couches_s.append(alt.Chart(donnees).transform_filter(alt.datum.option == "Location")
                                 .mark_line(strokeWidth=2, strokeDash=[6, 4]).encode(**enc))
            couches_s.append(alt.Chart(large_s).mark_rule(strokeWidth=16, color="#ffffff").encode(
                x="annee:Q", opacity=alt.condition(survol_s, alt.value(0.08), alt.value(0)),
                tooltip=[alt.Tooltip("annee:Q", title="Année")]
                        + [alt.Tooltip(f"{c}:Q", title=t, format=",.0f") for c, t in champs_tooltip],
            ).add_params(survol_s))
            if ligne_ref is not None:
                couches_s.insert(0, alt.Chart(pd.DataFrame({"valeur": [ligne_ref]}))
                                 .mark_rule(strokeDash=[3, 3], color=TEXTE2).encode(y="valeur:Q"))
            return style(alt.layer(*couches_s).properties(height=360))

        st.markdown("**Votre patrimoine selon la stratégie de remboursement**")
        st.altair_chart(graphe_strat(pat, "Patrimoine net (CHF)",
                                     [("m", "Minimum (CHF)"), ("p", "Personnalisé (CHF)"),
                                      ("t", "Tout rembourser (CHF)"), ("loc", "Location (CHF)")], True),
                        use_container_width=True)
        st.dataframe(pd.DataFrame(recap), hide_index=True, use_container_width=True)
        r_m = res["Minimum de la banque"][-1]["patrimoine_acheteur"]
        r_t = res["Tout rembourser"][-1]["patrimoine_acheteur"]
        plus = "rembourser davantage" if r_t > r_m else "garder la dette (minimum)"
        st.caption(
            f"Avec un taux hypothécaire de {pc(h.taux_hypo)} et un rendement de l'épargne de {pc(h.rendement)}, "
            f"c'est **{plus}** qui laisse le plus de patrimoine : chaque franc remboursé évite des intérêts à "
            f"{pc(h.taux_hypo)}, mais ne rapporte plus {pc(h.rendement)} une fois placé. "
            "La location (pointillés) est celle de la stratégie minimum. "
            + ("Personnalisé : vos réglages de la barre de gauche. " if strategie == "personnalise" else
               "Personnalisé : exemple où l'on continue d'amortir jusqu'à la fin (choisissez « Personnalisé » à gauche pour vos propres réglages). ")
            + (f"Tout rembourser : en {n_tout} ans, la durée que vous avez choisie à gauche"
               + (f" ; la simulation s'arrête après {horizon} ans, avec encore {chf(res['Tout rembourser'][-1]['dette'])} de dette. "
                  if n_tout > horizon else ". ")
               if origine_tout == "choisie" else
               (f"Tout rembourser : exemple en {n_tout} ans, la durée simulée. " if n_tout == horizon else
                f"Tout rembourser : votre revenu ne permet pas de tout rembourser en {horizon} ans (au plus vite en "
                f"{n_tout} ans, charges ≤ 1/3 du revenu) ; la simulation s'arrête après {horizon} ans, avec encore "
                f"{chf(res['Tout rembourser'][-1]['dette'])} de dette. " if n_tout > horizon else
                f"Tout rembourser : exemple en {n_tout} ans (règle des 2/3 en 15 ans). ")
               + "Choisissez « Tout rembourser » à gauche pour fixer votre propre durée. ")
            + ("⚠ = la banque refuserait ce financement (charges trop élevées pour le revenu)."
               if any("⚠" in r["Stratégie"] for r in recap) else ""))

        st.markdown("**La dette selon la stratégie**")
        dettes = pd.DataFrame([{"annee": 0, "option": n, "valeur": h.emprunt} for n in cles]
                              + [{"annee": l["annee"], "option": n, "valeur": l["dette"]} for n in cles for l in res[n]])
        st.altair_chart(graphe_strat(dettes, "Dette hypothécaire (CHF)",
                                     [("dm", "Minimum (CHF)"), ("dp", "Personnalisé (CHF)"),
                                      ("dt", "Tout rembourser (CHF)")], False, ligne_ref=2 / 3 * h.prix),
                        use_container_width=True)
        st.caption(f"Ligne pointillée : 2/3 du prix = {chf(2 / 3 * h.prix)}. La banque exige que la dette "
                   "soit à ce niveau au plus tard après 15 ans ; ensuite, on peut ne payer que les intérêts.")

with onglet1:
    components.html(graphique_anime(df["annee"], df["patrimoine_acheteur"], df["patrimoine_locataire"], eq),
                    height=470)
    st.caption("Ce graphique montre ce que vous possédez (votre patrimoine), pas ce que vous payez : "
               "le loyer et les mensualités sont dans l'onglet « Dépenses mensuelles ». Patrimoine net si vous vendez (ou arrêtez de louer) à la fin de chaque année. "
               "Les courbes se redessinent à chaque simulation ; passez la souris pour voir les montants.")

with onglet_dep:
    dep = pd.DataFrame({"annee": df["annee"], "Acheter": df["cout_acheteur"] / 12, "Louer": df["loyer"] / 12,
                        "interets": df["interets"] / 12, "amortissement": df["amortissement"] / 12,
                        "entretien": df["entretien"] / 12})
    dep["difference"] = dep["Louer"] - dep["Acheter"]
    dep["place"] = dep["difference"].map(lambda v: "l'acheteur" if v > 0 else "le locataire")
    dep_long = dep.melt(id_vars="annee", value_vars=["Acheter", "Louer"], var_name="option", value_name="mensuel")
    survol_dep = alt.selection_point(fields=["annee"], nearest=True, on="mouseover", empty=False)
    base_dep = alt.Chart(dep_long).encode(
        x=alt.X("annee:Q", title="Années", axis=alt.Axis(tickMinStep=1, format="d")),
        y=alt.Y("mensuel:Q", title="Dépense mensuelle (CHF)", axis=alt.Axis(format=",.0f"),
                scale=alt.Scale(zero=True)),
        color=alt.Color("option:N", scale=couleurs, legend=alt.Legend(title=None, orient="top", direction="horizontal")),
    )
    couches_dep = [
        base_dep.mark_line(strokeWidth=2.5),
        base_dep.mark_point(filled=True, size=70, stroke="#2b2e34", strokeWidth=2).encode(
            opacity=alt.condition(survol_dep, alt.value(1), alt.value(0))),
        alt.Chart(dep).mark_rule(strokeWidth=16, color="#ffffff").encode(
            x="annee:Q",
            opacity=alt.condition(survol_dep, alt.value(0.08), alt.value(0)),
            tooltip=[alt.Tooltip("annee:Q", title="Année"),
                     alt.Tooltip("Acheter:Q", title="Acheteur (CHF/mois)", format=",.0f"),
                     alt.Tooltip("interets:Q", title="  dont intérêts", format=",.0f"),
                     alt.Tooltip("amortissement:Q", title="  dont amortissement", format=",.0f"),
                     alt.Tooltip("entretien:Q", title="  dont entretien", format=",.0f"),
                     alt.Tooltip("Louer:Q", title="Locataire (CHF/mois)", format=",.0f"),
                     alt.Tooltip("place:N", title="Place la différence")],
        ).add_params(survol_dep),
    ]
    if 0 < fin_amort < horizon:
        repere = pd.DataFrame({"annee": [fin_amort + 0.5],
                               "txt": [f"Fin de l'amortissement (après l'année {fin_amort})"]})
        couches_dep.insert(0, alt.Chart(repere).mark_rule(strokeDash=[5, 5], color=TEXTE2).encode(x="annee:Q"))
        a_droite = fin_amort + 0.5 < horizon / 2      # étiquette du côté où il y a de la place
        couches_dep.append(alt.Chart(repere).mark_text(align="left" if a_droite else "right", dx=6 if a_droite else -6,
                                                       color=TEXTE2, fontSize=12)
                           .encode(x="annee:Q", y=alt.value(12), text="txt:N"))
    st.altair_chart(style(alt.layer(*couches_dep).properties(height=380)), use_container_width=True)
    if 0 < fin_amort < horizon:
        dette_gardee = lignes[fin_amort]["dette"]
        st.caption(f"Pendant les {fin_amort} premières années, l'acheteur paie intérêts + amortissement + entretien. "
                   + (f"Ensuite (ligne pointillée), il ne paie plus que les intérêts sur {chf(dette_gardee)} et l'entretien. "
                      if dette_gardee > 1 else "Ensuite (ligne pointillée), le prêt est remboursé : il ne paie plus que l'entretien. ")
                   + "Le loyer, lui, continue d'augmenter chaque année. "
                   "Chaque année, celui qui dépense le moins place la différence : c'est ce qui fait évoluer le patrimoine.")
    else:
        st.caption("Acheteur : intérêts + amortissement + entretien. Locataire : loyer, qui augmente chaque année. "
                   "Chaque année, celui qui dépense le moins place la différence : c'est ce qui fait évoluer le patrimoine.")

with onglet2:
    ecart = large.assign(gagnant=lambda d: d["ecart"].map(lambda v: "Acheter" if v >= 0 else "Louer"))
    barres = alt.Chart(ecart).mark_bar(cornerRadiusEnd=4, size=14 if horizon <= 40 else max(4, 560 // horizon)).encode(
        x=alt.X("annee:Q", title="Années", axis=alt.Axis(tickMinStep=1, format="d")),
        y=alt.Y("ecart:Q", title="Avance de l'achat sur la location (CHF)", axis=alt.Axis(format="~s")),
        color=alt.Color("gagnant:N", scale=couleurs, legend=alt.Legend(title="Plus rentable", orient="top", direction="horizontal")),
        tooltip=[alt.Tooltip("annee:Q", title="Année"), alt.Tooltip("gagnant:N", title="Plus rentable"),
                 alt.Tooltip("ecart:Q", title="Écart (CHF)", format="+,.0f")],
    )
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=TEXTE2).encode(y="y:Q")
    st.altair_chart(style(alt.layer(barres, zero).properties(height=380)), use_container_width=True)
    st.caption("Au-dessus de zéro, acheter vous laisse plus de patrimoine ; en dessous, c'est la location.")

with onglet3:
    st.write("Le résultat dépend surtout de l'évolution des prix, des taux et du rendement de l'épargne. "
             "Voici le verdict si une seule hypothèse change.")

    def tableau_scenarios(nom, cle, valeurs, fmt):
        rows = []
        for v in valeurs:
            ll = simuler(Hypotheses(**{**h.__dict__, cle: v / 100}))
            e = annee_equilibre(ll)
            rows.append({nom: fmt.format(v).replace(".", ","),
                         "Achat gagnant dès": f"{e} ans" if e else "jamais",
                         f"Écart à {horizon} ans": chf(ll[-1]["ecart"])})
        return pd.DataFrame(rows)

    def afficher(tab):
        st.dataframe(tab, hide_index=True, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Si les prix de l'immobilier évoluent de…**")
        afficher(tableau_scenarios("Prix / an", "hausse_prix", [-2, -1, 0, 1, 2, 3], "{:+.1f} %"))
    with col_b:
        st.markdown("**Si le taux hypothécaire est de…**")
        afficher(tableau_scenarios("Taux", "taux_hypo", [1.0, 1.5, 2.0, 2.5, 3.0, 4.0], "{:.2f} %"))
    col_c, col_d = st.columns(2)
    with col_c:
        st.markdown("**Si l'épargne rapporte…**")
        afficher(tableau_scenarios("Rendement", "rendement", [0.6, 2.0, 4.0, 6.0], "{:.1f} %"))
    with col_d:
        st.markdown(" ")
        st.caption(f"Par défaut, l'épargne rapporte {pc(h.rendement)} (obligations de la Confédération à 10 ans, "
                   "placement sans risque). Un placement en actions rapporte en moyenne davantage sur le long terme, "
                   "mais avec du risque. Plus l'épargne rapporte, plus le locataire, qui place toute son épargne, "
                   "rattrape l'acheteur.")

with onglet4:
    affiche = df.rename(columns={
        "annee": "Année", "valeur_bien": "Valeur du bien", "dette": "Dette", "interets": "Intérêts",
        "amortissement": "Remboursement", "entretien": "Entretien", "cout_acheteur": "Coût acheteur",
        "loyer": "Loyer annuel", "epargne_acheteur": "Épargne acheteur",
        "gain_immobilier": "Gain immobilier si vente", "ibgi": "Impôt sur le gain (IBGI)",
        "patrimoine_acheteur": "Patrimoine acheteur", "patrimoine_locataire": "Patrimoine locataire",
        "ecart": "Écart",
    })
    st.dataframe(affiche.style.format({c: "{:,.0f}" for c in affiche.columns if c != "Année"}),
                 hide_index=True, use_container_width=True, height=420)
    st.download_button("⬇️ Télécharger le tableau (CSV)", df.to_csv(index=False).encode("utf-8"),
                       "simulation_acheter_louer.csv", "text/csv")


pied_de_page()
