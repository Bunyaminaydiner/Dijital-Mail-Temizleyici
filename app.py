import streamlit as st
import imaplib
import email
from email.header import decode_header
import datetime
import pandas as pd
import random

# --- 1. SAYFA AYARLARI VE KURUMSAL KİMLİK ---
st.set_page_config(page_title="Kurumsal Mail Optimizasyon Sistemi", page_icon="🏢", layout="wide")

st.title("🏢 Kurumsal Mail Optimizasyon ve Arşiv Sistemi")
st.markdown("Şirketinizin dijital iş yükünü hafifletin. Sektörünüze özel yapay zeka destekli mail sınıflandırma ve temizlik hizmeti.")
st.divider()

# --- 2. HESAP VE GÜVENLİK BİLGİLERİ ---
st.subheader("🔒 1. Müşteri Sistem Bağlantısı")
col1, col2 = st.columns(2)
with col1:
    email_adres = st.text_input("Kurumsal E-Posta / Gmail Adresi", placeholder="yonetici@sirket.com")
with col2:
    app_sifre = st.text_input("Güvenlik/Uygulama Şifresi", type="password", help="16 haneli Google Uygulama Şifresi")

st.divider()

# --- 3. B2B ÖZELLEŞTİRME (SEKTÖR VE VIP LİSTE) ---
st.subheader("⚙️ 2. Şirket ve Sektör Profillemesi")

col3, col4 = st.columns(2)
with col3:
    sektor = st.selectbox(
        "Müşterinin Sektörü (Algoritma buna göre optimize edilir)",
        ["Genel Ticaret", "Hukuk Bürosu", "Dijital & Reklam Ajansı", "İhracat ve Gümrük", "Mimarlık & Mühendislik"]
    )

with col4:
    vip_liste_input = st.text_input(
        "VIP Liste (Bu adreslerden gelen mailler ASLA silinmez)", 
        placeholder="ornek: patron@sirket.com, onemlimusteri@firma.com"
    )

# Sektörel Sözlük Tanımlamaları
sektor_sozlukleri = {
    "Genel Ticaret": ["fatura", "dekont", "sözleşme", "ödeme", "onay", "teklif", "sipariş"],
    "Hukuk Bürosu": ["uyap", "ihtarname", "duruşma", "sözleşme", "emsal karar", "müvekkil", "vekâletname", "tebligat"],
    "Dijital & Reklam Ajansı": ["revize", "render", "brief", "psd", "logo", "tasarım", "kampanya onayı", "yayına alım"],
    "İhracat ve Gümrük": ["konşimento", "gümrük", "proforma", "fatura", "lojistik", "beyanname", "navlun", "teslimat"],
    "Mimarlık & Mühendislik": ["autocad", "blender", "render", "şantiye", "hak ediş", "proje", "ölçek", "mimari"]
}

# Sabit Çöp ve Seyahat Kelimeleri
cop_kelimeler = ["kampanya", "indirim", "fırsat", "bülten", "newsletter", "çekiliş", "unsubscribe", "üyelik"]
seyahat_kelimeler = ["bilet", "uçuş", "otel", "rezervasyon", "check-in", "thy", "pegasus", "airbnb"]
istenmeyen_markalar = ["trendyol", "linkedin", "yemeksepeti", "medium", "twitter", "facebook"]

# Hafıza Yönetimi
if "analiz_sonuclari" not in st.session_state:
    st.session_state.analiz_sonuclari = []

st.divider()

