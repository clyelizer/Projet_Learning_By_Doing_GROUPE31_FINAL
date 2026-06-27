#!/usr/bin/env python3
"""
Exploratory Data Analysis (EDA) — AgroScan ML Pipeline
======================================================
Analyse complète des bases de données agricoles pour préparer
les étapes de modélisation (pré-traitement, sélection de features,
détection d'anomalies).

Bases couvertes
---------------
1. soil_data_NPK_EC_pH_COMPLET.csv   — Échantillons sol (coords GPS, NPK, EC, pH)
2. Base_Cultures_Filtree.csv          — Cultures par pays (NPK sol, engrais, pH, T°)
3. base_reference_agricole.json       — Référentiel 41 cultures (seuils FAO/ECOCROP)

Sorties
-------
- Rapport Markdown        : reports/eda_report.md
- Figures (PNG)           : 04_figures/eda_<dataset>/...
- Statistiques JSON       : reports/eda_stats_<dataset>.json

Usage
-----
    python eda_agricole.py

Auteur : Kilo (AgroScan)
Date   : 2026-06-26
"""

import json
import logging
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "01_databases"
FIG_DIR = BASE_DIR / "04_figures"
REPORT_DIR = BASE_DIR / "reports"

SOIL_CSV = DATA_DIR / "soil_data_NPK_EC_pH_COMPLET.csv"
CROPS_CSV = DATA_DIR / "Base_Cultures_Filtree.csv"
REF_JSON = DATA_DIR / "base_reference_agricole.json"

SEED = 42
np.random.seed(SEED)

plt.style.use("seaborn-v0_8-whitegrid")
sns.set_palette("husl")

IQR_K = 1.5
FIG_DPI = 300
DIST_MAX_COLS = 4
DIST_FIG_COLS = 4
DIST_FIG_ROWS = 3
CATEGORICAL_MAX_COLS = 4
NPK_FIG_SIZE = (8, 5)
RADAR_FIG_SIZE = (6, 6)
GEO_FIG_SIZE = (7, 6)
COUNTRY_FIG_WIDTH = 10
MISSING_FIG_WIDTH = 8
MISSING_ROW_HEIGHT = 0.4

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_FMT = "%(asctime)s | %(levelname)-8s | %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FMT, datefmt="%H:%M:%S")
log = logging.getLogger("eda_agricole")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ensure_dirs() -> None:
    for d in [FIG_DIR, REPORT_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def _save_fig(name: str, folder: str, tight: bool = True) -> Path:
    out = FIG_DIR / folder / name
    out.parent.mkdir(parents=True, exist_ok=True)
    if tight:
        plt.tight_layout()
    plt.savefig(out, dpi=FIG_DPI, bbox_inches="tight")
    plt.close()
    log.info("Figure sauvegardée : %s", out)
    return out


def _detect_outliers_iqr(series: pd.Series, k: float = IQR_K) -> pd.Series:
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower = q1 - k * iqr
    upper = q3 + k * iqr
    return (series < lower) | (series > upper)


# ---------------------------------------------------------------------------
# Data loading helpers
# ---------------------------------------------------------------------------
def load_soil_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["start_date", "end_date"], dayfirst=True)
    log.info("soil_data : %d lignes, %d colonnes", len(df), len(df.columns))
    return df


def load_crops_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    log.info("Base_Cultures_Filtree : %d lignes, %d colonnes", len(df), len(df.columns))
    return df


def load_ref_json(path: Path) -> Tuple[pd.DataFrame, dict]:
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    meta = payload.get("metadata", {})
    cultures = payload.get("cultures", [])

    records = []
    for item in cultures:
        rec = {
            "culture": item.get("culture"),
            "nom_scientifique": item.get("nom_scientifique"),
            "zone": item.get("zone"),
        }
        sol = item.get("sol", {})
        for key in ["pH", "temperature", "precipitation", "N", "P2O5", "K2O", "humidite"]:
            sub = sol.get(key, {})
            rec[f"{key}_min"] = sub.get("min")
            rec[f"{key}_max"] = sub.get("max")
            rec[f"{key}_optimal"] = sub.get("optimal")
        records.append(rec)

    df = pd.DataFrame(records)
    log.info("base_reference_agricole : %d cultures", len(df))
    return df, meta


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@dataclass
class DatasetProfile:
    name: str
    df: pd.DataFrame
    n_rows: int
    n_cols: int
    dtypes: Dict[str, str]
    missing_counts: Dict[str, int]
    missing_pct: Dict[str, float]
    duplicate_rows: int
    memory_mb: float

    @property
    def shape(self) -> str:
        return f"{self.n_rows:,} × {self.n_cols}"


