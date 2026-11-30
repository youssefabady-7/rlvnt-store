# تشغيل RLVNT على سيرفر Ubuntu جديد بـ Docker

الموقع على Vercel زي ما هو. ده طريق إضافي يشغّل نفس المشروع على أي سيرفر.

## المطلوب
- سيرفر Ubuntu 22.04 أو 24.04 (1 جيجا رام كفاية) وله IP عام.
- فتح البورتات 22 (SSH) و80 (الموقع) من إعدادات الـ firewall عند مزود السيرفر.

## 1. تثبيت Docker
```bash
sudo apt update && sudo apt install -y git ca-certificates curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER   # بعدها اخرج وادخل SSH تاني
```

## 2. تنزيل المشروع
```bash
git clone https://github.com/youssefabady-7/rlvnt-store.git
cd rlvnt-store
```

## 3. ملف الإعدادات
```bash
cp .env.example .env
nano .env
```
املأ المفاتيح (نفس القيم الموجودة في Vercel). من غيرها الموقع يشتغل بالمنتجات الأساسية، لكن الشات والطلبات ولوحة الأدمن محتاجة مفاتيحها. ملف `.env` سري ومش بيترفع على GitHub.

## 4. التشغيل
```bash
docker compose up -d --build
```
افتح `http://IP-السيرفر` في المتصفح. للتأكد: `curl http://localhost/health`

## أوامر مفيدة
```bash
docker compose logs -f        # اللوجات
docker compose restart        # إعادة تشغيل
docker stats rlvnt-store      # استهلاك الرام والمعالج
git pull && docker compose up -d --build   # تحديث النسخة
docker compose down           # إيقاف
```

## إعطاء الدكتور access
```bash
sudo adduser doctor                 # يوزر جديد وباسورد
sudo usermod -aG docker doctor      # لو عايز يتحكم في الكونتينر
```
الأفضل يدخل بمفتاح SSH: حط الـ public key بتاعه في `/home/doctor/.ssh/authorized_keys`.

## ملاحظات
- السيرفر الصغير (1 جيجا): الكونتينر محدد بـ 512 ميجا. لو الـ build بطيء أو وقف، زوّد swap:
  `sudo fallocate -l 1G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`
- HTTPS: حط Caddy أو Nginx قدام الكونتينر ودومين، أو غيّر `HOST_PORT` في `.env`.
