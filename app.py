
import streamlit as st
from supabase import create_client
import pandas as pd

# 1. VERİTABANI BAĞLANTISI
SUPABASE_URL = "https://cusmeyxftvhqhampkseq.supabase.co"
SUPABASE_KEY = "sb_publishable_V_kHTspVDfmo-dCemWERkg_tM5hlexu"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Depo Stok Takip", layout="wide")
st.title("📦 Depo Hızlı Giriş / Çıkış Paneli")

sol_panel, sag_panel = st.columns([1, 2])

with sol_panel:
    st.subheader("🔄 Stok Hareketi Gir")
    
    with st.form("hareket_formu", clear_on_submit=True):
        barkod = st.text_input("Barkod Okut / Yaz")
        islem_tipi = st.radio("İşlem Tipi", ["GIRIS", "CIKIS"], horizontal=True)
        miktar = st.number_input("Miktar", min_value=0.1, step=1.0, value=1.0)
        aciklama = st.text_input("Açıklama / İrsaliye No")
        
        kaydet_butonu = st.form_submit_button("Kaydet", use_container_width=True)
        
        if kaydet_butonu:
            if barkod.strip() == "":
                st.error("⚠️ Lütfen barkod okutun veya yazın.")
            else:
                try:
                    supabase.table("stok_hareketleri").insert({
                        "barkod": barkod.strip(),
                        "islem_tipi": islem_tipi,
                        "miktar": miktar,
                        "aciklama": aciklama
                    }).execute()
                    
                    st.success(f"✅ {barkod} barkoduna {miktar} {islem_tipi} işlendi!")
                except Exception as hata:
                    st.error(f"❌ Kayıt başarısız! Barkod tanımlı olmayabilir. (Detay: {hata})")

with sag_panel:
    st.subheader("📊 Anlık Stok Durumu")
    
    veri = supabase.table("anlik_stok_durumu").select("*").execute()
    tablo = pd.DataFrame(veri.data)
    
    if not tablo.empty:
        st.dataframe(tablo, use_container_width=True, hide_index=True)
    else:
        st.info("Henüz sistemde ürün bulunmuyor.")