def profile_dataset(name: str, df: pd.DataFrame) -> DatasetProfile:
    n_rows, n_cols = df.shape
    dtypes = {c: str(dt) for c, dt in df.dtypes.items()}
    missing_counts = df.isnull().sum().to_dict()
    missing_pct = {c: round(v / max(1, n_rows) * 100, 2) for c, v in missing_counts.items()}
    dupes = df.duplicated().sum()
    mem = df.memory_usage(deep=True).sum() / (1024 ** 2)
    log.info("Profil %s : %s | doublons=%d | mem=%.2f MB", name, f"{n_rows:,}x{n_cols}", dupes, mem)
    return DatasetProfile(
        name=name, df=df, n_rows=n_rows, n_cols=n_cols, dtypes=dtypes,
        missing_counts=missing_counts, missing_pct=missing_pct,
        duplicate_rows=dupes, memory_mb=mem
    )


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------
def descriptive_stats(df: pd.DataFrame, numeric_only: bool = True) -> pd.DataFrame:
    desc = df.describe(include=None if numeric_only else "all").T
    if numeric_only:
        desc["skew"] = df.skew(numeric_only=True)
        desc["kurtosis"] = df.kurtosis(numeric_only=True)
    return desc


def outlier_summary(df: pd.DataFrame) -> pd.DataFrame:
    num = df.select_dtypes(include=[np.number])
    out = {}
    for col in num.columns:
        mask = _detect_outliers_iqr(num[col])
        out[col] = {
            "count": int(mask.sum()),
            "pct": round(mask.sum() / max(1, len(num)) * 100, 2),
            "lower": float(num[col].quantile(0.25) - 1.5 * (num[col].quantile(0.75) - num[col].quantile(0.25))),
            "upper": float(num[col].quantile(0.75) + 1.5 * (num[col].quantile(0.75) - num[col].quantile(0.25))),
        }
    return pd.DataFrame(out).T


# ---------------------------------------------------------------------------
# Plotting utilities
# ---------------------------------------------------------------------------
def plot_missing(df: pd.DataFrame, name: str) -> None:
    missing = df.isnull().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if missing.empty:
        log.info("Aucune valeur manquante pour %s", name)
        return
    fig, ax = plt.subplots(figsize=(MISSING_FIG_WIDTH, max(3, len(missing) * MISSING_ROW_HEIGHT)))
    sns.barplot(x=missing.values, y=missing.index, ax=ax, color="steelblue")
    ax.set_title(f"Valeurs manquantes — {name}")
    ax.set_xlabel("Nombre de valeurs manquantes")
    _save_fig("missing_values.png", name)


def plot_distributions(df: pd.DataFrame, name: str) -> None:
    num = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num:
        return
    n = len(num)
    cols = min(DIST_MAX_COLS, n)
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * DIST_FIG_COLS, rows * DIST_FIG_ROWS))
    if rows == 1 and cols == 1:
        axes = np.array([[axes]])
    elif rows == 1 or cols == 1:
        axes = axes.reshape(rows, cols)
    axes = axes.flatten()
    for idx, col in enumerate(num):
        ax = axes[idx]
        data = df[col].dropna()
        sns.histplot(data, kde=True, ax=ax, bins="auto", color="steelblue")
        ax.set_title(col, fontsize=9)
        ax.tick_params(labelsize=7)
    for idx in range(len(num), len(axes)):
        axes[idx].set_visible(False)
    fig.suptitle(f"Distributions numériques — {name}", y=1.02, fontsize=12)
    _save_fig("distributions.png", name)


def plot_boxplots(df: pd.DataFrame, name: str) -> None:
    num = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num:
        return
    n = len(num)
    cols = min(DIST_MAX_COLS, n)
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * DIST_FIG_COLS, rows * DIST_FIG_ROWS))
    if rows == 1 and cols == 1:
        axes = np.array([[axes]])
    elif rows == 1 or cols == 1:
        axes = axes.reshape(rows, cols)
    axes = axes.flatten()
    for idx, col in enumerate(num):
        ax = axes[idx]
        data = df[col].dropna()
        ax.boxplot(data, orientation="vertical", patch_artist=True,
                   boxprops=dict(facecolor="lightblue", color="navy"),
                   medianprops=dict(color="red"))
        ax.set_title(col, fontsize=9)
        ax.tick_params(labelsize=7)
    for idx in range(len(num), len(axes)):
        axes[idx].set_visible(False)
    fig.suptitle(f"Boxplots (outliers IQR) — {name}", y=1.02, fontsize=12)
    _save_fig("boxplots_outliers.png", name)


