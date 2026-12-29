# شرکت جلالی پنوماتیک (JPC – Jalali Pneumatic Company)

وب‌سایت صنعتی B2B و کاتالوگ تعاملی تجهیزات پنوماتیک و اتوماسیون هوای فشرده **شرکت جلالی پنوماتیک** به زبان فارسی (`lang="fa" dir="rtl"`).

## ویژگی‌های کلیدی
- **معماری تأمین دوگانه:** معرفی برند تجاری اختصاصی **JPC** در کنار تأمین تجهیزات از برندهای اروپایی (`Festo`, `Norgren`, `Bosch Rexroth`) و سازندگان معتبر آسیایی.
- **سبد استعلام قیمت چندقلمی (Multi-Item RFQ / BOM Drawer):** امکان افزودن چند کالا به لیست استعلام، مدیریت تعداد و ارسال یکپارچه لیست در فرم B2B، واتساپ یا تلگرام.
- **سیستم معادل‌یابی فنی برند JPC (Technical Cross-Reference):** جستجوی کدهای فنی اروپایی و مشاهده سریع معادل ابعادی و فنی موجود در برند اختصاصی JPC به همراه جداول مقایسه فنی HTML در تمامی صفحات.
- **ماشین‌حساب مهندسی محاسبه نیروی جک پنوماتیک:** محاسبه آنی نیروی کورس رفت و برگشت بر حسب `N` و `kgf` و پیشنهاد خودکار جک‌های هم‌سایز از کاتالوگ.
- **موتور جستجوی هوشمند فارسی/انگلیسی:** نرمال‌سازی اعداد فارسی/عربی و حروف و تطبیق با اصطلاحات فنی بازار ایران به همراه پشتیبانی از پارامتر URL جستجو (`?q=`).
- **فونت‌های محلی (Self-Hosted Local Fonts):** بارگذاری فوق‌سریع با فونت‌های `.woff2` محلی (`Vazirmatn` و `JetBrains Mono`) بدون وابستگی به سرورهای خارجی.
- **بهینه‌سازی جامع سئو و موتورهای مولد هوش مصنوعی (SEO & GEO):**
  - پیش‌رندر استاتیک کارت‌های محصولات (Static HTML Pre-Rendering) و اسکیماهای `ItemList` / `Product` در سورس HTML توسط اسکریپت `scripts/build-seo.py`.
  - داده‌های ساختاریافته JSON-LD شامل `Organization` / `LocalBusiness`، `WebSite` (`SearchAction`)، `CollectionPage`، `BreadcrumbList`، `FAQPage` و `ItemList`.
  - فایل‌های راهنمای خزندگان هوش مصنوعی: `llms.txt`، `llms-full.txt`، `robots.txt` و `sitemap.xml`.

## صفحات فرود تخصصی سئو (Category Landing Pages)
- `index.html` — صفحه اصلی، کاتالوگ جامع، جدول معادل‌یابی، پرسش‌های متداول مهندسی و ماشین‌حساب نیروی جک
- `solenoid-valves.html` — صفحه تخصصی شیرهای برقی پنوماتیک
- `pneumatic-cylinders.html` — صفحه تخصصی جک‌های پنوماتیک و محاسبه‌گر نیرو
- `frl-accessories.html` — صفحه تخصصی واحد مراقبت هوا و اتصالات پنوماتیک

## بروزرسانی پیش‌رندر استاتیک و ایندکس هوش مصنوعی (SEO Build Script)
منبع اصلی داده‌های کاتالوگ فایل `data/catalog-500.json` است (فایل‌های CSV و XLSX در پوشه `data/` صرفاً منبع خام اولیه هستند و نباید مستقیم تغییر داده شوند). پس از هرگونه ویرایش در `data/catalog-500.json`، دستورات زیر را اجرا کنید:

```bash
python3 scripts/import-catalog.py --from-json
python3 scripts/build-seo.py
```

## کنترل کیفیت خودکار و تست‌های رگرسیون مرورگر (Quality Gate & E2E)
برای بررسی سلامت داده‌ها، معادل‌یابی، سئو، ساختار JSON-LD و لینک‌های داخلی:

```bash
python3 scripts/quality-gate.py
python3 -m unittest discover -s tests/unit -v
```

برای اجرای تست‌های خودکار مرورگر (Playwright E2E — شامل سبد استعلام RFQ، انتقال به `/#inquiry`، لینک‌های واتساپ/ایمیل کشو و گارد معادل‌یابی):

```bash
bash scripts/run-e2e.sh
# یا روی آدرس استقراریافته (بدون ارسال پیام واقعی):
bash scripts/run-e2e.sh --base-url https://jpciran.com
# یا اجرای یکپارچه همراه با Quality Gate:
python3 scripts/quality-gate.py --e2e
```

جزئیات بیشتر در [tests/e2e/README.md](tests/e2e/README.md) ثبت شده است.

## تست ریدایرکت‌های `/index.html` به مسیر تمیز (Redirect Verification)
فایل `vercel.json` با حفظ `cleanUrls: false` و `trailingSlash: true`، قوانین ریدایرکت دائمی (`308`) از مسیرهای `/index.html` به مسیرهای تمیز را بدون تأثیر بر صفحات `.html` قدیمی (مانند `/pneumatic-cylinders.html`) اعمال می‌کند.

