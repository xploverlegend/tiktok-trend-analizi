"""TikTok analiz grafikleri."""
from pathlib import Path
import matplotlib.pyplot as plt

ANA_RENK, VURGU = "#1B4181", "#FFB800"


def ozet_metrikler(df, izlenme_col="views", begeni_col="likes"):
    out = {"toplam_video": len(df)}
    if izlenme_col in df.columns:
        out["toplam_izlenme"] = float(df[izlenme_col].fillna(0).sum())
        out["ort_izlenme"] = float(df[izlenme_col].mean())
    if begeni_col in df.columns:
        out["ort_begeni"] = float(df[begeni_col].mean())
    return out


def grafik_dagilim_kaydet(df, kolon, cikti_yolu, baslik):
    seri = df[kolon].dropna()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(seri, bins=25, color=ANA_RENK, edgecolor="white")
    ax.set_yscale("log")
    ax.set_title(baslik)
    ax.set_xlabel(kolon)
    ax.set_ylabel("Video sayısı (log)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    Path(cikti_yolu).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(cikti_yolu, dpi=150)
    plt.close(fig)
