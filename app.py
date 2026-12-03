import io
import streamlit as st
from supabase import create_client
import pandas as pd

# 1. VERİTABANI BAĞLANTISI (Gizli Kasadan Okunur)
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Gaziburma Ünal - Depo Stok", layout="wide")
st.title("📦 Gaziburma Ünal — Depo Stok Takip")


# Türkçe karakterleri normalize eden yardımcı fonksiyon
def metin_temizle(metin: str) -> str:
    if not metin:
        return ""
    ceviri = str.maketrans("çğıöşüÇĞİÖŞÜİI", "cgiosucgiosuii")
    return metin.translate(ceviri).lower().strip()


tab1, tab2, tab3 = st.tabs([
    "⚡ Hızlı Giriş / Çıkış",
    "📊 Mevcut Stok & Excel",
    "➕ Yeni Ürün Ekle"
])

# Ürün listesini çek
urunler_res = supabase.table("urunler").select("*").order("urun_adi").execute()
urunler_listesi = urunler_res.data if urunler_res.data else []

# --- SEKME 1: DEPOCU EKRANI (AKILLI ARAMA + HIZLI GİRİŞ / ÇIKIŞ & GERİ AL) ---
with tab1:
    st.subheader("🔄 Stok Hareketi Gir")

    if urunler_listesi:
        # 1) Tedarikçi ön-filtresi ve Akıllı Arama Kutusu (Form dışında ki anlık süzsün)
        col_ara, col_ted = st.columns([2, 1])
        with col_ara:
            arama_metni = st.text_input(
                "🔍 Ürün Ara veya Barkod Okut",
                placeholder="Örn: poset, 1kg kutu, 8oz veya barkod..."
            )
        with col_ted:
            tedarikciler_tab1 = sorted(list({u.get("tedarikci") or "GENEL" for u in urunler_listesi}))
            secilen_ted_tab1 = st.selectbox("Tedarikçi Filtresi", ["TÜMÜ"] + tedarikciler_tab1, key="ted_tab1")

        # Akıllı filtreleme mantığı
        temiz_arama = metin_temizle(arama_metni)
        kelimeler = temiz_arama.split()

        # Önce tam barkod eşleşmesi var mı kontrol et
        tam_barkod_eslesmesi = [
            u for u in urunler_listesi
            if temiz_arama and metin_temizle(u.get("barkod", "")) == temiz_arama
        ]

        if tam_barkod_eslesmesi:
            filtrelenmis_urunler = tam_barkod_eslesmesi
        else:
            filtrelenmis_urunler = []
            for u in urunler_listesi:
                u_ted = u.get("tedarikci") or "GENEL"
                if secilen_ted_tab1 != "TÜMÜ" and u_ted != secilen_ted_tab1:
                    continue

                birlesik_metin = metin_temizle(
                    f"{u.get('urun_adi', '')} {u_ted} {u.get('barkod', '')}"
                )
                if all(kelime in birlesik_metin for kelime in kelimeler):
                    filtrelenmis_urunler.append(u)

        if filtrelenmis_urunler:
            st.caption(f"🔎 Eşleşen ürün sayısı: **{len(filtrelenmis_urunler)}**")
            secenekler = {
                f"{u['urun_adi']} ({u.get('tedarikci') or 'Genel'}) [{u['barkod']}]": u["barkod"]
                for u in filtrelenmis_urunler
            }

            with st.form("hareket_formu", clear_on_submit=True):
                secilen_etiket = st.selectbox(
                    "Seçilen Ürün",
                    options=list(secenekler.keys())
                )
                islem_tipi = st.radio("İşlem Tipi", ["GIRIS", "CIKIS"], horizontal=True)
                miktar = st.number_input("Miktar", min_value=0.1, step=1.0, value=1.0)
                aciklama = st.text_input("Açıklama / İrsaliye No (İsteğe Bağlı)")
                kaydet_butonu = st.form_submit_button("✅ Kaydet", use_container_width=True)

                if kaydet_butonu:
                    secilen_barkod = secenekler[secilen_etiket]
                    supabase.table("stok_hareketleri").insert({
                        "barkod": secilen_barkod,
                        "islem_tipi": islem_tipi,
                        "miktar": miktar,
                        "aciklama": aciklama
                    }).execute()
                    st.success(f"İşlendi: {secilen_etiket} -> {miktar} {islem_tipi}")
                    st.rerun()
        else:
            st.warning("⚠️ Aramanızla eşleşen ürün bulunamadı. Yazımı veya tedarikçi filtresini kontrol edin.")
    else:
        st.warning("Sistemde henüz kayıtlı ürün yok.")

    st.divider()
    st.subheader("🕒 Son İşlemler")

    son_hareketler = (
        supabase.table("stok_hareketleri")
        .select("*")
        .order("id", desc=True)
        .limit(5)
        .execute()
    )
    hareket_verisi = son_hareketler.data if son_hareketler.data else []

    if hareket_verisi:
        son_kayit = hareket_verisi[0]
        urun_adi_map = {u["barkod"]: u["urun_adi"] for u in urunler_listesi}
        son_urun_adi = urun_adi_map.get(son_kayit["barkod"], son_kayit["barkod"])

        col_bilgi, col_geri = st.columns([3, 1])
        with col_bilgi:
            st.info(
                f"**Son İşlem:** {son_urun_adi} — **{son_kayit['miktar']}** ({son_kayit['islem_tipi']})"
            )
        with col_geri:
            if st.button("↩️ Son İşlemi Geri Al", use_container_width=True):
                supabase.table("stok_hareketleri").delete().eq("id", son_kayit["id"]).execute()
                st.warning("Son işlem geri alındı (silindi)!")
                st.rerun()

        df_son = pd.DataFrame(hareket_verisi)
        df_son["urun_adi"] = df_son["barkod"].map(urun_adi_map).fillna(df_son["barkod"])
        gosterilecek_kolonlar = [
            c for c in ["tarih", "urun_adi", "islem_tipi", "miktar", "aciklama"] if c in df_son.columns
        ]
        st.dataframe(df_son[gosterilecek_kolonlar], use_container_width=True, hide_index=True)
    else:
        st.caption("Henüz girilmiş bir stok hareketi yok.")

