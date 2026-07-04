import imaplib
import email
from email.header import decode_header
import datetime

EMAIL = "bunyaminaydiner03@gmail.com"
SIFRE = "qhmz ztcy kfcy ydsb"

# 1. Kriterler
ANAHTAR_KELIMELER = ["kampanya", "indirim", "fırsat", "bülten", "newsletter"]
ISTENMEYEN_GONDERENLER = ["trendyol", "linkedin", "yemeksepeti", "medium", "twitter"]

# Yeni oluşturulacak güvenli klasörün adı
HEDEF_KLASOR = "Temizlenecekler"

bir_yil_once = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime("%d-%b-%Y")

mail = imaplib.IMAP4_SSL("imap.gmail.com")

try:
    mail.login(EMAIL, SIFRE)
    
    # 2. Yeni klasörü oluştur
    try:
        mail.create(HEDEF_KLASOR)
        print(f"HESAP BİLGİSİ: '{HEDEF_KLASOR}' adında yeni bir klasör oluşturuldu.\n")
    except:
        print(f"HESAP BİLGİSİ: '{HEDEF_KLASOR}' klasörü zaten mevcut, işleme devam ediliyor.\n")

    mail.select("inbox")

    arama_kriteri = f'(UNSEEN BEFORE "{bir_yil_once}")'
    status, mesaj_numaralari = mail.search(None, arama_kriteri)
    mail_id_listesi = mesaj_numaralari[0].split()
    
    silinecek_adaylar = []

    print("Mailler analiz ediliyor, lütfen bekleyin...\n")

    # Analizi son 20 mail ile sınırlıyoruz
    for num in mail_id_listesi[-20:]:
        status, data = mail.fetch(num, "(RFC822)")
        
        for response_part in data:
            if isinstance(response_part, tuple):
                mesaj = email.message_from_bytes(response_part[1])
                gonderen = mesaj.get("From", "")
                
                konu_ham, encoding = decode_header(mesaj.get("Subject", ""))[0]
                if isinstance(konu_ham, bytes):
                    konu = konu_ham.decode(encoding if encoding else "utf-8", errors="ignore")
                else:
                    konu = str(konu_ham)

                # Küçük harfe çevirerek arama yapıyoruz (Büyük/küçük harf duyarlılığını kaldırmak için)
                konu_kucuk = konu.lower()
                gonderen_kucuk = gonderen.lower()

                kelime_eslesti_mi = any(kelime in konu_kucuk for kelime in ANAHTAR_KELIMELER)
                marka_eslesti_mi = any(marka in gonderen_kucuk for marka in ISTENMEYEN_GONDERENLER)

                if kelime_eslesti_mi or marka_eslesti_mi:
                    silinecek_adaylar.append(num)

    # 3. TAŞIMA VE SİLME İŞLEMİ
    if silinecek_adaylar:
        print(f"Toplam {len(silinecek_adaylar)} adet mail bulundu! '{HEDEF_KLASOR}' klasörüne taşınıyor...")
        print("=" * 60)
        
        for num in silinecek_adaylar:
            # a) Maili yeni klasöre kopyala
            mail.copy(num, HEDEF_KLASOR)
            
            # b) Inbox'taki orijinal maili silinmek üzere işaretle
            mail.store(num, '+FLAGS', '\\Deleted')
        
        # c) İşaretlenenleri Inbox'tan kalıcı olarak temizle
        mail.expunge()
        
        print(f"\nBaşarılı! Hedef mailler Gelen Kutundan temizlendi ve '{HEDEF_KLASOR}' klasörüne aktarıldı.")
    else:
        print("\nTaşınacak kriterlere uygun mail bulunamadı.")

except Exception as e:
    print(f"Bir hata oluştu: {e}")

finally:
    mail.logout()