def plot_correlation(df: pd.DataFrame, name: str) -> Optional[Path]:
    num = df.select_dtypes(include=[np.number])
    if num.shape[1] < 2:
        log.info("Corrélation impossible (<2 variables numériques) pour %s", name)
        return None
    corr = num.corr()
    fig, ax = plt.subplots(figsize=(min(12, max(6, num.shape[1])), min(10, max(5, num.shape[1] - 1))))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0,
                square=True, linewidths=0.5, ax=ax, cbar_kws={"shrink": 0.8})
    ax.set_title(f"Matrice de corrélation — {name}")
    return _save_fig("correlation_matrix.png", name)


def plot_categorical_counts(df: pd.DataFrame, name: str) -> None:
    cats = df.select_dtypes(include=["object", "category", "string"]).columns.tolist()
    if not cats:
        return
    cats = cats[:CATEGORICAL_MAX_COLS]
    fig, axes = plt.subplots(1, len(cats), figsize=(min(16, len(cats) * 4), 4))
    if len(cats) == 1:
        axes = [axes]
    for ax, col in zip(axes, cats):
        vc = df[col].value_counts().head(15)
        sns.barplot(x=vc.values, y=vc.index, ax=ax, hue=vc.index, legend=False)
        ax.set_title(col, fontsize=9)
        ax.set_xlabel("Count")
    fig.suptitle(f"Variables catégorielles — {name}", y=1.02)
    _save_fig("categorical_counts.png", name)


# ---------------------------------------------------------------------------
# Specialised: soil_data
# ---------------------------------------------------------------------------
def plot_soil_geographic(df: pd.DataFrame) -> None:
    if "longitude" not in df.columns or "latitude" not in df.columns:
        return
    fig, ax = plt.subplots(figsize=GEO_FIG_SIZE)
    sc = ax.scatter(df["longitude"], df["latitude"], c=df["ph"], cmap="RdYlGn", s=8, alpha=0.7)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Carte des échantillons (coloré par pH)")
    plt.colorbar(sc, ax=ax, label="pH")
    _save_fig("geo_scatter.png", "soil_data")


def plot_npk_radar(df: pd.DataFrame) -> None:
    num = df.select_dtypes(include=[np.number])
    for col in ["nitrogen_total", "phosphorus_extractable", "potassium_extractable"]:
        if col not in num.columns:
            return
    means = num[["nitrogen_total", "phosphorus_extractable", "potassium_extractable"]].mean()
    labels = ["N total", "P extractable", "K extractable"]
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    values = means.values.tolist()
    values += values[:1]
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=RADAR_FIG_SIZE, subplot_kw=dict(polar=True))
    ax.plot(angles, values, "o-", linewidth=2, color="steelblue")
    ax.fill(angles, values, alpha=0.25, color="steelblue")
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_title("Moyennes NPK — soil_data", y=1.08)
    _save_fig("npk_radar.png", "soil_data")


# ---------------------------------------------------------------------------
# Specialised: Base_Cultures_Filtree
# ---------------------------------------------------------------------------
def plot_crops_by_country(df: pd.DataFrame) -> None:
    if "Pays" not in df.columns:
        return
    fig, ax = plt.subplots(figsize=(COUNTRY_FIG_WIDTH, max(4, df["Pays"].nunique() * 0.35)))
    vc = df["Pays"].value_counts()
    sns.barplot(x=vc.values, y=vc.index, ax=ax, hue=vc.index, legend=False)
    ax.set_xlabel("Nombre de cultures")
    ax.set_title("Répartition des cultures par pays")
    _save_fig("crops_by_country.png", "Base_Cultures_Filtree")


def plot_npk_engrais_comparison(df: pd.DataFrame) -> None:
    for col in ["N_sol_g_kg", "P_sol_mg_kg", "K_sol_mg_kg"]:
        if col not in df.columns:
            return
    sub = df[["N_sol_g_kg", "P_sol_mg_kg", "K_sol_mg_kg"]].copy()
    sub.columns = ["N (g/kg)", "P (mg/kg)", "K (mg/kg)"]
    fig, ax = plt.subplots(figsize=NPK_FIG_SIZE)
    sns.boxplot(data=sub, ax=ax, palette="Set2")
    ax.set_title("Distribution NPK sol — Base_Cultures_Filtree")
    ax.set_ylabel("Valeur")
    _save_fig("npk_boxplot.png", "Base_Cultures_Filtree")