# --- SEKME 2: MEVCUT STOK DURUMU & EXCEL İNDİRME ---
with tab2:
    st.subheader("📊 Anlık Stok Durumu")

    tedarikciler = sorted(list({u.get("tedarikci") or "GENEL" for u in urunler_listesi}))
    secilen_tedarikci = st.selectbox("Tedarikçiye Göre Filtrele", ["TÜMÜ"] + tedarikciler)

    veri = supabase.table("anlik_stok_durumu").select("*").order("urun_adi").execute()
    tablo = pd.DataFrame(veri.data)

    if not tablo.empty:
        tedarikci_map = {u["barkod"]: (u.get("tedarikci") or "GENEL") for u in urunler_listesi}
        if "barkod" in tablo.columns:
            tablo["tedarikci"] = tablo["barkod"].map(tedarikci_map)
            if secilen_tedarikci != "TÜMÜ":
                tablo = tablo[tablo["tedarikci"] == secilen_tedarikci]

        gosterim_kolonlari = [
            c for c in ["barkod", "urun_adi", "tedarikci", "birim", "mevcut_stok"] if c in tablo.columns
        ]
        temiz_tablo = tablo[gosterim_kolonlari]

        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            temiz_tablo.to_excel(writer, index=False, sheet_name="Stok Durumu")

        st.download_button(
            label="📥 Excel Olarak İndir (.xlsx)",
            data=excel_buffer.getvalue(),
            file_name=f"gaziburma_depo_stok_{secilen_tedarikci.lower()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

        st.dataframe(temiz_tablo, use_container_width=True, hide_index=True)
    else:
        st.info("Stok tablosunda görüntülenecek veri bulunmuyor.")

# --- SEKME 3: YENİ ÜRÜN TANIMLAMA ---
with tab3:
    st.subheader("🆕 Sisteme Yeni Ürün Ekle")
    with st.form("yeni_urun_formu", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            yeni_barkod = st.text_input("Ürün Kodu / Barkodu * (Örn: AMB-097)")
            urun_adi = st.text_input("Ürün Adı *")
        with col2:
            tedarikci_adi = st.text_input("Tedarikçi Firma", value="GENEL")
            birim = st.selectbox("Birim", ["ADET", "PAKET", "RULO", "KG", "KUTU", "KOLİ", "LT"])

        urun_ekle_butonu = st.form_submit_button("Ürünü Kaydet", use_container_width=True)

        if urun_ekle_butonu:
            if yeni_barkod.strip() == "" or urun_adi.strip() == "":
                st.error("⚠️ Ürün Kodu ve Ürün Adı alanları zorunludur.")
            else:
                supabase.table("urunler").insert({
                    "barkod": yeni_barkod.strip(),
                    "urun_adi": urun_adi.strip(),
                    "tedarikci": tedarikci_adi.strip().upper(),
                    "birim": birim
                }).execute()
                st.success(f"✅ '{urun_adi}' başarıyla tanımlandı!")
                st.rerun()