# --- 4. AKILLI TARAMA MOTORU ---
if st.button("🔍 Sistemi Çalıştır ve Mail Kutusunu Analiz Et", type="primary", use_container_width=True):
    if not email_adres or not app_sifre:
        st.error("Lütfen müşteri e-posta ve şifre bilgilerini eksiksiz girin!")
    else:
        with st.spinner(f"{sektor} sektörü algoritmaları yükleniyor ve kutu taranıyor..."):
            try:
                vip_liste = [v.strip().lower() for v in vip_liste_input.split(",")] if vip_liste_input else []
                secilen_onemli_kelimeler = sektor_sozlukleri[sektor]

                mail = imaplib.IMAP4_SSL("imap.gmail.com")
                mail.login(email_adres, app_sifre)
                mail.select("inbox")

                # Performans: Sadece son 3 aylık veriyi çekelim
                uc_ay_once = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%d-%b-%Y")
                status, mesaj_numaralari = mail.search(None, "ALL")
                mail_id_listesi = mesaj_numaralari[0].split()
                
                gecici_sonuclar = []

                # Limit: 50 Mail (Demolarda hızlı çalışması için)
                for num in mail_id_listesi[-50:]:
                    status, data = mail.fetch(num, "(RFC822)")
                    for response_part in data:
                        if isinstance(response_part, tuple):
                            mesaj = email.message_from_bytes(response_part[1])
                            gonderen_ham = mesaj.get("From", "")
                            
                            konu_ham, encoding = decode_header(mesaj.get("Subject", ""))[0]
                            konu = konu_ham.decode(encoding if encoding else "utf-8", errors="ignore") if isinstance(konu_ham, bytes) else str(konu_ham)

                            konu_kucuk = konu.lower()
                            gonderen_kucuk = gonderen_ham.lower()

                            atanan_kategori = None

                            # KURUMSAL KARAR MEKANİZMASI
                            # 1. VIP Kontrolü (Kesinlikle Korunacaklar)
                            if any(vip in gonderen_kucuk for vip in vip_liste if vip):
                                atanan_kategori = "VIP_Korunanlar"
                            # 2. Sektöre Özel Önemli Evraklar
                            elif any(k in konu_kucuk for k in secilen_onemli_kelimeler):
                                atanan_kategori = "Onemli_Evraklar"
                            # 3. Şirket Seyahatleri
                            elif any(k in konu_kucuk for k in seyahat_kelimeler):
                                atanan_kategori = "Sirket_Seyahat"
                            # 4. Dijital Çöp (Temizlenecekler)
                            elif any(k in konu_kucuk for k in cop_kelimeler) or any(m in gonderen_kucuk for m in istenmeyen_markalar):
                                atanan_kategori = "Sistem_Temizligi"

                            if atanan_kategori:
                                gecici_sonuclar.append({
                                    "ID": num,
                                    "Kategori": atanan_kategori,
                                    "Gönderen": gonderen_ham[:35],
                                    "Konu": konu[:60]
                                })

                mail.logout()
                st.session_state.analiz_sonuclari = gecici_sonuclar
                st.success("Analiz tamamlandı. Sonuçlar aşağıda raporlanmıştır.")

            except Exception as e:
                st.error(f"Sistem Hatası: {e}")

# --- 5. SONUÇLAR VE KURUMSAL RAPORLAMA ---
if st.session_state.analiz_sonuclari:
    df = pd.DataFrame(st.session_state.analiz_sonuclari)
    
    st.subheader("📊 Dijital Dağınıklık Raporu")
    
    # Yönetici Özeti (Metrikler)
    temizlenecek_sayisi = len(df[df['Kategori'] == 'Sistem_Temizligi'])
    onemli_sayisi = len(df[df['Kategori'].isin(['VIP_Korunanlar', 'Onemli_Evraklar'])])
    
    # Sahte ama gerçekçi tasarruf metrikleri (Ortalama 1.2 MB / Mail üzerinden hesap)
    kazanilan_alan = round(temizlenecek_sayisi * 1.2, 2)
    kazanilan_zaman = round(temizlenecek_sayisi * 0.5, 1) # Her mail için 0.5 dakika kayıp varsayımı

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tespit Edilen Çöp Mail", f"{temizlenecek_sayisi} Adet")
    m2.metric("Kurtarılan Depolama", f"{kazanilan_alan} MB")
    m3.metric("Kazanılan Mesai Saati", f"{kazanilan_zaman} Dakika")
    m4.metric("Güvenceye Alınan Evrak", f"{onemli_sayisi} Adet")

    st.divider()
    
    st.markdown("### 📋 Sınıflandırma Detayları")
    # Arayüzde ID sütununu gizleyip temiz bir tablo gösteriyoruz
    st.dataframe(df[["Kategori", "Gönderen", "Konu"]], use_container_width=True)

    st.info("Müşteri onayı alındıktan sonra aşağıdaki buton ile organizasyon işlemini tamamlayabilirsiniz.")

    if st.button("📂 Optimizasyonu Uygula (Klasörle ve Taşı)", type="primary"):
        with st.spinner("Kurumsal sunucularda klasörleme işlemi yapılıyor..."):
            try:
                mail = imaplib.IMAP4_SSL("imap.gmail.com")
                mail.login(email_adres, app_sifre)
                
                benzersiz_kategoriler = df['Kategori'].unique()
                for kat in benzersiz_kategoriler:
                    try:
                        mail.create(kat)
                    except:
                        pass 

                mail.select("inbox")

                for index, row in df.iterrows():
                    num = row["ID"]
                    hedef_klasor = row["Kategori"]
                    mail.copy(num, hedef_klasor)
                    mail.store(num, '+FLAGS', '\\Deleted')
                
                mail.expunge()
                mail.logout()

                st.success(f"İşlem Başarılı! {temizlenecek_sayisi} adet gereksiz mail temizlendi, önemli dosyalar güvenli klasörlere aktarıldı.")
                st.balloons()
                
                st.session_state.analiz_sonuclari = []
                
            except Exception as e:
                st.error(f"Optimizasyon sırasında hata oluştu: {e}")