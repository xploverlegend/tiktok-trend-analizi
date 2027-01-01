"""TikTok trending videolar veri setini yükler, temizler ve özetler."""
from pathlib import Path
import numpy as np
import pandas as pd


def veri_yukle(csv_yolu):
    yol = Path(csv_yolu)
    if not yol.exists():
        raise FileNotFoundError(f"Veri dosyası bulunamadı: {yol}")
    return pd.read_csv(yol)


def temizle(ham: pd.DataFrame) -> pd.DataFrame:
    df = ham.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Sık görülen metrik sütunlarını sayısala çevir (varsa)
    sayisal_adaylar = [
        "views", "play_count", "digg_count", "likes",
        "comment_count", "comments", "share_count", "shares",
        "duration", "video_duration"
    ]
    for col in sayisal_adaylar:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Tekrarlanan kayıtları kaldır
    df = df.drop_duplicates().reset_index(drop=True)

    # Etkileşim oranı örneği (sütun adlarını kendi CSV'ne göre uyarla)
    if {"likes", "views"}.issubset(df.columns):
        df["etkilesim_orani"] = np.where(
            df["views"] > 0,
            (df["likes"] / df["views"]) * 100,
            np.nan,
        )
    return df
