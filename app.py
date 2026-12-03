import streamlit as st
from supabase import create_client
import pandas as pd

# 1. VERİTABANI BAĞLANTISI
SUPABASE_URL = "https://cusmeyxftvhqhampkseq.supabase.co"
SUPABASE_KEY = "BURAYA_API_KEY_YAPISTIR"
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
                        supabase.table("stok_hareketleri").insert({
                            "barkod": secilen_barkod,
                            "islem_tipi": islem_tipi,
                            "miktar": miktar,
                            "aciklama": aciklama
                        }).execute()
                        st.success(f"✅ {secilen_etiket} -> {miktar} {islem_tipi} işlendi!")
                        st.rerun()
                    except Exception as hata:
                        st.error(f"❌ Kayıt başarısız! Detay: {hata}")
        else:
            st.warning("Sistemde henüz kayıtlı ürün yok.")

    with sag_panel:
        st.subheader("📊 Anlık Stok Durumu")
        
        # Tedarikçi filtresi
        tedarikciler = sorted(list({u.get("tedarikci") or "GENEL" for u in urunler_listesi}))
        secilen_tedarikci = st.selectbox("Tedarikçiye Göre Filtrele", ["TÜMÜ"] + tedarikciler)

        veri = supabase.table("anlik_stok_durumu").select("*").execute()
        tablo = pd.DataFrame(veri.data)
        
        if not tablo.empty:
            # Tedarikçi bilgisini birleştir
            tedarikci_map = {u["barkod"]: (u.get("tedarikci") or "GENEL") for u in urunler_listesi}
            if "barkod" in tablo.columns:
                tablo["tedarikci"] = tablo["barkod"].map(tedarikci_map)
                if secilen_tedarikci != "TÜMÜ":
                    tablo = tablo[tablo["tedarikci"] == secilen_tedarikci]

            def kritik_renklendir(satir):
                if "mevcut_stok" in satir and "kritik_stok" in satir:
                    if satir["mevcut_stok"] <= satir["kritik_stok"]:
                        return ["background-color: #ffcccc; color: #900"] * len(satir)
                return [""] * len(satir)

            st.dataframe(
                tablo.style.apply(kritik_renklendir, axis=1),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Henüz stok hareketi bulunmuyor.")

        st.divider()
        st.subheader("🕒 Son 10 Stok Hareketi")
        hareketler = supabase.table("stok_hareketleri").select("*").order("id", desc=True).limit(10).execute()
        hareket_tablosu = pd.DataFrame(hareketler.data)
        if not hareket_tablosu.empty:
            st.dataframe(hareket_tablosu, use_container_width=True, hide_index=True)

# --- SEKME 2: YENİ ÜRÜN TANIMLAMA ---
with tab2:
    st.subheader("🆕 Sisteme Yeni Ürün Ekle")
    with st.form("yeni_urun_formu", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            yeni_barkod = st.text_input("Ürün Kodu / Barkodu * (Örn: AMB-097)")
            urun_adi = st.text_input("Ürün Adı *")
            tedarikci_adi = st.text_input("Tedarikçi Firma", value="GENEL")
        with col2:
            birim = st.selectbox("Birim", ["ADET", "PAKET", "RULO", "KG", "KUTU", "KOLİ", "LT"])
            kritik_stok = st.number_input("Kritik Stok Uyarı Limiti", min_value=0.0, step=1.0, value=20.0)
        
        urun_ekle_butonu = st.form_submit_button("Ürünü Kaydet", use_container_width=True)
        
        if urun_ekle_butonu:
            if yeni_barkod.strip() == "" or urun_adi.strip() == "":
                st.error("⚠️ Ürün Kodu ve Ürün Adı alanları zorunludur.")
            else:
                try:
                    supabase.table("urunler").insert({
                        "barkod": yeni_barkod.strip(),
                        "urun_adi": urun_adi.strip(),
                        "tedarikci": tedarikci_adi.strip().upper(),
                        "birim": birim,
                        "kritik_stok": kritik_stok
                    }).execute()
                    st.success(f"✅ '{urun_adi}' başarıyla tanımlandı!")
                    st.rerun()
                except Exception as hata:
                    st.error(f"❌ Ürün eklenemedi! Bu kod zaten kayıtlı olabilir. (Detay: {hata})")