def plot_crops_ph_temp_scatter(df: pd.DataFrame) -> None:
    if "pH" not in df.columns or "Temperature_C" not in df.columns:
        return
    fig, ax = plt.subplots(figsize=NPK_FIG_SIZE)
    sc = ax.scatter(df["pH"], df["Temperature_C"], c=df["K_sol_mg_kg"],
                    cmap="viridis", s=30, alpha=0.7, edgecolors="k", linewidth=0.3)
    ax.set_xlabel("pH sol")
    ax.set_ylabel("Température (°C)")
    ax.set_title("pH vs Température (coloré par K sol)")
    plt.colorbar(sc, ax=ax, label="K (mg/kg)")
    _save_fig("ph_temp_k_scatter.png", "Base_Cultures_Filtree")


# ---------------------------------------------------------------------------
# Specialised: base_reference_agricole (JSON)
# ---------------------------------------------------------------------------
def plot_ref_ph_ranges(df: pd.DataFrame) -> None:
    if "pH_optimal" not in df.columns:
        return
    fig, ax = plt.subplots(figsize=(COUNTRY_FIG_WIDTH, max(4, min(12, len(df) * 0.25))))
    y = np.arange(len(df))
    ax.barh(y, df["pH_max"] - df["pH_min"], left=df["pH_min"], color="lightgreen", edgecolor="black", linewidth=0.3)
    ax.scatter(df["pH_optimal"], y, color="red", s=20, zorder=5, label="Optimal")
    ax.set_yticks(y)
    ax.set_yticklabels(df["culture"], fontsize=7)
    ax.set_xlabel("pH")
    ax.set_title("Plages de pH optimal par culture (base référence)")
    ax.legend()
    _save_fig("ph_ranges.png", "base_reference_agricole")


