import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

st.set_page_config(page_title="TikTok Analiz Paneli", layout="wide")

@st.cache_data
def veri_yukle():
    df = pd.read_parquet("/content/veri/tiktok_trending_videos_2026.parquet")
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    if "snapshot_at" in df.columns:
        df["snapshot_at"] = pd.to_datetime(df["snapshot_at"], errors="coerce")
        df["yil_ay"] = df["snapshot_at"].dt.to_period("M")

    izlenme_sutunu = None
    for col in ["play_count", "views", "view_count"]:
        if col in df.columns:
            izlenme_sutunu = col
            break
    if izlenme_sutunu:
        df["izlenme"] = pd.to_numeric(df[izlenme_sutunu], errors="coerce").fillna(0)
    else:
        df["izlenme"] = 0

    yazar_sutunu = "author_username" if "author_username" in df.columns else ("author" if "author" in df.columns else "video_id")
    df["kullanici"] = df[yazar_sutunu].fillna("Bilinmeyen Kullanıcı")

    return df

try:
    df = veri_yukle()

    st.title("📈 TikTok En Çok İzlenenler Analiz Paneli")
    st.markdown("Sol taraftaki paneli kullanarak verileri filtreleyebilir ve özelleştirebilirsiniz.")

    st.sidebar.header("⚙️ Kontrol Paneli")

    mevcut_aylar = sorted(df["yil_ay"].dropna().unique().astype(str))
    secilen_ay = st.sidebar.selectbox("📅 Bir Ay Seçin", options=["Tümü"] + mevcut_aylar)

    limit_secenekleri = [3, 5, 10, 20, 50]
    limit = st.sidebar.selectbox("📊 Gösterilecek Video Sayısı (Top N)", options=limit_secenekleri, index=2)

    filtreli_df = df.copy()
    if secilen_ay != "Tümü":
        filtreli_df = filtreli_df[filtreli_df["yil_ay"].astype(str) == secilen_ay]

    top_vids = filtreli_df.nlargest(limit, "izlenme")

    st.subheader(f"🔥 En Çok İzlenen İlk {limit} Video ({secilen_ay})")

    if not top_vids.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.barplot(
            data=top_vids,
            x="izlenme",
            y="kullanici",
            hue="kullanici",
            palette="magma",
            legend=False,
            ax=ax
        )
        ax.set_title(f"{secilen_ay} Ayı En Çok İzlenen Videolar")
        ax.set_xlabel("İzlenme Sayısı")
        ax.set_ylabel("Kullanıcı")
        plt.tight_layout()

        st.pyplot(fig)
        st.subheader("📋 Detaylı Video Listesi")
        st.dataframe(top_vids[["rank", "kullanici", "izlenme", "snapshot_at"]])
    else:
        st.warning("Seçilen kriterlere uygun veri bulunamadı.")

except Exception as e:
    st.error(f"Veri yüklenirken veya işlenirken bir hata oluştu: {e}")
