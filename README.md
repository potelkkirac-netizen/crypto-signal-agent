# POTELK AI CRYPTO ANALYST — v1.0

Binance'in halka açık Spot ve USDⓈ-M Futures piyasa verilerini okur.
API key/secret istemez. Emir göndermez, hesap bakiyesi okuyamaz ve para çekemez.
80+ puanlı uygun adayları Telegram'a bildirir.

## Gereksinimler
- Python 3.10 veya üzeri
- İnternet bağlantısı
- Telegram bot tokenı ve chat ID (Telegram bildirimi için)

## Windows kurulumu
1. ZIP dosyasını bir klasöre çıkar.
2. Python 3.10+ kur.
3. Klasörde PowerShell aç.
4. Sanal ortam oluştur:
   `py -m venv .venv`
5. Etkinleştir:
   `.\.venv\Scripts\Activate.ps1`
6. Paketleri kur:
   `pip install -r requirements.txt`
7. `.env.example` dosyasını `.env` olarak kopyala.
8. Telegram bilgilerini `.env` içine yerel bilgisayarında gir.
9. Başlat:
   `python main.py`

## macOS / Linux
1. Terminal'de proje klasörüne gir.
2. `python3 -m venv .venv`
3. `source .venv/bin/activate`
4. `pip install -r requirements.txt`
5. `.env.example` dosyasını `.env` olarak kopyala ve Telegram bilgilerini gir.
6. `python main.py`

## Telegram kurulumu
1. Telegram'da `@BotFather` hesabını aç.
2. `/newbot` komutuyla bot oluştur.
3. Bot tokenını `.env` içindeki `TELEGRAM_BOT_TOKEN` alanına gir.
4. Kendi botunu açıp `/start` gönder.
5. Chat ID'ni öğrenmek için tarayıcıda şu adresi aç:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   JSON içindeki `message.chat.id` değerini `.env` dosyasındaki `TELEGRAM_CHAT_ID` alanına gir.
6. Tokenı kimseyle paylaşma; ekran görüntüsü gönderme.

## Varsayılan strateji
- En yüksek 50 USDT hacimli Spot paritesi ve en yüksek 50 USDⓈ-M Futures paritesi ayrı taranır.
- 15m ve 1h kapanmış mumları kullanır.
- EMA20/50/200, RSI, MACD, ADX, VWAP, ATR ve hacim analizi uygular.
- 80/100 ve üzeri puanlı sinyalleri bildirir.
- Spot yalnızca LONG; Futures LONG/SHORT.
- Stop mesafesi 1.5 ATR; ilk hedef 2R, ikinci hedef 3R.
- Risk bütçesi varsayılan 5 USDT; pozisyon nominali en fazla 200 USDT.
- Aynı 15m mum için aynı yönde tekrarlı bildirim göndermez.

## Önemli sınırlamalar
- Bu sürüm 7/24 çalışan bir servis değil; bilgisayar/VPS açık ve program çalışır durumda olmalıdır.
- İlk sürüm REST tabanlı tarama yapar. 5 dakikada bir tüm evreni tarar; gerçek zamanlı emir defteri/işlem akışı analizi yapmaz.
- 80 puan bir başarı olasılığı değildir. Ağırlıklar başlangıç heuristiğidir; kârlılık iddiası değildir.
- Günlük zarar limiti ve demo portföy PnL otomasyonu henüz uygulanmamıştır. Kullanıcı işlemleri kendisi açtığı için gerçekleşen giriş/çıkış fiyatları sisteme girilmeden gerçek performans hesaplanamaz.
- Futures funding rate bilgi amaçlı gösterilir; otomatik funding filtresi bu sürümde yoktur.
- Sinyal, kayma, spread, komisyon, minimum emir tutarı ve ani volatilite nedeniyle uygulanamayabilir.
- Gerçek parayla kullanmadan önce tarihsel backtest ve ileriye dönük paper-trading yapılmalıdır.

## Güvenlik
- Binance API key/secret girilmez.
- Programda emir gönderme endpoint'i bulunmaz.
- `.env` dosyasını paylaşma veya GitHub'a yükleme.
