# Yeni Sözcükler 

## Proje Özeti

**Yeni Sözcükler**, Türkçe sözcük türetme etkinliğini arttırmayı amaçlayan Django tabanlı bir web uygulamasıdır.

Platform, içerik kalitesini korumak için gönderim ve moderasyon aşamalarından oluşan bir iş akışı kullanır.

**Canlı Adres:** `yenisozcukler.com`

## Geliştirme

Depoyu klonladıktan sonra bir kez çalıştırın. Böylece her commit `ruff` ile denetlenir:

```bash
pip install -r requirements-dev.txt
pre-commit install
```

## Telegram ile onay

Yeni sözcükler Telegram'a gelir; mesajdaki düğmelerle onaylanır veya reddedilir. Kurmak için:

1. [@BotFather](https://t.me/BotFather) ile bir bot oluşturun ve bota bir mesaj yazın.
2. `https://api.telegram.org/bot<TOKEN>/getUpdates` adresini açıp `chat` içindeki `id` değerini alın.
3. `.env` dosyasına üç değeri ekleyin. Sonuncusu için `openssl rand -hex 32` çıktısını kullanın:

   ```
   TELEGRAM_BOT_TOKEN=
   TELEGRAM_CHAT_ID=
   TELEGRAM_WEBHOOK_SECRET=
   ```

4. Siteyi yeniden başlatıp botu bağlayın. Sohbete bir deneme mesajı gelmelidir:

   ```bash
   python manage.py set_telegram_webhook https://yenisozcukler.com
   ```

Düğmeler çalışmazsa `https://api.telegram.org/bot<TOKEN>/getWebhookInfo` adresindeki `last_error_message` sebebini gösterir.

`DEBUG` açıkken mesaj gönderilmez; düğmeler her zaman canlı siteye bağlıdır.

## Yasal metinleri güncelleme

Metinler `templates/partials/modals_auth.html` içindedir. Değiştirdiğinizde `accounts/legal_texts.py` dosyasındaki `LEGAL_TEXTS_UPDATED_ON` tarihini de güncelleyin. Böylece her üye siteyi ilk açışında yeni metni onaylar.

## Tavsiyeleriniz 

Sitenin UI ve UX kısmının büyük gelişime ihtiyacı var. Bu konuda bir fikriniz varsa lütfen paylaşınız.

## Instagram'da paylaşma

Onaylı sözcükler admin panelindeki "Paylaşılacak sözcükler" sayfasından Instagram'da paylaşılır. Kurmak için:

1. Meta'da "API setup with Unified login" kullanan bir uygulama oluşturun ve Instagram hesabını bağlayın. `instagram_basic` ve `instagram_content_publish` izinleri gerekir.
2. Oluşturduğunuz anahtarı `.env` dosyasına ekleyip siteyi yeniden başlatın:

   ```
   INSTAGRAM_ACCESS_TOKEN=
   ```

Instagram kartı `yenisozcukler.com` adresinden kendisi indirir; bu yüzden paylaşma yalnızca canlı sitede çalışır.