```bash
# اجرای تست محلی بر اساس قوانین vercel.json:
python3 scripts/test-redirects.py

# اجرای تست روی محیط استقراریافته (بدون دنبال‌کردن خودکار ریدایرکت + بررسی /favicon.ico):
python3 scripts/test-redirects.py --base-url https://jpciran.com
# در صورت نیاز به کوکی برای پیش‌نمایش‌های محافظت‌شده:
python3 scripts/test-redirects.py --base-url https://preview.example.com --cookie-file /path/outside/repo/cookies.txt
```

## گزارش هفتگی رشد ارگانیک و پایش ایندکس (`scripts/weekly-report.py`)
اسکریپت `scripts/weekly-report.py` (بدون وابستگی خارجی و بدون نیاز به کلید دسترسی) گزارش هفتگی Markdown را از خروجی‌های JSON کنسول جستجوی گوگل (GSC) و فایل دستی استعلام‌ها تولید می‌کند.

> **هشدار حریم خصوصی (مخزن عمومی در Vercel):** تمامی فایل‌های داخل این مخزن به‌صورت عمومی توسط Vercel سرو می‌شوند. **هرگز** خروجی‌های GSC یا فایل پرشدهٔ استعلام‌ها را در مخزن Git ذخیره یا commit نکنید. فایل [`data/leads-log.csv`](data/leads-log.csv) صرفاً یک قالب خالی (شامل سطر عنوان `date,channel,codes,qty,source_page,status`) است؛ نسخه پرشده را خارج از مخزن نگه دارید، هیچ‌گاه نام یا شماره تماس مشتری را در آن ثبت نکنید و هنگام اجرای گزارش با `--leads` به اسکریپت بدهید.

### نحوه گردآوری داده‌ها از Google Search Console Connector (`sc-domain:jpciran.com`)
برای هر بررسی هفتگی، داده‌ها را از طریق اتصال‌دهنده Google Search Console برای دارایی `sc-domain:jpciran.com` جمع‌آوری کرده و خارج از مخزن ذخیره کنید:

1. **آمار جستجو (`query_search_analytics`) برای بازه ۲۸ روزه (تاریخ‌ها به وقت Pacific Time):**
   با پارامترهای `siteUrl: "sc-domain:jpciran.com"`، `startDate` و `endDate` (۲۸ روز اخیر به وقت PT)، `dataState: "all"` و `rowLimit` مناسب (مثلاً `1000` تا `25000`) چهار درخواست با ابعاد زیر اجرا کنید:
   - `total`: بدون `dimensions` (`[]`)
   - `query`: `dimensions: ["query"]`
   - `page`: `dimensions: ["page"]`
   - `date`: `dimensions: ["date"]`

   خروجی‌ها را در یک فایل JSON خارج از مخزن در قالب بسته (Bundle) ذخیره کنید (قالب خام پایه با کلیدهای `d28:total`, `d28:query`, `d28:page`, `d28:date` نیز پشتیبانی می‌شود):
   ```json
   {
     "property": "sc-domain:jpciran.com",
     "collectedAt": "2026-12-29",
     "total": { "rows": [] },
     "query": { "rows": [] },
     "page": { "rows": [] },
     "date": { "rows": [], "metadata": { "firstIncompleteDate": "2026-12-28" } }
   }
   ```

2. **وضعیت ایندکس (`inspect_url`) برای هر آدرس در `sitemap.xml`:**
   برای هر یک از ۱۱۱ آدرس موجود در `sitemap.xml`، متد `inspect_url` را با `siteUrl: "sc-domain:jpciran.com"` و `inspectionUrl: "<URL>"` فراخوانی کنید (سهمیه روزانه API حدود ۲۰۰۰ درخواست در روز است) و خروجی را خارج از مخزن در قالب زیر ذخیره کنید (قالب لیست خام `[{"u": "...", "r": {"inspectionResult": {...}}}]` نیز پشتیبانی می‌شود):
   ```json
   {
     "property": "sc-domain:jpciran.com",
     "collectedAt": "2026-12-29",
     "results": [
       { "url": "https://jpciran.com/", "inspectionResult": { "indexStatusResult": {} } }
     ]
   }
   ```

3. **تولید گزارش هفتگی:**
```bash
python3 scripts/weekly-report.py \
  --baseline-gsc /path/outside/repo/gsc-baseline.json \
  --baseline-inspection /path/outside/repo/inspection-baseline.json \
  --baseline-date 2026-12-29 \
  --current-gsc /path/outside/repo/gsc-current.json \
  --current-inspection /path/outside/repo/inspection-current.json \
  --current-date 2027-01-05 \
  --leads /path/outside/repo/leads-log.csv \
  --out /path/outside/repo/WEEKLY-REPORT.md
```

مقادیر مجاز ستون `channel` در فایل دستی استعلام: `whatsapp`, `phone`, `email`, `telegram`, `in_person`, `other`.
مقادیر مجاز ستون `status`: `new`, `quoted`, `won`, `lost`, `no_stock`, `spam_or_test`.

