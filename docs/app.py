from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="TikTok Verim Analizi", layout="wide")

KLASOR = Path(__file__).parent if "__file__" in globals() else Path(".")
CSV = KLASOR / "tiktok_temiz.csv"

# ---- Dark Mode (Varsayılan Açık) ----
st.sidebar.header("Panel")
dark_mode = st.sidebar.toggle("Dark Mode", value=True)

if dark_mode:
    bg_ana = "#0E1117"
    bg_kart = "#161B22"
    kenar = "#30363D"
    metin = "#E6EDF3"
    metin_ikincil = "#9BA3B4"
    bar_renk = "#58A6FF"
    vurgu = "#F2CC60"
else:
    bg_ana = "#F6F8FA"
    bg_kart = "#FFFFFF"
    kenar = "#D0D7DE"
    metin = "#1F2328"
    metin_ikincil = "#57606A"
    bar_renk = "#1B4181"
    vurgu = "#B57B00"

st.markdown(
    f"""
    <style>
      .stApp {{
        background-color: {bg_ana};
        color: {metin};
      }}
      [data-testid="stSidebar"] {{
        background-color: {bg_kart};
        border-right: 1px solid {kenar};
      }}
      [data-testid="stMetric"] {{
        background-color: {bg_kart};
        border: 1px solid {kenar};
        padding: 12px 16px;
        border-radius: 10px;
      }}
      .stMarkdown, .stCaption, label, p, h1, h2, h3 {{
        color: {metin} !important;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

def kolon_bul(df, adaylar, varsayilan=None):
    for col in adaylar:
        if col in df.columns:
            return col
    return varsayilan

@st.cache_data
def veri_yukle():
    df = pd.read_csv(CSV)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    tarih_col = kolon_bul(df, ["create_time", "created_at", "date", "tarih", "ay"])
    izlenme_col = kolon_bul(df, ["views", "play_count", "view_count", "izlenme"])
    sure_col = kolon_bul(df, ["duration", "video_duration", "sure"])
    baslik_col = kolon_bul(df, ["desc", "description", "title", "video_title", "name", "video_name"])

    if izlenme_col is None:
        raise ValueError(f"İzlenme sütunu bulunamadı. Sütunlar: {list(df.columns)}")

    df["_izlenme"] = pd.to_numeric(df[izlenme_col], errors="coerce").fillna(0)

    if sure_col is not None:
        sure = pd.to_numeric(df[sure_col], errors="coerce")
        df["_sure"] = sure
        df["_verim"] = df["_izlenme"] / sure.where(sure > 0)
    else:
        df["_sure"] = 1
        df["_verim"] = df["_izlenme"]

    if baslik_col is not None:
        df["_video_adi"] = (
            df[baslik_col]
            .fillna("")
            .astype(str)
            .str.strip()
        )
        eksik = df["_video_adi"] == ""
        id_col = kolon_bul(df, ["video_id", "id"])
        if id_col is not None:
            df.loc[eksik, "_video_adi"] = "Video #" + df.loc[eksik, id_col].astype(str)
        else:
            df.loc[eksik, "_video_adi"] = "İsimsiz Video"
    else:
        df["_video_adi"] = [f"Video #{i+1}" for i in range(len(df))]

    if tarih_col is not None:
        if tarih_col == "ay":
            df["_ay"] = df["ay"].astype(str)
        else:
            dt = pd.to_datetime(df[tarih_col], errors="coerce", unit="s")
            if dt.isna().mean() > 0.8:
                dt = pd.to_datetime(df[tarih_col], errors="coerce")
            df["_ay"] = dt.dt.to_period("M").astype(str)
    else:
        df["_ay"] = "Tüm Veri"

    df = df[df["_ay"] != "NaT"].dropna(subset=["_verim"])
    return df, sure_col is not None

tum, sure_var = veri_yukle()
aylar = sorted(tum["_ay"].unique())

# Tüm aylar + "Tüm Aylar" seçeneği (11 ve 12. aylardan fazlası varsa otomatik listelenir)
ay_secenekleri = ["Tüm Aylar"] + aylar
varsayilan_idx = len(ay_secenekleri) - 1 if len(ay_secenekleri) > 1 else 0

secili_ay = st.sidebar.selectbox("Ay seç", ay_secenekleri, index=varsayilan_idx)
top_n = st.sidebar.selectbox("Kaç video?", [3, 5, 10, 50], index=2)
siralama = st.sidebar.radio("Sıralama ölçütü", ["Verim (İzlenme/sn)", "İzlenme Sayısı"])

st.title("TikTok Verim & İzlenme Analizi")
st.caption(f"Bulunan aylar: {', '.join(aylar)}")

if secili_ay == "Tüm Aylar":
    alt = tum.copy()
else:
    alt = tum[tum["_ay"] == secili_ay].copy()

if siralama == "İzlenme Sayısı":
    df = alt.sort_values("_izlenme", ascending=False).head(top_n).reset_index(drop=True)
    y_col = "_izlenme"
    y_etiket = "İzlenme Sayısı"
else:
    df = alt.sort_values("_verim", ascending=False).head(top_n).reset_index(drop=True)
    y_col = "_verim"
    y_etiket = "Verim (İzlenme / sn)" if sure_var else "Verim (İzlenme)"

if df.empty:
    st.warning("Bu ay için gösterilecek kayıt bulunamadı.")
    st.stop()

# ---- Özet kartları ----
k1, k2, k3, k4 = st.columns(4)
k1.metric("Gösterilen Video", len(df))
k2.metric("En Yüksek İzlenme", f"{int(df['_izlenme'].max()):,}".replace(",", "."))
k3.metric("Toplam İzlenme (Seçili)", f"{int(df['_izlenme'].sum()):,}".replace(",", "."))
k4.metric("En Yüksek Verim", f"{df['_verim'].max():.1f}")

# ---- Sütun Grafiği (Video adı + izlenme etiketi) ----
fig, ax = plt.subplots(figsize=(11, 5.2))
fig.patch.set_facecolor(bg_ana)
ax.set_facecolor(bg_kart)

x = list(range(len(df)))
degerler = df[y_col].tolist()
cubuklar = ax.bar(x, degerler, color=bar_renk, edgecolor=vurgu, linewidth=0.6)

kisa_isimler = [
    (ad[:24] + "…") if len(ad) > 25 else ad
    for ad in df["_video_adi"].tolist()
]
ax.set_xticks(x)
ax.set_xticklabels(kisa_isimler, rotation=35, ha="right", color=metin, fontsize=9)
ax.tick_params(axis="y", colors=metin_ikincil)
ax.set_ylabel(y_etiket, color=metin)
ax.set_title(f"{secili_ay} — En İyi {len(df)} Video", color=metin, pad=12)
ax.grid(axis="y", color=kenar, linestyle="--", alpha=0.5)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
for spine in ["bottom", "left"]:
    ax.spines[spine].set_color(kenar)

# Çubukların üstüne izlenme sayısını yaz (çok kalabalık olmasın diye <= 20'de)
if len(df) <= 20:
    for rect, (_, row) in zip(cubuklar, df.iterrows()):
        iz = int(row["_izlenme"])
        y_pos = rect.get_height()
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            y_pos,
            f"{iz:,}".replace(",", "."),
            ha="center",
            va="bottom",
            color=vurgu,
            fontsize=8,
            rotation=0,
        )

fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

# ---- Detay Tablosu ----
goster_cols = ["_ay", "_video_adi", "_izlenme", "_verim"]
if sure_var:
    goster_cols.append("_sure")

tablo = df[goster_cols].rename(
    columns={
        "_ay": "Ay",
        "_video_adi": "Video Adı",
        "_izlenme": "İzlenme",
        "_verim": "Verim",
        "_sure": "Süre (sn)",
    }
)
st.dataframe(tablo, use_container_width=True)
