import streamlit as st
from supabase import create_client
import pandas as pd

# 1. VERİTABANI BAĞLANTISI
SUPABASE_URL = "https://cusmeyxftvhqhampkseq.supabase.co"
SUPABASE_KEY = "sb_publishable_V_kHTspVDfmo-dCemWERkg_tM5hlexu"
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Gaziburma Ünal - Depo Stok", layout="wide")
st.title("📦 Gaziburma Ünal — Depo Stok Takip")

tab1, tab2 = st.tabs(["📦 Stok Giriş / Çıkış & Durum", "➕ Yeni Ürün Tanımla"])

# Ürün listesini çek
urunler_res = supabase.table("urunler").select("*").order("urun_adi").execute()
urunler_listesi = urunler_res.data if urunler_res.data else []

# --- SEKME 1: STOK HAREKETİ VE ANLIK DURUM ---
with tab1:
    sol_panel, sag_panel = st.columns([1, 2])

    with sol_panel:
        st.subheader("🔄 Stok Hareketi Gir")
        
        if urunler_listesi:
            secenekler = {
                f"{u['urun_adi']} ({u.get('tedarikci') or 'Genel'}) [{u['barkod']}]": u["barkod"]
                for u in urunler_listesi
            }
            
            with st.form("hareket_formu", clear_on_submit=True):
                secilen_etiket = st.selectbox(
                    "Ürün Seç (Yazarak Arayabilirsiniz)",
                    options=list(secenekler.keys())
                )
                islem_tipi = st.radio("İşlem Tipi", ["GIRIS", "CIKIS"], horizontal=True)
                miktar = st.number_input("Miktar", min_value=0.1, step=1.0, value=1.0)
                aciklama = st.text_input("Açıklama / İrsaliye No (İsteğe Bağlı)")
                
                kaydet_butonu = st.form_submit_button("Kaydet", use_container_width=True)
                
                if kaydet_butonu:
                    secilen_barkod = secenekler[secilen_etiket]
                    try:
                        supabase