def plot_ref_npk_ranges(df: pd.DataFrame) -> None:
    for prefix in ["N", "P2O5", "K2O"]:
        cols = [f"{prefix}_min", f"{prefix}_max", f"{prefix}_optimal"]
        if not all(c in df.columns for c in cols):
            continue
        sub = df[cols].copy()
        sub.columns = ["min", "max", "optimal"]
        sub["culture"] = df["culture"].values
        fig, ax = plt.subplots(figsize=(COUNTRY_FIG_WIDTH, max(4, min(12, len(df) * 0.25))))
        y = np.arange(len(sub))
        ax.barh(y, sub["max"] - sub["min"], left=sub["min"], color="lightblue", edgecolor="black", linewidth=0.3)
        ax.scatter(sub["optimal"], y, color="red", s=20, zorder=5, label="Optimal")
        ax.set_yticks(y)
        ax.set_yticklabels(sub["culture"], fontsize=7)
        ax.set_xlabel(f"{prefix} (kg/ha)")
        ax.set_title(f"Plages {prefix} recommandées par culture")
        ax.legend()
        _save_fig(f"{prefix.lower()}_ranges.png", "base_reference_agricole")


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def build_markdown_report(profiles: Dict[str, DatasetProfile],
                          stats: Dict[str, pd.DataFrame],
                          outliers: Dict[str, pd.DataFrame]) -> Path:
    today = date.today().isoformat()
    lines = ["# Rapport EDA — AgroScan ML Pipeline", ""]
    lines.append(f"**Date** : {today}  ")
    lines.append(f"**Bases analysées** : {len(profiles)}  ")
    lines.append("")

    for name, prof in profiles.items():
        lines.append(f"## Dataset : {name}")
        lines.append("")
        lines.append("| Attribut | Valeur |")
        lines.append("|---|---|")
        lines.append(f"| Dimensions | {prof.shape} |")
        lines.append(f"| Doublons | {prof.duplicate_rows:,} |")
        lines.append(f"| Mémoire | {prof.memory_mb:.2f} MB |")
        lines.append("")
        lines.append("### Schéma")
        lines.append("")
        lines.append("| Colonne | Type Python | Manquantes (%) |")
        lines.append("|---|---|---|")
        for col, dt in prof.dtypes.items():
            pct = prof.missing_pct.get(col, 0.0)
            miss = prof.missing_counts.get(col, 0)
            lines.append(f"| {col} | {dt} | {pct}% ({miss}) |")
        lines.append("")
        if name in stats and stats[name] is not None:
            lines.append("### Statistiques descriptives")
            lines.append("")
            lines.append(stats[name].round(3).to_markdown())
            lines.append("")
        if name in outliers and outliers[name] is not None and not outliers[name].empty:
            lines.append("### Outliers (méthode IQR × 1.5)")
            lines.append("")
            lines.append(outliers[name].round(2).to_markdown())
            lines.append("")
        lines.append("---")
        lines.append("")

    report = "\n".join(lines)
    out = REPORT_DIR / "eda_report.md"
    out.write_text(report, encoding="utf-8")
    log.info("Rapport Markdown sauvegardé : %s", out)
    return out


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------
def run() -> int:
    _ensure_dirs()
    log.info("=" * 60)
    log.info("Démarrage de l'EDA AgroScan")
    log.info("=" * 60)

    # ------------------------------------------------------------------ Load
    try:
        df_soil = load_soil_csv(SOIL_CSV)
    except Exception as exc:
        log.error("Impossible de charger %s : %s", SOIL_CSV, exc)
        return 1

    try:
        df_crops = load_crops_csv(CROPS_CSV)
    except Exception as exc:
        log.error("Impossible de charger %s : %s", CROPS_CSV, exc)
        return 1

    try:
        df_ref, _ = load_ref_json(REF_JSON)
    except Exception as exc:
        log.error("Impossible de charger %s : %s", REF_JSON, exc)
        return 1

    datasets = {
        "soil_data": df_soil,
        "Base_Cultures_Filtree": df_crops,
        "base_reference_agricole": df_ref,
    }

    # ----------------------------------------------------------------- Profiles
    profiles = {}
    for name, df in datasets.items():
        profiles[name] = profile_dataset(name, df)

    # ----------------------------------------------------------------- Stats
    stats = {}
    for name, df in datasets.items():
        try:
            stats[name] = descriptive_stats(df)
        except Exception as exc:
            log.warning("Stats indisponibles pour %s : %s", name, exc)
            stats[name] = None

    # ----------------------------------------------------------------- Outliers
    outliers = {}
    for name, df in datasets.items():
        try:
            out = outlier_summary(df)
            if not out.empty:
                outliers[name] = out
            else:
                outliers[name] = None
                log.info("Aucun outlier détecté par IQR pour %s", name)
        except Exception as exc:
            log.warning("Outliers indisponibles pour %s : %s", name, exc)
            outliers[name] = None

    # ----------------------------------------------------------------- Plots — soil_data
    log.info("Génération des figures : soil_data")
    plot_missing(df_soil, "soil_data")
    plot_distributions(df_soil, "soil_data")
    plot_boxplots(df_soil, "soil_data")
    plot_correlation(df_soil, "soil_data")
    plot_soil_geographic(df_soil)
    plot_npk_radar(df_soil)

    # ----------------------------------------------------------------- Plots — Base_Cultures_Filtree
    log.info("Génération des figures : Base_Cultures_Filtree")
    plot_missing(df_crops, "Base_Cultures_Filtree")
    plot_distributions(df_crops, "Base_Cultures_Filtree")
    plot_boxplots(df_crops, "Base_Cultures_Filtree")
    plot_correlation(df_crops, "Base_Cultures_Filtree")
    plot_categorical_counts(df_crops, "Base_Cultures_Filtree")
    plot_crops_by_country(df_crops)
    plot_npk_engrais_comparison(df_crops)
    plot_crops_ph_temp_scatter(df_crops)

    # ----------------------------------------------------------------- Plots — base_reference_agricole
    log.info("Génération des figures : base_reference_agricole")
    plot_missing(df_ref, "base_reference_agricole")
    plot_distributions(df_ref, "base_reference_agricole")
    plot_boxplots(df_ref, "base_reference_agricole")
    plot_correlation(df_ref, "base_reference_agricole")
    plot_ref_ph_ranges(df_ref)
    plot_ref_npk_ranges(df_ref)

    # ----------------------------------------------------------------- Report
    build_markdown_report(profiles, stats, outliers)

    log.info("=" * 60)
    log.info("EDA terminée avec succès")
    log.info("Figures : %s", FIG_DIR)
    log.info("Rapport  : %s", REPORT_DIR / "eda_report.md")
    log.info("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(run())
