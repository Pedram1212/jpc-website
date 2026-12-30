"""
Multi-Level Catalog Templates:
- Main Catalog Hub: `/products/index.html` (`depth=1`, `base_prefix="../"`)
- 8 Category Pages: `/products/<category-slug>/index.html` (`depth=2`, `base_prefix="../../"`)
- 4 Brand Pages: `/brands/<brand-slug>/index.html` (`depth=2`, `base_prefix="../../"`)
- 30 Product Family / Series Pages: `/series/<family-slug>/index.html` (`depth=2`, `base_prefix="../../"`)
"""

from .common import (
    SITE_DOMAIN,
    build_b2b_bom_callout,
    build_base_jsonld_graph,
    esc,
    get_schematic_svg,
    render_full_html_page,
)
from .commercial_content import get_commercial_section
from .product_page import get_product_slug

# ---------------------------------------------------------------------------
# 8 Required Category Pages Specification (`/products/<slug>/`)
# ---------------------------------------------------------------------------
CATEGORY_PAGES_SPEC = [
    {
        "slug": "pneumatic-cylinders",
        "uiCategory": "cylinders",
        "h1Fa": "جک و سیلندر پنوماتیک صنعتی (استاندارد ISO 15552، چهارمیل، کامپکت و قلمی)",
        "titleSeo": "جک و سیلندر پنوماتیک صنعتی (ISO 15552، کامپکت و قلمی) | استعلام قیمت JPC و فستو",
        "metaDesc": "کاتالوگ فنی و استعلام قیمت جک و سیلندر پنوماتیک استاندارد ISO 15552، سری DNC، SC، ADVU و MAL برند JPC و ۳۰۰ مدل جک فستو سری DSBC و DSBC-D3 در لاله‌زار تهران.",
        "introFa": "عملگرها و سیلندرهای پنوماتیک قلب حرکتی خطوط تولید، ماشین‌آلات بسته‌بندی و سیستم‌های اتوماسیون صنعتی هستند. در این بخش، مشخصات فنی ۳۰۴ کد جک پنوماتیک شامل خانواده استاندارد ISO 15552 (سری‌های JPC DNC و Festo DSBC / DSBC-D3)، جک‌های چهارمیل مهارشده (JPC SC)، جک‌های کامپکت کورس کوتاه (JPC ADVU) و جک‌های قلمی استوانه‌ای (JPC MAL) با امکان فیلتر بر اساس قطر پیستون (۲۵ تا ۱۲۵ میلی‌متر)، کورس حرکتی و نوع ضربه‌گیر (PPV / PPS) گردآوری شده است.",
        "matchCategoryIds": ["pneumatic-cylinders"],
        "matchFamilies": ["jpc-dnc", "jpc-sc", "jpc-advu", "jpc-mal", "festo-dsbc", "festo-dsbc-d3"],
        "subcategoriesFa": ["جک استاندارد ISO 15552", "جک استاندارد سه‌شیار D3", "جک میله‌کش چهارمیل (SC)", "جک کامپکت (ADVU)", "جک قلمی (MAL)"],
        "faqs": [
            ("تفاوت جک استاندارد ISO 15552 سری DNC/DSBC با جک چهارمیل SC چیست؟", "جک‌های ISO 15552 (مانند JPC DNC و Festo DSBC) بر پایه استاندارد ابعادی مشترک ISO 15552 طراحی می‌شوند و در قطر و کورس یکسان ابعاد نصب مرجع یکسانی دارند، اما پیش از جایگزینی بین‌برندی باید نوع شیار سنسور مگنتی، ضربه‌گیر و جنس آب‌بند با دیتاشیت یا کارشناس JPC تطبیق داده شود؛ در حالی که جک‌های سری SC دارای استاندارد ابعادی چهارمیل آسیایی بوده و فاصله پیچ‌های سر و ته آن‌ها متفاوت است."),
            ("تفاوت ضربه‌گیر PPV و PPS در سیلندرهای پنوماتیک فستو DSBC چیست؟", "در مدل‌های PPVA، ضربه‌گیر انتهای کورس توسط پیچ سوزنی روی کله‌گی قابل تنظیم دستی است؛ اما در مدل‌های PPSA، ضربه‌گیر پنوماتیک به‌صورت خودتنظیم (Self-adjusting) متناسب با سرعت و بار پیستون عمل می‌کند."),
        ],
    },
    {
        "slug": "solenoid-valves",
        "uiCategory": "valves",
        "h1Fa": "شیرهای برقی و کنترل جهت پنوماتیک (۵/۲، ۵/۳ و ۳/۲ تک‌بوبین و دوبوبین)",
        "titleSeo": "شیر برقی پنوماتیک ۵/۲، ۵/۳ و ۳/۲ (JPC، نورگرن V60/V61 و رکسروت) | جلالی پنوماتیک",
        "metaDesc": "مشخصات فنی، معادل‌یابی و استعلام قیمت شیر برقی پنوماتیک 5/2، 5/3 و 3/2 برند JPC (سری 4V210، 4V220، 4V330C)، شیرهای Norgren سری V60/V61/V63 و سیستم جزیره‌ای Rexroth HF03-LG.",
        "introFa": "شیرهای برقی و کنترل جهت پنوماتیک وظیفه هدایت هوای فشرده به پورت‌های رفت و برگشت سیلندرها و عملگرها را بر عهده دارند. این گروه شامل ۴۸ کد شیر کنترل جهت از جمله شیرهای ۵/۲ تک‌بوبین و دوبوبین و ۵/۳ مرکز بسته برند اختصاصی JPC (سری‌های 4V210، 4V220، 4V330C و 3V210)، شیرهای اسپول و پایلوتی Norgren سری‌های V60، V61 و V63 و کدهای مرجع سیستم جزیره‌ای Bosch Rexroth / AVENTICS سری HF03-LG است.",
        "matchCategoryIds": ["directional-control-valves", "valve-manifold-accessories"],
        "matchFamilies": ["jpc-4v210", "jpc-4v220", "jpc-4v330c", "jpc-3v210", "norgren-v60", "norgren-v61", "norgren-v63", "rexroth-hf03-lg"],
        "subcategoriesFa": ["شیر برقی ۵/۲ تک‌بوبین و دوبوبین", "شیر برقی ۵/۳ مرکز بسته و APB", "شیر برقی ۳/۲ نرمال بسته", "شیر کنترل جهت و قطعات سیستم جزیره‌ای HF03-LG"],
        "faqs": [
            ("تفاوت شیر برقی ۵/۲ تک‌بوبین (4V210) با دوبوبین (4V220) چیست؟", "شیر ۵/۲ تک‌بوبین دارای برگشت فنری است و با قطع برق بوبین به حالت اولیه بازمی‌گردد؛ اما شیر ۵/۲ دوبوبین حافظه‌دار (Bistable) است و حتی پس از قطع پالس برق، آخرین وضعیت خود را حفظ می‌کند."),
            ("در استعلام شیرهای Norgren سری V60 و V61 چه پارامتری باید حتماً مشخص شود؟", "علاوه بر سایز پورت (G1/8 در V60 و G1/4 در V61) و آرایش شیر (3/2، 5/2 یا 5/3 APB)، ولتاژ دقیق بوبین (24V DC یا 220V AC) و نوع سوکت باید پیش از نهایی‌سازی سفارش تأیید گردد."),
        ],
    },
    {
        "slug": "air-preparation",
        "uiCategory": "frl-accessories",
        "h1Fa": "واحد مراقبت و آماده‌سازی هوای فشرده (FRL: فیلتر، رگلاتور و روغن‌زن)",
        "titleSeo": "واحد مراقبت پنوماتیک FRL (سری AC4010 برند JPC و Excelon نورگرن BL72/BL73/BL74)",
        "metaDesc": "مرجع تخصصی واحد مراقبت هوای فشرده سه تکه و دو تکه FRL برند JPC مدل AC4010-04-D و سری Excelon نورگرن (BL72، BL73، BL74) در سایزهای G1/4 تا G1/2 با تخلیه اتوماتیک.",
        "introFa": "کیفیت هوای فشرده مهم‌ترین عامل در افزایش طول عمر پکینگ‌های سیلندر و اسپول شیرهای برقی است. واحدهای مراقبت هوا (FRL) شامل فیلتر رطوبت‌گیر، رگلاتور تنظیم فشار و روغن‌زن میکروفوگ در برند اختصاصی JPC (سری AC2010 تا AC4010 با کاسه محافظ فلزی و تخلیه اتوماتیک) و واحدهای ترکیبی Norgren سری Excelon (BL72، BL73 و BL74) در این صفحه دسته‌بندی شده‌اند.",
        "matchCategoryIds": ["air-preparation-frl"],
        "matchFamilies": ["jpc-ac4010", "norgren-bl72", "norgren-bl73", "norgren-bl74"],
        "subcategoriesFa": ["واحد مراقبت ترکیبی FRL با تخلیه اتوماتیک", "ست فیلتر رگولاتور روغن‌زن Norgren Excelon سایز G1/4 تا G1/2"],
        "faqs": [
            ("تفاوت تخلیه اتوماتیک و نیمه‌اتوماتیک در کاسه فیلتر واحد مراقبت چیست؟", "در تخلیه اتوماتیک (پسوند D در JPC AC4010-04-D یا کدهای GA در Norgren BL72)، به محض رسیدن سطح آب تقطیرشده به حد مشخص، شناور داخلی مسیر تخلیه را باز می‌کند؛ در حالی که در مدل دستی/نیمه‌اتوماتیک تخلیه با فشار دادن شیر زیر کاسه یا قطع فشار خط انجام می‌شود."),
            ("دقت فیلتراسیون استاندارد واحد مراقبت پنوماتیک چند میکرون است؟", "برای مصارف عمومی کارگاهی و جک‌ها و شیرهای استاندارد، المان فیلتر ۲۵ یا ۴۰ میکرون و برای ابزار دقیق و شیرهای حساس المان ۵ میکرون استفاده می‌شود."),
        ],
    },
    {
        "slug": "pneumatic-fittings",
        "uiCategory": "frl-accessories",
        "h1Fa": "اتصالات فشاری و رابط‌های پنوماتیک (سری QS فستو، JPC و اتصالات رزوه‌ای)",
        "titleSeo": "اتصالات پنوماتیک فشاری و رزوه‌ای (۱۰۰ کد سری QS فستو و کیت اتصالات JPC)",
        "metaDesc": "کاتالوگ کامل ۱۰۳ کد اتصالات فشاری و رابط شیلنگ پنوماتیک شامل سری‌های QS، QSS، QSSF، QSC، QSH، QSL-H و QSLV فستو (Festo) و اتصالات برنجی برند JPC.",
        "introFa": "اتصالات سریع فشاری (Push-in Fittings) امکان لوله‌کشی ایمن و بدون نشتی شیلنگ‌های پلی‌اورتان (PU) و پلی‌آمید (PA) را در تابلوهای پنوماتیک فراهم می‌کنند. این بخش شامل بیش از ۱۰۰ کد فنی از خانواده Festo QS (مستقیم، کاهنده، پنلی، زانویی، سه‌راهی و درپوش فشاری در سایزهای ۴ تا ۱۶ میلی‌متر و رزوه‌های G1/8 تا G1/2) به همراه مجموعه اتصالات صنعتی JPC است.",
        "matchCategoryIds": ["pneumatic-fittings", "pneumatic-kits"],
        "matchFamilies": ["jpc-hvff", "festo-qs", "festo-qs-reducing", "festo-qss", "festo-qss-f", "festo-qssf", "festo-qsc", "festo-qs-h", "festo-qsh", "festo-qsl-h", "festo-qslv"],
        "subcategoriesFa": ["رابط مستقیم دوطرفه (QS)", "رابط کاهنده (QS-reducing)", "رابط پنلی و رزوه‌دار (QSS / QSSF)", "زانویی و سه‌راهی فشاری (QSL-H / QSLV)", "درپوش فشاری شیلنگ (QSC)"],
        "faqs": [
            ("نحوه تشخیص سایز شیلنگ مناسب برای اتصالات فشاری سری QS فستو چگونه است؟", "عدد درج‌شده در کد اتصالات فشاری (مانند QS-8 یا QSLV-G1/4-8) همواره نشان‌دهنده قطر خارجی شیلنگ (Outside Diameter - OD) بر حسب میلی‌متر است، نه قطر داخلی شیلنگ."),
            ("نکته مهم درباره تعداد در بسته (Pack Quantity) در سفارش اتصالات فستو چیست؟", "اتصالات سری QS فستو در بسته‌بندی‌های ۱۰، ۲۰، ۵۰ یا ۱۰۰ عددی عرضه می‌شوند؛ پیش از نهایی‌سازی پیش‌فاکتور، واحد شمارش (عدد یا بسته) توسط کارشناسان فروش JPC شفاف‌سازی می‌شود."),
        ],
    },
    {
        "slug": "pneumatic-tubing",
        "uiCategory": "frl-accessories",
        "h1Fa": "شیلنگ‌های پنوماتیک پلی‌اورتان (PU)، پلی‌آمید و رابط‌های بین‌راهی شیلنگ",
        "titleSeo": "شیلنگ پنوماتیک PU و رابط‌های اتصال شیلنگ (سایز ۴ تا ۱۶ میلی‌متر) | JPC Iran",
        "metaDesc": "تأمین و استعلام قیمت شیلنگ پنوماتیک پلی‌اورتان (PU) در سایزهای ۴، ۶، ۸، ۱۰، ۱۲ و ۱۶ میلی‌متر و رابط‌های مستقیم و کاهنده شیلنگ فستو (QS / QSS) و JPC.",
        "introFa": "انتخاب شیلنگ پنوماتیک با قطر خارجی دقیق و تلرانس استاندارد، شرط اصلی آب‌بندی کامل در کولت اتصالات فشاری است. در این بخش، مجموعه شیلنگ‌های پلی‌اورتان (PU) منعطف برند JPC به همراه رابط‌های مستقیم شیلنگ به شیلنگ (QS)، رابط‌های کاهنده سایز شیلنگ (QS-reducing)، رابط‌های پنلی عبوری شیلنگ (QSS) و درپوش‌های مسدودکننده مسیر شیلنگ (QSC) برای سایزهای ۴ تا ۱۶ میلی‌متر ارائه شده است.",
        "matchCategoryIds": ["pneumatic-kits"],
        "matchFamilies": ["jpc-hvff", "festo-qs", "festo-qs-reducing", "festo-qss", "festo-qsc"],
        "subcategoriesFa": ["شیلنگ پلی‌اورتان PU سایز ۴ تا ۱۶ میلی‌متر", "رابط مستقیم دوطرفه شیلنگ (QS)", "رابط کاهنده سایز شیلنگ (QS-reducing)", "درپوش انتهای شیلنگ (QSC)"],
        "faqs": [
            ("چه سایز شیلنگی برای جک‌ها و شیرهای برقی صنعتی مناسب‌تر است؟", "برای جک‌های قطر ۲۵ و ۳۲ میلی‌متر معمولاً شیلنگ ۶ یا ۸ میلی‌متر، برای جک‌های قطر ۴۰ تا ۶۳ میلی‌متر شیلنگ ۸ یا ۱۰ میلی‌متر، و برای جک‌های قطر ۸۰ تا ۱۲۵ میلی‌متر یا خطوط اصلی تغذیه شیلنگ ۱۰، ۱۲ یا ۱۶ میلی‌متر توصیه می‌شود."),
            ("حداکثر فشار کاری مجاز شیلنگ‌های پلی‌اورتان (PU) چقدر است؟", "در دمای محیط ۲۰ درجه سانتی‌گراد، فشار کاری استاندارد شیلنگ‌های PU صنعتی بین ۸ تا ۱۰ بار است و با افزایش دما، فشار مجاز کاری کاهش می‌یابد."),
        ],
    },
    {
        "slug": "flow-control-valves",
        "uiCategory": "frl-accessories",
        "h1Fa": "شیرهای کنترل جریان، فلوکنترل سرسیلندری و بین‌راهی پنوماتیک",
        "titleSeo": "شیر کنترل جریان و فلوکنترل پنوماتیک (سرسیلندری SL و بین‌راهی HVFF/ASC) | JPC",
        "metaDesc": "راهنمای انتخاب و استعلام قیمت شیر کنترل سرعت و جریان پنوماتیک (سری ASC و HVFF برند JPC و اتصالات زانویی و پنلی مرتبط فستو QSLV/QSL-H/QSSF) در لاله‌زار تهران.",
        "introFa": "کنترل دقیق سرعت حرکت پیستون جک‌های پنوماتیک و جلوگیری از کوبش در انتهای کورس، توسط شیرهای کنترل جریان یک‌طرفه (One-way Flow Control Valves) انجام می‌شود. در کاتالوگ آنلاین فعلی، کیت اتصالات و کنترل جریان JPC (مدل JPC-HVFF-ASC-SET) در این بخش آمده است. سری‌های فستو QSLV، QSL-H و QSSF که در کنار آن فهرست شده‌اند اتصال فشاری هستند، نه شیر کنترل جریان.",
        "matchCategoryIds": ["pneumatic-kits"],
        "matchFamilies": ["jpc-hvff", "festo-qslv", "festo-qsl-h", "festo-qssf"],
        "subcategoriesFa": ["کیت کنترل جریان و اتصالات بین‌راهی (JPC-HVFF-ASC-SET)", "زانویی رزوه‌ای (Festo QSLV)", "زانویی شیلنگ (Festo QSL-H)", "رابط پنلی رزوه‌دار (Festo QSSF)"],
        "faqs": [
            ("چرا در جک‌های پنوماتیک دوکاره از روش کنترل خروجی (Meter-Out) استفاده می‌شود؟", "در روش Meter-Out، هوای در حال تخلیه از جلوی پیستون محدود می‌شود؛ این کار یک پشت‌بند هوایی ایجاد کرده و حرکت پیستون را حتی در برابر تغییرات ناگهانی بار کاملاً یکنواخت و بدون پرش (Stick-Slip) نگه می‌دارد."),
            ("آیا امکان سفارش جداگانه فلوکنترل‌های سری SL و ASC از مجموعه JPC وجود دارد؟", "بله؛ کد JPC-HVFF-ASC-SET نماینده خانواده اتصالات و کنترل جریان JPC است و هر یک از سایزها (M5 تا G1/2 و شیلنگ ۴ تا ۱۲ میلی‌متر) به‌صورت مجزا در سبد استعلام قابل سفارش هستند."),
        ],
    },
    {
        "slug": "pressure-regulators",
        "uiCategory": "frl-accessories",
        "h1Fa": "رگلاتورهای فشار، فیلتر رگلاتور و واحدهای تثبیت فشار پنوماتیک",
        "titleSeo": "رگلاتور فشار هوا و فیلتر رگلاتور پنوماتیک (JPC و Norgren Excelon) | استعلام قیمت",
        "metaDesc": "بررسی مشخصات و استعلام قیمت رگلاتور فشار و فیلتر رگلاتور در واحدهای مراقبت ترکیبی JPC (سری AC4010) و Norgren Excelon (BL72، BL73، BL74) در سایزهای G1/4 تا G1/2.",
        "introFa": "تثبیت فشار کاری مدار پنوماتیک در مقدار بهینه (معمولاً ۶ بار) علاوه بر جلوگیری از آسیب به قطعات و پکینگ‌ها، مصرف انرژی کمپرسور را به شکل چشمگیری کاهش می‌دهد. در این بخش، واحدهای فیلتر رگلاتور و مجموعه‌های تنظیم فشار JPC و سری‌های صنعتی Norgren Excelon در سایزهای G1/4، G3/8 و G1/2 همراه با راهنمای انتخاب ارائه شده‌اند.",
        "matchCategoryIds": ["air-preparation-frl"],
        "matchFamilies": ["jpc-ac4010", "norgren-bl72", "norgren-bl73", "norgren-bl74"],
        "subcategoriesFa": ["فیلتر رگلاتور و روغن‌زن سایز G1/4 (BL72)", "فیلتر رگلاتور و روغن‌زن سایز G3/8 (BL73)", "فیلتر رگلاتور و روغن‌زن سایز G1/2 (AC4010 / BL74)"],
        "faqs": [
            ("منظور از رگلاتور فشار نوع Relieving (تخلیه‌دار) چیست؟", "در رگلاتورهای Relieving، اگر شما فشار تنظیمی را از مثلاً ۷ بار به ۵ بار کاهش دهید، فشار اضافی حبس‌شده در خط خروجی (Downstream) به‌صورت خودکار از سوراخ تخلیه رگلاتور به اتمسفر آزاد می‌شود تا فشار خط بلافاصله به ۵ بار برسد."),
            ("فشار کاری پیشنهادی برای اکثر شیرها و جک‌های پنوماتیک صنعتی چند بار است؟", "اکثر تجهیزات استاندارد پنوماتیک برای عملکرد بهینه در فشار ۶ بار (0.6 MPa) طراحی شده‌اند؛ بالا بردن غیرضروری فشار به ۸ یا ۱۰ بار تنها استهلاک آب‌بندها و مصرف هوای فشرده را افزایش می‌دهد."),
        ],
    },
    {
        "slug": "silencers-exhaust",
        "uiCategory": "frl-accessories",
        "h1Fa": "صداخفه‌کن (سایلنسر) برنزی و اگزوز تخلیه شیرهای برقی پنوماتیک",
        "titleSeo": "سایلنسر و صداخفه‌کن برنزی پنوماتیک (سری T40 نورگرن و JPC) | سایز G1/8 تا G1/2",
        "metaDesc": "کاتالوگ فنی و استعلام قیمت صداخفه‌کن و سایلنسر برنزی پنوماتیک Norgren سری T40 (رزوه G و R از ۱/۸ تا ۱/۲ اینچ) و سایلنسرهای شیر برقی JPC جهت کاهش صدای تخلیه.",
        "introFa": "نصب صداخفه‌کن (Pneumatic Silencer / Exhaust Muffler) روی پورت‌های تخلیه (R و S) شیرهای برقی پنوماتیک علاوه بر کاهش تراز صوتی کارگاه به زیر حد مجاز بهداشت حرفه‌ای، از ورود گردوغبار و براده‌های محیط به داخل اسپول شیر جلوگیری می‌کند. این بخش شامل ۸ مدل سایلنسر برنزی متخلخل (Sintered Bronze) برند Norgren سری T40 با رزوه‌های موازی (G1/8 تا G1/2) و مخروطی (R1/8 تا R1/2) است.",
        "matchCategoryIds": ["silencers-exhaust"],
        "matchFamilies": ["norgren-t40", "jpc-hvff"],
        "subcategoriesFa": ["سایلنسر برنزی رزوه موازی BSPP (T40C - G1/8–G1/2)", "سایلنسر برنزی رزوه مخروطی BSPT (T40B - R1/8–R1/2)"],
        "faqs": [
            ("تفاوت سایلنسرهای سری T40C و T40B نورگرن در چیست؟", "مدل‌های T40C دارای رزوه موازی استاندارد ISO 228-1 (G1/8 تا G1/2) هستند، در حالی که مدل‌های T40B دارای رزوه مخروطی استاندارد ISO 7-1 (R1/8 تا R1/2) می‌باشند."),
            ("چرا گرفتگی سایلنسرهای برنزی باعث کند شدن حرکت جک پنوماتیک می‌شود؟", "انباشته شدن ذرات روغن و گردوغبار در منافذ برنز متخلخل باعث ایجاد فشار برگشتی (Back-pressure) در پورت تخلیه شیر برقی شده و سرعت تخلیه هوای جک را کاهش می‌دهد؛ لذا شست‌وشو یا تعویض دوره‌ای سایلنسرها ضروری است."),
        ],
    },
]


def render_product_summary_card(p: dict, base_prefix: str) -> str:
    """
    Render a rich product card for catalog/category/brand/series grids.
    If the product is `published`, includes a direct crawlable link to `/product/<slug>/index.html`.
    """
    is_jpc = p["brand"] == "JPC"
    is_pub = p["publicationStatus"] == "published"
    p_slug = get_product_slug(p)
    pdp_href = f"/product/{esc(p_slug)}/" if is_pub else ""
    svg_markup = get_schematic_svg(p.get("schematicType", "cylinder-iso"))
    ta = p.get("technicalAttributes", {})

    third_val = (
        f"{ta.get('boreMm')}×{ta.get('strokeMm')} mm ({ta.get('cushioning') or 'ISO'})"
        if (ta.get("boreMm") and ta.get("strokeMm"))
        else (ta.get("valveFunction") or (f"شیلنگ {ta.get('tubeOdMm')} mm" if ta.get("tubeOdMm") else p["subCategory"]))
    )

    title_inner = (
        f'<a href="{pdp_href}" style="color: inherit; text-decoration: none;">{esc(p["titleFa"])}</a>'
        if is_pub
        else esc(p["titleFa"])
    )

    detail_action_html = (
        f'<a href="{pdp_href}" class="product-pdf-link" style="font-weight: 800; color: #087F8C;">مشاهده صفحه تخصصی محصول ←</a>'
        if is_pub
        else f'<button type="button" class="product-pdf-link js-spec-trigger" data-id="{esc(p["id"])}">مشاهده جدول مشخصات سریع ←</button>'
    )

    return f"""          <article class="product-card {'is-jpc-brand' if is_jpc else ''}" id="card-{esc(p['id'])}" data-product-id="{esc(p['id'])}">
            <div>
              <div class="product-card-top">
                <span class="brand-badge {'badge-jpc' if is_jpc else 'badge-euro'}">{esc(p['brandFa'])}</span>
                <span class="status-badge {'status-available' if is_jpc else 'status-inquiry'}">{esc(p['availabilityFa'])}</span>
              </div>

              <div class="product-schematic-box">
                <div class="schematic-svg-wrap">
                  {svg_markup}
                </div>
                <div class="schematic-meta">
                  <div class="product-code-row">
                    <button type="button" class="copy-code-btn js-copy-btn" data-copy="{esc(p['modelCode'])}" title="کپی کد فنی">
                      <span>کپی</span>
                    </button>
                    <span class="product-code-pill" dir="ltr">{esc(p['modelCode'])}</span>
                  </div>
                  <span class="product-cat-label">{esc(p['subCategory'])}</span>
                </div>
              </div>

              <div class="product-card-body">
                <h3 class="product-title-fa">{title_inner}</h3>
                <div class="product-specs-table">
                  <div class="spec-cell">
                    <span class="spec-key">سایز پورت / اتصال</span>
                    <span class="spec-val mono" dir="ltr">{esc(p['portSize'])}</span>
                  </div>
                  <div class="spec-cell">
                    <span class="spec-key">فشار کاری</span>
                    <span class="spec-val mono" dir="ltr">{esc(p['pressureRange'])}</span>
                  </div>
                  <div class="spec-cell spec-cell-wide">
                    <span class="spec-key">مشخصه کلیدی / سری</span>
                    <span class="spec-val">{esc(third_val)}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="product-card-footer">
              <div class="product-card-actions">
                <button type="button" class="btn btn-amber btn-sm js-quote-trigger" data-id="{esc(p['id'])}">
                  درخواست استعلام قیمت
                </button>
                <button type="button" class="btn btn-rfq-add btn-sm js-add-rfq-btn" data-id="{esc(p['id'])}">
                  + افزودن به لیست استعلام
                </button>
              </div>
              <div class="product-sub-links">
                {detail_action_html}
                <a href="/series/{esc(p['familyId'])}/" class="product-pdf-link">
                  سری <span dir="ltr" class="mono">{esc(p['family'])}</span>
                </a>
              </div>
            </div>
          </article>"""


def render_main_catalog_hub(all_products: list, families: list, manufacturers: list) -> str:
    """
    Generate `/products/index.html` (`depth=1`, `base_prefix="../"`).
    """
    base_prefix = "../"
    canonical_url = f"{SITE_DOMAIN}/products/"
    published_products = [p for p in all_products if p["publicationStatus"] == "published"]

    breadcrumbs = [
        ("صفحه اصلی", f"{SITE_DOMAIN}/"),
        ("کاتالوگ جامع محصولات پنوماتیک", canonical_url),
    ]

    item_list_ld = {
        "@type": "ItemList",
        "@id": f"{canonical_url}#catalog-list",
        "name": "کاتالوگ جامع تجهیزات پنوماتیک صنعتی شرکت جلالی پنوماتیک (JPC)",
        "numberOfItems": len(published_products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": f"{SITE_DOMAIN}/product/{get_product_slug(p)}/",
                "name": p["titleFa"],
            }
            for idx, p in enumerate(published_products)
        ],
    }

    jsonld_str = build_base_jsonld_graph(
        canonical_url=canonical_url,
        breadcrumbs=breadcrumbs,
        extra_nodes=[item_list_ld],
    )

    cat_cards_html = "\n".join(
        f"""        <a href="/products/{esc(c['slug'])}/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 12px; padding: 1.15rem; text-decoration: none; color: #10243A; display: flex; flex-direction: column; justify-content: space-between; gap: 0.6rem; transition: border-color 0.2s;">
          <div>
            <span style="font-size: 0.72rem; font-weight: 800; color: #087F8C; background: #E6F4F6; padding: 0.2rem 0.55rem; border-radius: 999px;">گروه تخصصی</span>
            <h3 style="font-size: 0.98rem; font-weight: 800; color: #10243A; margin: 0.5rem 0 0.35rem;">{esc(c['h1Fa'].split('(')[0].strip())}</h3>
            <p style="font-size: 0.8rem; color: #475569; line-height: 1.7; margin: 0;">{esc(c['metaDesc'][:115])}...</p>
          </div>
          <span style="font-size: 0.8rem; font-weight: 800; color: #087F8C;">مشاهده محصولات گروه ←</span>
        </a>"""
        for c in CATEGORY_PAGES_SPEC
    )

    brand_cards_html = "\n".join(
        f"""        <a href="/brands/{esc(m['id'])}/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 12px; padding: 1.15rem; text-decoration: none; color: #10243A;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.45rem;">
            <strong style="font-size: 1rem; color: #10243A;">{esc(m['nameFa'])}</strong>
            <span class="mono" dir="ltr" style="font-size: 0.76rem; color: #087F8C; font-weight: 800;">{esc(m['code'])}</span>
          </div>
          <p style="font-size: 0.78rem; color: #475569; line-height: 1.7; margin: 0;">{esc(m['disclaimerFa'])}</p>
        </a>"""
        for m in manufacturers
    )

    series_pills_html = "\n".join(
        f"""        <a href="/series/{esc(f['id'])}/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.55rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; display: flex; justify-content: space-between; align-items: center; gap: 0.5rem;">
          <span><strong>{esc(f['brand'])}</strong> · سری <span dir="ltr" class="mono" style="color:#087F8C; font-weight:800;">{esc(f['code'])}</span></span>
          <span class="mono" dir="ltr" style="font-size: 0.74rem; background: #E2E8F0; padding: 0.12rem 0.45rem; border-radius: 999px;">{f['skuCount']} SKU</span>
        </a>"""
        for f in families
    )

    ssr_cards_html = "\n".join(render_product_summary_card(p, base_prefix) for p in published_products)

    main_html = f"""
    <nav aria-label="مسیر راهنما (Breadcrumb)" style="background: #F1F5F9; border-bottom: 1px solid #E1E7EE; padding: 0.75rem 0; font-size: 0.82rem;">
      <div class="container" style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; color: #475569;">
        <a href="/" style="color: #087F8C; font-weight: 700;">صفحه اصلی</a>
        <span aria-hidden="true">←</span>
        <strong style="color: #10243A;">کاتالوگ جامع محصولات پنوماتیک (۵۰۰ کد فنی)</strong>
      </div>
    </nav>

    <section class="section" style="background: linear-gradient(135deg, #10243A 0%, #19344F 100%); color: #FFFFFF; padding: 2.5rem 0;">
      <div class="container">
        <span style="display: inline-block; background: rgba(8,127,140,0.28); color: #38BDF8; font-size: 0.78rem; font-weight: 800; padding: 0.3rem 0.75rem; border-radius: 999px; margin-bottom: 0.75rem;">
          بانک اطلاعات فنی ۵۰۰ تجهیز پنوماتیک صنعتی · {len(published_products)} مدل منتخب + {len(all_products) - len(published_products)} ردیف جستجوی فنی
        </span>
        <h1 style="font-size: clamp(1.45rem, 3.5vw, 2.15rem); font-weight: 900; color: #FFFFFF; margin-bottom: 0.65rem;">
          کاتالوگ جامع محصولات و کدهای فنی شرکت جلالی پنوماتیک (JPC)
        </h1>
        <p style="font-size: 0.95rem; color: #CBD5E1; max-width: 820px; line-height: 1.85; margin-bottom: 1.25rem;">
          جستجوی دقیق بر اساس کد مدل سازنده (<span dir="ltr" class="mono">DSBC-32-100-PPVA-N3</span>، <span dir="ltr" class="mono">JPC-4V210-08-24DC</span>، <span dir="ltr" class="mono">V61B513A-A213JB</span>)، شماره سفارش (<span dir="ltr" class="mono">1376426</span>)، قطر پیستون، کورس و سایز رزوه با امکان افزودن مستقیم به سبد استعلام چندقلمی (RFQ).
        </p>

        <!-- 8-TIER SEARCH BAR -->
        <div id="primary-tech-search-hub" class="catalog-search-hub-card">
          <form id="hero-quick-search-form" class="catalog-hero-search-form" role="search" aria-label="جستجوی کد فنی در ۵۰۰ تجهیز کاتالوگ">
            <label for="hero-quick-search-input" class="sr-only">جستجوی کد فنی، شماره سفارش یا مشخصات پنوماتیک</label>
            <input
              type="search"
              id="hero-quick-search-input"
              class="form-input catalog-hero-search-input"
              placeholder="جستجوی کد فنی (مثلاً DSBC-32-100، 1376426، 4V210-08، V61B513A، QS-8، جک قطر ۶۳)..."
              autocomplete="off"
              aria-autocomplete="list"
              aria-controls="hero-tech-autocomplete"
              aria-expanded="false"
            />
            <div class="catalog-hero-search-actions">
              <button type="submit" class="btn btn-amber catalog-hero-search-submit">جستجو در ۵۰۰ کد فنی</button>
              <button type="button" id="hero-quick-search-clear" class="btn btn-outline-tech btn-sm catalog-hero-search-clear" aria-label="پاک کردن جستجو">پاکسازی</button>
            </div>
          </form>
          <div id="hero-tech-autocomplete" class="tech-autocomplete-panel" role="listbox" aria-label="پیشنهادهای کد فنی"></div>
        </div>
      </div>
    </section>

    <!-- 8 CATEGORY DIRECTORIES -->
    <section class="section" style="padding: 2.25rem 0 1rem;">
      <div class="container">
        <div class="section-header" style="margin-bottom: 1.25rem;">
          <span class="section-eyebrow">مرور مهندسی بر اساس گروه کالایی</span>
          <h2 class="section-title">۸ گروه تخصصی تجهیزات پنوماتیک صنعتی</h2>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem;">
{cat_cards_html}
        </div>
      </div>
    </section>

    <!-- 4 BRAND PAGES -->
    <section class="section" style="padding: 1.5rem 0;">
      <div class="container">
        <div class="section-header" style="margin-bottom: 1.15rem;">
          <span class="section-eyebrow">تفکیک شفاف برند اختصاصی، تأمین بین‌المللی و نمایه کدهای تاریخی</span>
          <h2 class="section-title">مرور کاتالوگ بر اساس برند و سازنده</h2>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem;">
{brand_cards_html}
        </div>
      </div>
    </section>

    <!-- 30 PRODUCT SERIES / FAMILIES -->
    <section class="section" style="padding: 1.5rem 0;">
      <div class="container">
        <div class="section-header" style="margin-bottom: 1.15rem;">
          <span class="section-eyebrow">۳۰ خانواده و سری استاندارد پنوماتیک</span>
          <h2 class="section-title">مرور سریع سری‌های فنی (Product Families &amp; Series)</h2>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.65rem;">
{series_pills_html}
        </div>
      </div>
    </section>

    <!-- ENGINEERING COMPARISON & CROSS-REFERENCE GUIDES (/compare/) -->
    <section class="section" style="padding: 1.25rem 0;">
      <div class="container">
        <div style="background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 14px; padding: 1.25rem 1.4rem;">
          <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; margin-bottom: 0.9rem;">
            <div>
              <span class="section-eyebrow">مرجع مهندسی معادل‌یابی و مقایسه فنی (GEO / B2B)</span>
              <h2 style="font-size: 1.12rem; font-weight: 800; color: #10243A; margin: 0.2rem 0 0;">راهنماهای تخصصی مقایسه و جایگزینی قطعات اروپایی با JPC</h2>
            </div>
            <a href="/compare/" class="btn btn-outline-tech btn-sm">مشاهده مرکز معادل‌یابی و مقایسه فنی ←</a>
          </div>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.65rem;">
            <a href="/compare/festo-dsbc-vs-iso-15552-cylinders/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.65rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">مقایسه جک Festo DSBC با استاندارد ISO 15552 (JPC DNC) ←</a>
            <a href="/compare/festo-mfh-vs-jpc-4v-solenoid-valves/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.65rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">مقایسه شیر برقی Festo MFH با سری JPC 4V210 / 4V220 ←</a>
            <a href="/compare/festo-vuvg-vs-compact-manifold-valves/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.65rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">مقایسه شیر کامپکت Festo VUVG با شیرهای منیفولدی ←</a>
            <a href="/compare/festo-ms-vs-jpc-frl-air-preparation/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.65rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">مقایسه واحد مراقبت Festo MS با سری JPC AC4010 ←</a>
            <a href="/compare/rexroth-aventics-hf03-lg-0820055051-replacement/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.65rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">راهنمای جایگزینی Rexroth / AVENTICS HF03-LG (0820055051) ←</a>
          </div>
        </div>
      </div>
    </section>

    <!-- INTERACTIVE FILTERABLE 500-PRODUCT CATALOG GRID -->
    <section class="section" id="catalog" style="padding: 2rem 0;">
      <div class="container">
        <div class="section-header" style="margin-bottom: 1.25rem;">
          <span class="section-eyebrow">فیلتر زنده و افزودن به سبد استعلام (RFQ)</span>
          <h2 class="section-title">لیست محصولات منتخب و بانک جستجوی ۵۰۰ کد فنی</h2>
        </div>

        <div class="catalog-controls" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 12px; padding: 1.15rem; margin-bottom: 1.25rem;">
          <div style="display: flex; flex-wrap: wrap; gap: 0.75rem; justify-content: space-between; align-items: center; margin-bottom: 0.85rem;">
            <div class="filter-pills-group" role="group" aria-label="فیلتر دسته کالایی" style="display: flex; flex-wrap: wrap; gap: 0.45rem;">
              <button type="button" class="filter-pill active" data-category-filter="all">همه دسته‌ها (۵۰۰)</button>
              <button type="button" class="filter-pill" data-category-filter="cylinders">جک و سیلندر (۳۰۴)</button>
              <button type="button" class="filter-pill" data-category-filter="valves">شیر برقی و کنترل جهت (۴۸)</button>
              <button type="button" class="filter-pill" data-category-filter="frl-accessories">واحد مراقبت، اتصالات و جانبی (۱۴۸)</button>
            </div>
            <div class="filter-pills-group" role="group" aria-label="فیلتر برند" style="display: flex; flex-wrap: wrap; gap: 0.45rem;">
              <button type="button" class="filter-pill active" data-brand-filter="all">همه برندها</button>
              <button type="button" class="filter-pill" data-brand-filter="JPC">JPC (۱۰)</button>
              <button type="button" class="filter-pill" data-brand-filter="Festo">Festo (۴۰۰)</button>
              <button type="button" class="filter-pill" data-brand-filter="Norgren">Norgren (۵۵)</button>
              <button type="button" class="filter-pill" data-brand-filter="Bosch Rexroth">Bosch Rexroth / AVENTICS (۳۵)</button>
            </div>
          </div>

          <div style="display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; justify-content: space-between;">
            <div style="flex: 1; min-width: 240px; position: relative;">
              <label for="catalog-search-input" class="sr-only">فیلتر فوری کد فنی یا مشخصات</label>
              <input
                type="search"
                id="catalog-search-input"
                class="form-input"
                placeholder="فیلتر فوری کد مدل، شماره سفارش، قطر پیستون، سایز پورت..."
              />
              <button type="button" id="search-clear-btn" class="search-clear-btn" aria-label="پاک کردن">✕</button>
            </div>
            <div id="catalog-result-counter" style="font-size: 0.85rem; color: #475569;">
              نمایش <strong>{len(published_products)}</strong> مدل منتخب از <strong>500</strong> تجهیز کاتالوگ
            </div>
          </div>
        </div>

        <div class="products-grid" id="catalog-products-grid">
{ssr_cards_html}
        </div>
      </div>
    </section>
"""

    return render_full_html_page(
        title="کاتالوگ جامع محصولات پنوماتیک صنعتی (۵۰۰ کد فنی JPC، فستو، نورگرن و رکسروت)",
        meta_description="مرجع جستجوی فنی و استعلام قیمت ۵۰۰ تجهیز پنوماتیک صنعتی شامل جک ISO 15552 فستو DSBC، شیر برقی JPC و نورگرن V60/V61، واحد مراقبت هوا و اتصالات QS در لاله‌زار تهران.",
        canonical_url=canonical_url,
        base_prefix=base_prefix,
        active_section="products",
        jsonld_str=jsonld_str,
        main_html=main_html,
        page_category_attr="all",
    )


def render_category_directory_page(cat_spec: dict, all_products: list, families: list) -> str:
    """
    Generate `/products/<cat-slug>/index.html` (`depth=2`, `base_prefix="../../"`).
    """
    base_prefix = "../../"
    slug = cat_spec["slug"]
    canonical_url = f"{SITE_DOMAIN}/products/{slug}/"

    matching_all = [
        p for p in all_products
        if p["categoryId"] in cat_spec["matchCategoryIds"] or p["familyId"] in cat_spec["matchFamilies"]
    ]
    matching_pub = [p for p in matching_all if p["publicationStatus"] == "published"]
    display_products = matching_pub if matching_pub else matching_all[:12]

    matching_families = [
        f for f in families
        if f["id"] in cat_spec["matchFamilies"] or f["categoryId"] in cat_spec["matchCategoryIds"]
    ]

    breadcrumbs = [
        ("صفحه اصلی", f"{SITE_DOMAIN}/"),
        ("محصولات", f"{SITE_DOMAIN}/products/"),
        (cat_spec["h1Fa"].split("(")[0].strip(), canonical_url),
    ]

    faq_ld = {
        "@type": "FAQPage",
        "@id": f"{canonical_url}#faq",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in cat_spec["faqs"]
        ],
    }

    item_list_ld = {
        "@type": "ItemList",
        "@id": f"{canonical_url}#itemlist",
        "name": cat_spec["h1Fa"],
        "numberOfItems": len(display_products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": (
                    f"{SITE_DOMAIN}/product/{get_product_slug(p)}/"
                    if p["publicationStatus"] == "published"
                    else f"{SITE_DOMAIN}/series/{p['familyId']}/"
                ),
                "name": p["titleFa"],
            }
            for idx, p in enumerate(display_products)
        ],
    }

    jsonld_str = build_base_jsonld_graph(
        canonical_url=canonical_url,
        breadcrumbs=breadcrumbs,
        extra_nodes=[item_list_ld, faq_ld],
    )

    subcat_badges = "\n".join(
        f'<span style="background: #F1F5F9; border: 1px solid #CBD5E1; color: #1E293B; font-size: 0.78rem; font-weight: 700; padding: 0.3rem 0.7rem; border-radius: 999px;">{esc(sc)}</span>'
        for sc in cat_spec["subcategoriesFa"]
    )

    family_links_html = "\n".join(
        f"""        <a href="/series/{esc(f['id'])}/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.9rem 1rem; text-decoration: none; color: #10243A; display: flex; justify-content: space-between; align-items: center;">
          <div>
            <strong style="font-size: 0.9rem; color: #10243A;">سری <span dir="ltr" class="mono" style="color: #087F8C;">{esc(f['code'])}</span> ({esc(f['brand'])})</strong>
            <div style="font-size: 0.76rem; color: #64748B; margin-top: 0.15rem;">{esc(f['titleFa'])}</div>
          </div>
          <span class="mono" dir="ltr" style="font-size: 0.75rem; font-weight: 800; color: #087F8C; background: #E6F4F6; padding: 0.2rem 0.55rem; border-radius: 999px;">{f['skuCount']} کد ←</span>
        </a>"""
        for f in matching_families
    )

    cards_html = "\n".join(render_product_summary_card(p, base_prefix) for p in display_products)

    faqs_html = "\n".join(
        f"""        <details class="faq-item" {'open' if idx == 0 else ''} style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 10px; padding: 1rem 1.15rem; margin-bottom: 0.75rem;">
          <summary style="font-weight: 800; color: #10243A; cursor: pointer; font-size: 0.94rem;">{esc(q)}</summary>
          <p style="margin-top: 0.65rem; font-size: 0.87rem; color: #475569; line-height: 1.85;">{esc(a)}</p>
        </details>"""
        for idx, (q, a) in enumerate(cat_spec["faqs"])
    )

    other_cats_html = "\n".join(
        f'<a href="/products/{esc(c["slug"])}/" class="btn btn-outline-tech btn-xs">{esc(c["h1Fa"].split("(")[0].strip())}</a>'
        for c in CATEGORY_PAGES_SPEC
        if c["slug"] != slug
    )

    main_html = f"""
    <nav aria-label="مسیر راهنما (Breadcrumb)" style="background: #F1F5F9; border-bottom: 1px solid #E1E7EE; padding: 0.75rem 0; font-size: 0.82rem;">
      <div class="container" style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; color: #475569;">
        <a href="/" style="color: #087F8C; font-weight: 700;">صفحه اصلی</a>
        <span aria-hidden="true">←</span>
        <a href="/products/" style="color: #087F8C; font-weight: 700;">محصولات</a>
        <span aria-hidden="true">←</span>
        <strong style="color: #10243A;">{esc(cat_spec['h1Fa'].split('(')[0].strip())}</strong>
      </div>
    </nav>

    <section class="section" style="background: #FFFFFF; border-bottom: 1px solid #E1E7EE; padding: 2.25rem 0;">
      <div class="container">
        <span class="section-eyebrow">گروه تخصصی محصولات پنوماتیک · بانک اطلاعات فنی JPC</span>
        <h1 style="font-size: clamp(1.35rem, 3.2vw, 1.95rem); font-weight: 900; color: #10243A; margin: 0.35rem 0 0.75rem;">
          {esc(cat_spec['h1Fa'])}
        </h1>
        <p style="font-size: 0.92rem; color: #334155; line-height: 1.9; max-width: 900px; margin-bottom: 1rem;">
          {esc(cat_spec['introFa'])}
        </p>
        <div style="display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 1rem;">
{subcat_badges}
        </div>
        <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
          {other_cats_html}
        </div>
      </div>
    </section>

    <section class="section" style="padding: 1.75rem 0 0.75rem;">
      <div class="container">
        <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin-bottom: 0.9rem;">
          خانواده‌ها و سری‌های فنی مرتبط در این گروه ({len(matching_families)} سری · {len(matching_all)} کد فنی)
        </h2>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.85rem;">
{family_links_html}
        </div>
      </div>
    </section>

    <section class="section" style="padding: 1.75rem 0;">
      <div class="container">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1.1rem;">
          <div>
            <span class="section-eyebrow">مدل‌های شاخص و پرکاربرد صنعتی</span>
            <h2 style="font-size: 1.2rem; font-weight: 800; color: #10243A; margin-top: 0.2rem;">
              فهرست محصولات منتخب این گروه کالایی
            </h2>
          </div>
          <a href="/products/" class="btn btn-outline-tech btn-sm">
            جستجو در کل ۵۰۰ کد فنی کاتالوگ ←
          </a>
        </div>
        <div class="products-grid">
{cards_html}
        </div>
      </div>
    </section>
{get_commercial_section(f"/products/{slug}/")}
    <section class="section" style="padding: 1rem 0 2.25rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.25rem, 3vw, 1.85rem);">
          <span class="section-eyebrow">راهنمای فنی و پرسش‌های متداول</span>
          <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin: 0.25rem 0 1rem;">
            نکات مهندسی در انتخاب {esc(cat_spec['h1Fa'].split('(')[0].strip())}
          </h2>
{faqs_html}
        </div>
      </div>
    </section>
"""

    return render_full_html_page(
        title=cat_spec["titleSeo"],
        meta_description=cat_spec["metaDesc"],
        canonical_url=canonical_url,
        base_prefix=base_prefix,
        active_section=cat_spec["uiCategory"],
        jsonld_str=jsonld_str,
        main_html=main_html,
        page_category_attr=cat_spec["uiCategory"],
    )


def render_brand_page(brand_meta: dict, all_products: list, families: list) -> str:
    """
    Generate `/brands/<brand-slug>/index.html` (`depth=2`, `base_prefix="../../"`).
    Explicitly states brand role & legal attribution (including historical Rexroth/AVENTICS legacy notice).
    """
    base_prefix = "../../"
    brand_id = brand_meta["id"]
    canonical_url = f"{SITE_DOMAIN}/brands/{brand_id}/"

    brand_products = [p for p in all_products if p["manufacturerId"] == brand_id]
    brand_published = [p for p in brand_products if p["publicationStatus"] == "published"]
    brand_families = [f for f in families if f["manufacturerId"] == brand_id]

    breadcrumbs = [
        ("صفحه اصلی", f"{SITE_DOMAIN}/"),
        ("محصولات", f"{SITE_DOMAIN}/products/"),
        (f"برند {brand_meta['nameFa']}", canonical_url),
    ]

    item_list_ld = {
        "@type": "ItemList",
        "@id": f"{canonical_url}#itemlist",
        "name": f"کاتالوگ تجهیزات پنوماتیک {brand_meta['nameFa']} در شرکت جلالی پنوماتیک",
        "numberOfItems": len(brand_published),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": f"{SITE_DOMAIN}/product/{get_product_slug(p)}/",
                "name": p["titleFa"],
            }
            for idx, p in enumerate(brand_published)
        ],
    }

    is_festo = brand_id == "festo"

    festo_faqs = [
        (
            "چگونه کد فنی و شماره سفارش (Article No.) جک استاندارد فستو DSBC را پیدا و استعلام کنیم؟",
            "در صفحه سری Festo DSBC (/series/festo-dsbc/) ماتریس ۲۲۸ کد فنی شامل قطرهای ۳۲ تا ۱۲۵ میلی‌متر، کورس ۲۰ تا ۵۰۰ میلی‌متر و شماره سفارش‌های رسمی (مانند 1376426 برای DSBC-32-100-PPVA-N3 و 1376663 برای DSBC-40-200-PPVA-N3) ثبت شده است. کافی است کد یا عکس پلاک را به واتساپ 09121305167 ارسال کنید."
        ),
        (
            "آیا شرکت جلالی پنوماتیک معادل هم‌ابعاد و اقتصادی قطعات فستو را نیز تأمین می‌کند؟",
            "بله؛ علاوه بر تأمین بازرگانی کدهای اصلی Festo، معادل‌های هم‌ابعاد استاندارد ISO 15552 در برند اختصاصی JPC (سری JPC DNC برای جک‌های DSBC/DNC، سری JPC 4V210/4V330C برای شیرهای خطی MFH، و واحد مراقبت JPC AC4010 برای سری MS) با تحویل فوری از لاله‌زار تهران عرضه می‌شوند."
        ),
        (
            "تفاوت اتصالات فشاری Festo QS، QSS، QSSF و QSLV در چیست؟",
            "سری QS رابط مستقیم دوطرفه شیلنگ به شیلنگ (مانند QS-4 و QS-8)، سری QSS رابط پنلی دیواره تابلو (مانند QSS-6)، سری QSSF رابط پنلی رزوه‌دار (مانند QSSF-1/4-8-B) و سری QSLV زانویی گردان رزوه‌ای (مانند QSLV-G1/8-6-100) است."
        ),
        (
            "آیا شرکت جلالی پنوماتیک نماینده انحصاری فستو در ایران است؟",
            "خیر؛ شرکت جلالی پنوماتیک (JPC) با شفافیت کامل به‌عنوان تأمین‌کننده بازرگانی و مرجع مهندسی معادل‌یابی قطعات Festo در لاله‌زار جنوبی تهران فعالیت می‌کند و هیچ‌گونه ادعای نمایندگی رسمی یا انحصاری از Festo SE & Co. KG ندارد."
        ),
    ]

    extra_nodes = [item_list_ld]
    if is_festo:
        extra_nodes.append({
            "@type": "FAQPage",
            "@id": f"{canonical_url}#faq",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in festo_faqs
            ],
        })

    jsonld_str = build_base_jsonld_graph(
        canonical_url=canonical_url,
        breadcrumbs=breadcrumbs,
        extra_nodes=extra_nodes,
    )

    role_badge_map = {
        "proprietary_brand": ("برند تجاری اختصاصی شرکت جلالی پنوماتیک", "#0D9488", "#CCFBF1"),
        "international_sourcing_and_cross_reference": ("تأمین بازرگانی و مرجع معادل‌یابی فنی (بدون ادعای نمایندگی انحصاری)", "#1D4ED8", "#DBEAFE"),
        "historical_legacy_sourcing_reference": ("نمایه کدهای تاریخی جهت شناسایی، تأمین یا جایگزینی مهندسی", "#B45309", "#FEF3C7"),
    }
    r_label, r_color, r_bg = role_badge_map.get(
        brand_meta["sourcingRole"], ("مرجع کاتالوگ فنی", "#475569", "#F1F5F9")
    )

    legacy_banner = ""
    if brand_meta.get("isLegacy"):
        legacy_banner = """
        <div style="margin-top: 1rem; padding: 1rem 1.2rem; background: #FFFBEB; border-right: 4px solid #F28C28; border-radius: 8px; font-size: 0.86rem; color: #92400E; line-height: 1.85;">
          <strong>شفاف‌سازی حقوقی و فنی برند تاریخی (Bosch Rexroth / AVENTICS Legacy Index):</strong>
          بخش پنوماتیک صنعتی Bosch Rexroth در سال‌های گذشته تحت عنوان <strong>Rexroth Pneumatics</strong> و سپس <strong>AVENTICS</strong> فعالیت داشته است. ۳۵ کد فنی درج‌شده در این بخش (از خانواده جزیره شیر <span dir="ltr" class="mono">HF03-LG</span> با پیش‌شماره‌های <span dir="ltr" class="mono">0820...</span> و <span dir="ltr" class="mono">R412...</span>) از کاتالوگ‌های تاریخی استخراج شده‌اند تا مهندسان تعمیر و نگهداری بتوانند قطعات قدیمی خطوط تولید را شناسایی و استعلام نمایند. شرکت جلالی پنوماتیک هیچ‌گونه ادعای نمایندگی رسمی از Bosch Rexroth یا AVENTICS ندارد.
        </div>"""

    families_html = "\n".join(
        f"""        <a href="/series/{esc(f['id'])}/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 10px; padding: 1rem; text-decoration: none; color: #10243A; display: flex; justify-content: space-between; align-items: center;">
          <div>
            <strong style="font-size: 0.95rem; color: #10243A;">سری <span dir="ltr" class="mono" style="color: #087F8C;">{esc(f['code'])}</span></strong>
            <div style="font-size: 0.78rem; color: #64748B; margin-top: 0.2rem;">{esc(f['titleFa'])}</div>
          </div>
          <span class="mono" dir="ltr" style="font-size: 0.76rem; font-weight: 800; color: #087F8C; background: #E6F4F6; padding: 0.22rem 0.6rem; border-radius: 999px;">
            {f['skuCount']} کد فنی ←
          </span>
        </a>"""
        for f in brand_families
    )

    cards_html = "\n".join(render_product_summary_card(p, base_prefix) for p in brand_published)

    festo_rich_blocks = ""
    if is_festo:
        festo_faqs_html = "\n".join(
            f"""        <details class="faq-item" {'open' if idx == 0 else ''} style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 10px; padding: 1rem 1.15rem; margin-bottom: 0.75rem;">
          <summary style="font-weight: 800; color: #10243A; cursor: pointer; font-size: 0.94rem;">{esc(q)}</summary>
          <p style="margin-top: 0.65rem; font-size: 0.87rem; color: #475569; line-height: 1.85;">{esc(a)}</p>
        </details>"""
            for idx, (q, a) in enumerate(festo_faqs)
        )
        festo_bom = build_b2b_bom_callout(
            context_label="کاتالوگ و استعلام قیمت قطعات پنوماتیک فستو (Festo — ۴۰۰ کد فنی)",
            product_id="jpc-dnc-63-200",
            bom_code="FESTO-400-BOM",
        )
        festo_rich_blocks = f"""
    <section class="section" id="festo-quick-answer" style="padding: 1.4rem 0 0.5rem;">
      <div class="container">
        <div style="background: #F0FDF4; border: 1px solid #BBF7D0; border-right: 4px solid #087F8C; border-radius: 12px; padding: 1.25rem 1.45rem;">
          <span style="font-size: 0.78rem; font-weight: 800; color: #087F8C; display: block; margin-bottom: 0.35rem;">⚡ پاسخ سریع مهندسی خرید و معادل‌یابی پنوماتیک فستو (Festo) در ایران</span>
          <p style="font-size: 0.9rem; color: #1E293B; line-height: 1.9; margin: 0 0 0.65rem;">
            در بانک اطلاعات فنی شرکت جلالی پنوماتیک (لاله‌زار جنوبی تهران)، <strong>۴۰۰ کد فنی راستی‌آزمایی‌شده فستو (Festo)</strong> شامل <strong>۲۲۸ کد جک استاندارد ISO 15552 سری DSBC</strong>، <strong>۷۲ کد جک سه‌شیار DSBC-D3</strong> و <strong>۱۰۰ کد اتصالات سریع خانواده QS / QSS / QSSF / QSLV</strong> با شماره سفارش سازنده (Article No.) ساختاردهی شده است. همچنین برای خطوط تولید حساس به هزینه و زمان تحویل، معادل‌های مهندسی هم‌ابعاد در برند اختصاصی JPC (سری DNC، 4V و AC4010) و نورگرن (V60–V63 و BL72–BL74) همزمان در پیش‌فاکتور ارائه می‌گردد.
          </p>
          <div style="display: flex; flex-wrap: wrap; gap: 0.6rem;">
            <a href="/series/festo-dsbc/" class="btn btn-amber btn-sm">ماتریس ۲۲۸ کد جک استاندارد فستو DSBC ←</a>
            <a href="/guides/iso-15552-pneumatic-cylinder-guide/" class="btn btn-outline-tech btn-sm">راهنمای خرید جک ISO 15552</a>
            <a href="/guides/pneumatic-cross-reference-guide/" class="btn btn-outline-tech btn-sm">جدول جامع معادل‌یابی فستو</a>
            <a href="/guides/" class="btn btn-outline-tech btn-sm">مرکز راهنماهای مهندسی (/guides/)</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="festo-guides-hub" style="padding: 1.15rem 0 0.25rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.15rem, 3vw, 1.75rem);">
          <span class="section-eyebrow">راهنماهای تخصصی و صفحات مقایسه فستو (Festo Engineering Guides)</span>
          <h2 style="font-size: 1.16rem; font-weight: 800; color: #10243A; margin: 0.25rem 0 0.9rem;">
            راهنمای انتخاب، کدخوانی و معادل‌یابی سری‌های پرکاربرد فستو (DSBC، VUVG، MFH، MS و QS)
          </h2>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(255px, 1fr)); gap: 0.7rem;">
            <a href="/guides/iso-15552-pneumatic-cylinder-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">📘 راهنمای خرید جک استاندارد ISO 15552 (Festo DSBC و DNC) ←</a>
            <a href="/guides/solenoid-valve-selection-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">⚡ راهنمای انتخاب شیر برقی ۵/۲ و ۵/۳ (VUVG، VUVS، MFH) ←</a>
            <a href="/guides/pneumatic-tubing-fittings-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">🔩 راهنمای شیلنگ PUN و اتصالات سریع Festo QS ←</a>
            <a href="/guides/pneumatic-cross-reference-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">🔄 جدول جامع معادل‌یابی Festo ↔ SMC ↔ Norgren ↔ JPC ←</a>
            <a href="/compare/festo-dsbc-vs-iso-15552-cylinders/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">⚖️ مقایسه فنی جک Festo DSBC با JPC DNC ←</a>
            <a href="/compare/festo-mfh-vs-jpc-4v-solenoid-valves/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">⚖️ مقایسه شیر برقی Festo MFH با JPC 4V ←</a>
            <a href="/compare/festo-vuvg-vs-compact-manifold-valves/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">⚖️ مقایسه شیر کامپکت Festo VUVG با منیفولدی ←</a>
            <a href="/compare/festo-ms-vs-jpc-frl-air-preparation/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem; text-decoration: none; color: #10243A; font-size: 0.84rem; font-weight: 800;">⚖️ مقایسه واحد مراقبت Festo MS با JPC AC4010 ←</a>
          </div>
        </div>
      </div>
    </section>
{festo_bom}"""
        festo_faq_section = f"""
    <section class="section" id="festo-faq" style="padding: 0.5rem 0 2.5rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.2rem, 3vw, 1.8rem);">
          <span class="section-eyebrow">پرسش‌های متداول خرید و معادل‌یابی فستو (Festo FAQ)</span>
          <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin: 0.25rem 0 1rem;">
            سؤالات پرتکرار مهندسان درباره کاتالوگ و استعلام قیمت پنوماتیک فستو
          </h2>
{festo_faqs_html}
        </div>
      </div>
    </section>"""
    else:
        festo_faq_section = ""

    brand_h1 = (
        "فروش و استعلام قیمت قطعات پنوماتیک فستو (Festo) | کاتالوگ ۴۰۰ کد فنی و معادل‌یابی JPC"
        if is_festo
        else f"کاتالوگ تجهیزات پنوماتیک {brand_meta['nameFa']} — مشخصات فنی، استعلام و معادل‌یابی"
    )
    brand_title_seo = (
        "فروش و کاتالوگ پنوماتیک فستو (Festo) | ۴۰۰ کد جک DSBC و اتصالات QS + معادل‌یابی JPC"
        if is_festo
        else (
            f"کاتالوگ پنوماتیک جی پی سی (JPC) — {len(brand_products)} کد فنی | استعلام قیمت و مشخصات"
            if brand_id == "jpc"
            else f"کاتالوگ پنوماتیک {brand_meta['nameFa']} — {len(brand_products)} کد فنی | استعلام و معادل‌یابی JPC"
        )
    )
    brand_meta_desc = (
        "استعلام قیمت، جدول کدخوانی و معادل‌یابی ۴۰۰ کد فنی پنوماتیک فستو (Festo) شامل ۲۲۸ کد جک استاندارد ISO 15552 سری DSBC، ۷۲ کد DSBC-D3 و ۱۰۰ کد اتصالات فشاری QS در لاله‌زار تهران (جلالی پنوماتیک)."
        if is_festo
        else f"مشخصات فنی، سری‌های کاتالوگ و استعلام قیمت تجهیزات پنوماتیک {brand_meta['nameFa']} ({brand_meta['legalAttribution']}) در شرکت جلالی پنوماتیک لاله‌زار تهران."
    )

    main_html = f"""
    <nav aria-label="مسیر راهنما (Breadcrumb)" style="background: #F1F5F9; border-bottom: 1px solid #E1E7EE; padding: 0.75rem 0; font-size: 0.82rem;">
      <div class="container" style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; color: #475569;">
        <a href="/" style="color: #087F8C; font-weight: 700;">صفحه اصلی</a>
        <span aria-hidden="true">←</span>
        <a href="/products/" style="color: #087F8C; font-weight: 700;">محصولات</a>
        <span aria-hidden="true">←</span>
        <strong style="color: #10243A;">برند {esc(brand_meta['nameFa'])}</strong>
      </div>
    </nav>

    <section class="section" style="background: #FFFFFF; border-bottom: 1px solid #E1E7EE; padding: 2.25rem 0;">
      <div class="container">
        <div style="display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; margin-bottom: 0.65rem;">
          <span style="font-size: 0.76rem; font-weight: 800; color: {r_color}; background: {r_bg}; padding: 0.25rem 0.7rem; border-radius: 999px;">
            {esc(r_label)}
          </span>
          <span class="mono" dir="ltr" style="font-size: 0.78rem; color: #64748B;">
            انتساب سازنده: {esc(brand_meta['legalAttribution'])}
          </span>
        </div>

        <h1 style="font-size: clamp(1.35rem, 3.2vw, 1.95rem); font-weight: 900; color: #10243A; margin-bottom: 0.65rem;">
          {esc(brand_h1)}
        </h1>
        <p style="font-size: 0.92rem; color: #334155; line-height: 1.9; max-width: 900px;">
          {esc(brand_meta['disclaimerFa'])} در بانک اطلاعات فنی شرکت جلالی پنوماتیک، مجموعاً <strong>{len(brand_products)} کد فنی</strong> در <strong>{len(brand_families)} خانواده محصول</strong> برای برند {esc(brand_meta['name'])} ثبت و ساختاردهی شده است.
        </p>
        {legacy_banner}
      </div>
    </section>
{festo_rich_blocks}
    <section class="section" style="padding: 1.75rem 0 0.75rem;">
      <div class="container">
        <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin-bottom: 0.9rem;">
          خانواده‌ها و سری‌های فنی {esc(brand_meta['name'])} ({len(brand_families)} سری)
        </h2>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.85rem;">
{families_html}
        </div>
      </div>
    </section>

    <section class="section" style="padding: 1.75rem 0 2rem;">
      <div class="container">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1.1rem;">
          <div>
            <span class="section-eyebrow">صفحات محصول منتشرشده در فاز پایلوت</span>
            <h2 style="font-size: 1.2rem; font-weight: 800; color: #10243A; margin-top: 0.2rem;">
              مدل‌های شاخص {esc(brand_meta['nameFa'])} ({len(brand_published)} مدل منتخب از {len(brand_products)} کد)
            </h2>
          </div>
          <a href="/products/" class="btn btn-outline-tech btn-sm">
            جستجوی تمام {len(brand_products)} کد {esc(brand_meta['code'])} در کاتالوگ ←
          </a>
        </div>
        <div class="products-grid">
{cards_html}
        </div>
      </div>
    </section>
{festo_faq_section}
"""

    return render_full_html_page(
        title=brand_title_seo,
        meta_description=brand_meta_desc,
        canonical_url=canonical_url,
        base_prefix=base_prefix,
        active_section="brands",
        jsonld_str=jsonld_str,
        main_html=main_html,
        page_category_attr="all",
    )


def build_series_quick_answer(family: dict, fam_products: list) -> str:
    """
    Build a concise, self-contained Persian «پاسخ سریع مهندسی» summary strictly from
    verified family specs for direct AI search citation on all `/series/` hubs.
    """
    import math
    import re

    fam_code = family["code"]
    brand = family["brand"]
    ui_cat = family["uiCategory"]
    sku_count = family["skuCount"]
    bores = sorted({p["technicalAttributes"]["boreMm"] for p in fam_products if p["technicalAttributes"]["boreMm"] is not None})
    strokes = sorted({p["technicalAttributes"]["strokeMm"] for p in fam_products if p["technicalAttributes"]["strokeMm"] is not None})
    ports = sorted({p["technicalAttributes"]["portSize"] for p in fam_products if p["technicalAttributes"]["portSize"]})
    raw_tubes = {str(p["technicalAttributes"]["tubeOdMm"]) for p in fam_products if p["technicalAttributes"]["tubeOdMm"]}
    tubes = sorted(raw_tubes, key=lambda x: [float(n) for n in re.findall(r"\d+(?:\.\d+)?", x)] or [999.0])
    funcs = sorted({p["technicalAttributes"]["valveFunction"] for p in fam_products if p["technicalAttributes"]["valveFunction"]})
    pressures = sorted({p["pressureRange"] for p in fam_products if p.get("pressureRange")})
    press_str = pressures[0] if len(pressures) == 1 else (f"{pressures[0]} تا {pressures[-1]}" if pressures else "مطابق دیتاشیت")

    if ui_cat == "cylinders":
        sample_bore = bores[0] if bores else 63
        sample_prod = next((p for p in fam_products if p["technicalAttributes"].get("boreMm") == sample_bore), None)
        sample_rod = (
            sample_prod["technicalAttributes"].get("rodDiameterMm")
            if sample_prod and sample_prod["technicalAttributes"].get("rodDiameterMm")
            else max(6, round(float(sample_bore) * 0.32))
        )
        f_ext_theo = round(math.pi * (float(sample_bore) / 2.0) ** 2 * 0.6)
        f_ext_eff = round(f_ext_theo * 0.8)
        f_ret_eff = round(math.pi * ((float(sample_bore) / 2.0) ** 2 - (float(sample_rod) / 2.0) ** 2) * 0.6 * 0.8)
        bore_txt = f"{bores[0]} تا {bores[-1]} mm" if len(bores) > 1 else (f"{bores[0]} mm" if bores else "استاندارد ISO")
        stroke_txt = f"{strokes[0]} تا {strokes[-1]} mm" if len(strokes) > 1 else (f"{strokes[0]} mm" if strokes else "استاندارد")
        port_txt = "، ".join(ports[:4]) if ports else "G1/8 تا G1/2 (BSPP)"
        return (
            f"سری {fam_code} برند {brand} شامل {sku_count} کد فنی جک پنوماتیک در قطرهای {bore_txt} و کورس {stroke_txt} "
            f"(پورت‌های رزوه موازی BSPP G: {port_txt}، فشار کاری {press_str}) است. "
            f"به‌عنوان نمونه محاسباتی در فشار ۶ بار (0.6 MPa) برای قطر {sample_bore} mm و شفت {sample_rod} mm، نیروی تئوری رفت {f_ext_theo} N "
            f"و با ضریب راندمان ۸۰٪، نیروی واقعی مؤثر رفت {f_ext_eff} N و برگشت {f_ret_eff} N است. "
            f"پیش از جایگزینی بین‌برندی، نوع ضربه‌گیر (PPV/PPS)، شیار سنسور مگنتی و رزوه G در برابر R را کنترل کنید."
        )
    if ui_cat == "valves":
        port_txt = "، ".join(ports[:4]) if ports else "مطابق دیتاشیت"
        func_txt = "، ".join(funcs[:4]) if funcs else "کنترل جهت پنوماتیک"
        legacy_note = (
            " توجه: سری HF03-LG از کاتالوگ تاریخی Rexroth Pneumatics / AVENTICS جهت شناسایی قطعات خطوط قدیمی است."
            if family["manufacturerId"] == "bosch-rexroth"
            else ""
        )
        return (
            f"سری {fam_code} برند {brand} شامل {sku_count} کد فنی شیر کنترل جهت ({func_txt}) با پورت‌های {port_txt} "
            f"و محدوده فشار {press_str} است. در سایزینگ شیر باید دبی اسمی (Qn بر حسب L/min و Cv ≈ Qn/1000) طوری انتخاب شود که افت فشار ≤ 0.5 bar بماند "
            f"و ولتاژ بوبین (24V DC در برابر 220V AC)، نوع رزوه (BSPP G موازی در برابر BSPT R مخروطی) و الگوی سوراخ‌کاری منیفولد پیش از سفارش تأیید گردد.{legacy_note}"
        )
    port_txt = "، ".join(ports[:4]) if ports else "متریک / فشاری"
    tube_txt = f" برای شیلنگ OD = {'، '.join(tubes[:8])} mm" if tubes else ""
    return (
        f"سری {fam_code} برند {brand} شامل {sku_count} کد فنی{tube_txt} با پورت‌های {port_txt} و فشار کاری {press_str} است. "
        f"در انتخاب این سری باید نوع رزوه (موازی BSPP G با آب‌بند واشر/اورینگ در برابر مخروطی BSPT R با نوار تفلون)، "
        f"دبی Qn/Cv مورد نیاز خط (یا سایز دقیق OD شیلنگ PU/PA) و تعداد در بسته (Pack Quantity در اتصالات فستو) کنترل شود."
    )


def build_series_engineering_faqs(family: dict, fam_products: list) -> list:
    import math

    fam_code = family["code"]
    brand = family["brand"]
    ui_cat = family["uiCategory"]
    bores = sorted({p["technicalAttributes"]["boreMm"] for p in fam_products if p["technicalAttributes"]["boreMm"] is not None})
    ports = sorted({p["technicalAttributes"]["portSize"] for p in fam_products if p["technicalAttributes"]["portSize"]})

    faqs = []
    if ui_cat == "cylinders":
        sample_bore = bores[0] if bores else 63
        sample_prod = next((p for p in fam_products if p["technicalAttributes"].get("boreMm") == sample_bore), None)
        sample_rod = (
            sample_prod["technicalAttributes"].get("rodDiameterMm")
            if sample_prod and sample_prod["technicalAttributes"].get("rodDiameterMm")
            else max(6, round(float(sample_bore) * 0.32))
        )
        f_ext_theo = round(math.pi * (float(sample_bore) / 2.0) ** 2 * 0.6)
        f_ext_eff = round(f_ext_theo * 0.8)
        f_ret_eff = round(math.pi * ((float(sample_bore) / 2.0) ** 2 - (float(sample_rod) / 2.0) ** 2) * 0.6 * 0.8)
        faqs.append((
            f"نحوه محاسبه نیروی تئوری و واقعی سیلندرهای سری {fam_code} ({brand}) در فشار ۶ بار چگونه است؟",
            f"نیروی تئوری از رابطه F = P × A محاسبه می‌شود (در فشار ۶ بار، P = 0.6 N/mm²). به‌طور نمونه برای قطر پیستون {sample_bore} mm و شفت {sample_rod} mm در سری {fam_code}، نیروی تئوری کورس رفت حدود {f_ext_theo} نیوتن است؛ اما در طراحی صنعتی به دلیل اصطکاک پکینگ‌ها و فشار برگشتی اگزوز، ضریب راندمان ۸۰٪ اعمال می‌شود که نیروی مؤثر واقعی رفت را حدود {f_ext_eff} نیوتن و کورس برگشت را حدود {f_ret_eff} نیوتن می‌دهد."
        ))
        faqs.append((
            f"پیش از جایگزینی جک‌های سری {fam_code} با برندهای هم‌استاندارد چه نکاتی باید کنترل شود؟",
            f"اگرچه سری {fam_code} از استاندارد ابعادی ({' / '.join(family.get('standards') or ['ISO 15552'])}) پیروی می‌کند، پیش از جایگزینی بین‌برندی باید سایز رزوه پورت ({', '.join(ports[:4]) or 'G1/8..G1/2'})، نوع شیار نصب سنسور مگنتی (T-Slot یا Tie-Rod) و نوع ضربه‌گیر انتهایی (تنظیم‌شونده PPV در برابر خودتنظیم PPS) تطبیق داده شود."
        ))
    elif ui_cat == "valves":
        faqs.append((
            f"در انتخاب شیرهای برقی سری {fam_code} ({brand}) چگونه دبی (Cv / Qn) و ولتاژ بوبین را تطبیق دهیم؟",
            f"دبی اسمی شیر (L/min) باید بر اساس قطر و سرعت سیلندر طوری انتخاب شود که افت فشار از ۰.۵ بار بیشتر نشود. همچنین قبل از ثبت سفارش در سری {fam_code} باید سایز پورت ({', '.join(ports[:4]) or 'G1/8..G1/2'})، آرایش شیر (۳/۲، ۵/۲ تک‌بوبین یا دوبوبین، ۵/۳ مرکز بسته/باز) و ولتاژ بوبین (24V DC یا 220V AC) با تابلوی فرمان کنترل گردد."
        ))
        faqs.append((
            f"آیا شیرهای سری {fam_code} با منیفولدهای برندهای دیگر قابل تعویض هستند؟",
            f"خیر؛ تطابق سایز پورت رزوه‌ای به معنای یکسان بودن الگوی سوراخ‌کاری روی منیفولد (Sub-base Footprint) نیست. در صورت نصب روی منیفولد یا جزیره شیر، باید نقشه ابعادی کف شیر و مشخصات کد پلاک توسط واحد فنی JPC بررسی شود."
        ))
    else:
        faqs.append((
            f"معیارهای کلیدی انتخاب فنی در سری {fam_code} ({brand}) چیست؟",
            f"برای انتخاب دقیق در سری {fam_code} باید سایز رزوه و نوع آن (موازی BSPP سری G در برابر مخروطی BSPT سری R یا NPT)، قطر خارجی شیلنگ (Tube OD بر حسب میلی‌متر)، محدوده فشار و دمای کاری مدار، و برای اتصالات فستو تعداد استاندارد در بسته (Pack Quantity) کنترل شود."
        ))
        faqs.append((
            f"نحوه بررسی اصالت، موجودی و معادل‌یابی کدهای سری {fam_code} در جلالی پنوماتیک چگونه است؟",
            f"کد دقیق مدل سازنده یا عکس پلاک قطعه را از طریق سبد استعلام (RFQ)، واتساپ فنی (09121305167) یا دستیار هوشمند پلاک‌خوان (ai.jpciran.com) ارسال کنید تا موجودی روز کد اصلی یا جایگزین مهندسی برند JPC اعلام شود."
        ))

    if family["manufacturerId"] == "bosch-rexroth":
        faqs.append((
            f"وضعیت کدهای تاریخی Bosch Rexroth / AVENTICS سری {fam_code} چگونه است؟",
            f"کدهای ۱۰ رقمی (مانند 0820... و R412...) در سری {fam_code} از کاتالوگ تاریخی Rexroth Pneumatics / AVENTICS استخراج شده‌اند تا قطعات ماشین‌آلات قدیمی شناسایی شوند. هر کد پیش از سفارش نهایی باید از نظر وضعیت تولید فعلی و سازگاری منیفولد راستی‌آزمایی شود."
        ))

    return faqs


def render_series_page(family: dict, all_products: list) -> str:
    """
    Generate `/series/<family-id>/index.html` (`depth=2`, `base_prefix="../../"`).
    Includes Schema.org `CollectionPage` + `ItemList` (clean `ListItem` entries without
    nested `Product` or `ProductGroup`), scannable variant comparison matrix table, and
    engineering selection Q&As.
    """
    base_prefix = "../../"
    fam_id = family["id"]
    canonical_url = f"{SITE_DOMAIN}/series/{fam_id}/"

    fam_products = [p for p in all_products if p["familyId"] == fam_id]
    fam_published = [p for p in fam_products if p["publicationStatus"] == "published"]

    breadcrumbs = [
        ("صفحه اصلی", f"{SITE_DOMAIN}/"),
        ("محصولات", f"{SITE_DOMAIN}/products/"),
        (f"برند {family['brand']}", f"{SITE_DOMAIN}/brands/{family['manufacturerId']}/"),
        (f"سری {family['code']}", canonical_url),
    ]

    series_faqs = build_series_engineering_faqs(family, fam_products)

    item_list_ld = {
        "@type": "ItemList",
        "@id": f"{canonical_url}#series-list",
        "name": family["titleFa"],
        "numberOfItems": len(fam_published) if fam_published else len(fam_products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "url": (
                    f"{SITE_DOMAIN}/product/{get_product_slug(p)}/"
                    if p["publicationStatus"] == "published"
                    else canonical_url
                ),
                "name": p["titleFa"],
            }
            for idx, p in enumerate(fam_published if fam_published else fam_products[:25])
        ],
    }

    collection_page_ld = {
        "@type": "CollectionPage",
        "@id": f"{canonical_url}#collection",
        "name": family["titleFa"],
        "url": canonical_url,
        "inLanguage": "fa-IR",
        "description": f"ماتریس مقایسه، راهنمای محاسبه و انتخاب، و استعلام قیمت {family['skuCount']} مدل از {family['titleFa']} در شرکت جلالی پنوماتیک.",
        "isPartOf": {"@id": f"{SITE_DOMAIN}/#website"},
        "about": {"@type": "Thing", "name": f"{family['brand']} {family['code']}"},
        "mainEntity": {"@id": f"{canonical_url}#series-list"},
    }

    faq_ld = {
        "@type": "FAQPage",
        "@id": f"{canonical_url}#faq",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in series_faqs
        ],
    }

    jsonld_str = build_base_jsonld_graph(
        canonical_url=canonical_url,
        breadcrumbs=breadcrumbs,
        extra_nodes=[collection_page_ld, item_list_ld, faq_ld],
    )

    # Summarize variant ranges in this series
    bores = sorted({p["technicalAttributes"]["boreMm"] for p in fam_products if p["technicalAttributes"]["boreMm"] is not None})
    strokes = sorted({p["technicalAttributes"]["strokeMm"] for p in fam_products if p["technicalAttributes"]["strokeMm"] is not None})
    ports = sorted({p["technicalAttributes"]["portSize"] for p in fam_products if p["technicalAttributes"]["portSize"]})
    tubes = sorted({str(p["technicalAttributes"]["tubeOdMm"]) for p in fam_products if p["technicalAttributes"]["tubeOdMm"]})
    funcs = sorted({p["technicalAttributes"]["valveFunction"] for p in fam_products if p["technicalAttributes"]["valveFunction"]})

    config_bullets = []
    if bores:
        config_bullets.append(("قطرهای پیستون در این سری (Bore Ø)", " · ".join(f"{b}mm" for b in bores)))
    if strokes:
        config_bullets.append(("کورس‌های استاندارد (Stroke)", " · ".join(f"{s}mm" for s in strokes)))
    if ports:
        config_bullets.append(("سایز پورت و رزوه‌ها", " · ".join(ports[:8])))
    if tubes:
        config_bullets.append(("سایز شیلنگ‌های سازگار (Tube OD)", " · ".join(f"{t}mm" for t in tubes)))
    if funcs:
        config_bullets.append(("آرایش‌ها و توابع شیر", " · ".join(funcs)))
    config_bullets.append(("استاندارد مرجع", " / ".join(family.get("standards") or ["ISO"])))

    config_grid_html = "\n".join(
        f"""        <div style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 10px; padding: 0.85rem 1rem;">
          <div style="font-size: 0.75rem; color: #64748B; margin-bottom: 0.25rem;">{esc(k)}</div>
          <div class="mono" dir="ltr" style="font-size: 0.88rem; font-weight: 800; color: #10243A;">{esc(v)}</div>
        </div>"""
        for k, v in config_bullets
    )

    # Complete HTML Variant Comparison Matrix Table of all variants in this series
    variant_rows_html = []
    for p in fam_products:
        is_pub = p["publicationStatus"] == "published"
        p_slug = get_product_slug(p)
        ta = p["technicalAttributes"]

        bore_or_port = (
            f"Ø{ta['boreMm']} mm | {p['portSize']}"
            if ta.get("boreMm") is not None
            else (f"Tube {ta['tubeOdMm']} mm | {p['portSize']}" if ta.get("tubeOdMm") else p["portSize"])
        )
        stroke_or_volt = (
            f"{ta['strokeMm']} mm ({ta.get('cushioning') or 'ISO'})"
            if ta.get("strokeMm") is not None
            else (f"{ta.get('valveFunction') or p['subCategory']} · {ta.get('coilVoltage') or '—'}" if ta.get("valveFunction") else p["subCategory"])
        )

        model_cell = (
            f'<a href="/product/{esc(p_slug)}/" class="mono" dir="ltr" style="font-weight: 800; color: #087F8C;">{esc(p["modelCode"])}</a>'
            if is_pub
            else f'<span class="mono" dir="ltr" style="font-weight: 700; color: #10243A;">{esc(p["modelCode"])}</span>'
        )
        action_cell = (
            f'<div style="display:flex; gap:0.4rem; flex-wrap:wrap;">'
            f'<a href="/product/{esc(p_slug)}/" class="btn btn-outline-tech btn-xs">صفحه محصول</a>'
            f'<button type="button" class="btn btn-rfq-add btn-xs js-add-rfq-btn" data-id="{esc(p["id"])}">+ استعلام</button>'
            f'</div>'
            if is_pub
            else f'<div style="display:flex; gap:0.4rem; flex-wrap:wrap;">'
                 f'<button type="button" class="btn btn-outline-tech btn-xs js-spec-trigger" data-id="{esc(p["id"])}">مشخصات</button>'
                 f'<button type="button" class="btn btn-rfq-add btn-xs js-add-rfq-btn" data-id="{esc(p["id"])}">+ استعلام</button>'
                 f'</div>'
        )
        variant_rows_html.append(f"""              <tr>
                <td>{model_cell}</td>
                <td class="mono" dir="ltr" style="font-variant-numeric: tabular-nums;">{esc(p['articleNumber'] or '—')}</td>
                <td class="mono" dir="ltr" style="font-variant-numeric: tabular-nums;">{esc(bore_or_port)}</td>
                <td>{esc(stroke_or_volt)}</td>
                <td class="mono" dir="ltr" style="font-variant-numeric: tabular-nums;">{esc(p['pressureRange'])}</td>
                <td>{action_cell}</td>
              </tr>""")

    variants_table_body = "\n".join(variant_rows_html)

    faqs_html = "\n".join(
        f"""        <details class="faq-item" {'open' if idx == 0 else ''} style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 10px; padding: 1rem 1.15rem; margin-bottom: 0.75rem;">
          <summary style="font-weight: 800; color: #10243A; cursor: pointer; font-size: 0.94rem;">{esc(q)}</summary>
          <p style="margin-top: 0.65rem; font-size: 0.87rem; color: #475569; line-height: 1.85;">{esc(a)}</p>
        </details>"""
        for idx, (q, a) in enumerate(series_faqs)
    )

    is_festo_dsbc = fam_id == "festo-dsbc"
    series_h1 = (
        f"جک استاندارد فستو سری DSBC (ISO 15552) — ماتریس مقایسه و جدول {family['skuCount']} کد فنی"
        if is_festo_dsbc
        else f"{family['titleFa']} — ماتریس مقایسه و جدول {family['skuCount']} کد فنی"
    )
    series_intro = (
        f"<strong>جک استاندارد فستو سری <span class=\"mono\" dir=\"ltr\">DSBC</span></strong> (مطابق استاندارد بین‌المللی <span class=\"mono\" dir=\"ltr\">ISO 15552</span>) پرکاربردترین سیلندر پروفیلی دوطرفه در خطوط تولید و ماشین‌آلات صنعتی است. این خانواده شامل <strong>{family['skuCount']} کد فنی و شماره سفارش رسمی (Article No.)</strong> در قطرهای پیستون 32 تا 125 میلی‌متر و کورس‌های استاندارد 20 تا 500 میلی‌متر با ضربه‌گیر قابل تنظیم (<span class=\"mono\" dir=\"ltr\">PPVA</span>) و خودتنظیم (<span class=\"mono\" dir=\"ltr\">PPSA</span>) در کاتالوگ شرکت جلالی پنوماتیک (JPC) است."
        if is_festo_dsbc
        else f"خانواده <strong class=\"mono\" dir=\"ltr\">{esc(family['code'])}</strong> از برند <strong>{esc(family['brand'])}</strong> شامل <strong>{family['skuCount']} واریانت و کد فنی</strong> در کاتالوگ شرکت جلالی پنوماتیک (JPC) است. در ماتریس مقایسه زیر می‌توانید کد مدل، شماره سفارش سازنده (Article No.)، قطر/پورت، کورس/ولتاژ و فشار کاری هر واریانت را مقایسه کرده و مستقیماً به سبد استعلام (RFQ) اضافه کنید."
    )
    dsbc_guide_section_html = ""
    if is_festo_dsbc:
        dsbc_guide_section_html = """
    <section class="section" id="festo-dsbc-selection-guide" style="padding: 1rem 0 0.25rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.15rem, 3vw, 1.75rem);">
          <span class="section-eyebrow">راهنمای انتخاب مهندسی · ISO 15552 / VDMA 24562</span>
          <h2 style="font-size: 1.18rem; font-weight: 800; color: #10243A; margin: 0.25rem 0 0.75rem;">
            راهنمای انتخاب، کدخوانی و معادل‌یابی جک استاندارد فستو (Festo DSBC)
          </h2>
          <p style="font-size: 0.89rem; color: #334155; line-height: 1.9; margin-bottom: 1rem;">
            هنگام خرید یا جایگزینی <strong>جک استاندارد فستو</strong> (سری <span class="mono" dir="ltr">DSBC</span>)، سه مشخصه کلیدی شامل قطر پیستون و پورت موازی (<span class="mono" dir="ltr">G1/8</span> در Ø32، <span class="mono" dir="ltr">G1/4</span> در Ø40–50، <span class="mono" dir="ltr">G3/8</span> در Ø63–80 و <span class="mono" dir="ltr">G1/2</span> در Ø100–125)، نوع ضربه‌گیر (<span class="mono" dir="ltr">PPVA</span> قابل تنظیم دستی در برابر <span class="mono" dir="ltr">PPSA</span> خودتنظیم) و سازگاری شیار سنسور مگنتی <span class="mono" dir="ltr">T-Slot (SMT-8M)</span> تعیین‌کننده انتخاب دقیق هستند. برای بررسی تطابق ابعادی با معادل اقتصادی برند JPC می‌توانید از <a href="/compare/festo-dsbc-vs-iso-15552-cylinders/" style="color: #087F8C; font-weight: 700;">مقایسه جک استاندارد فستو DSBC با ISO 15552 (سری JPC DNC)</a> استفاده کنید.
          </p>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(225px, 1fr)); gap: 0.65rem;">
            <a href="/product/festo-dsbc-32-200-ppva-n3/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🔹 جک استاندارد فستو <span class="mono" dir="ltr">DSBC-32-200-PPVA-N3</span> (1376429) ←</a>
            <a href="/product/festo-dsbc-40-200-ppva-n3/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🔹 جک استاندارد فستو <span class="mono" dir="ltr">DSBC-40-200-PPVA-N3</span> (1376663) ←</a>
            <a href="/product/festo-dsbc-63-200-ppva-n3/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🔹 جک استاندارد فستو <span class="mono" dir="ltr">DSBC-63-200-PPVA-N3</span> ←</a>
            <a href="/series/festo-dsbc-d3/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">📋 نسخه سه‌شیار <span class="mono" dir="ltr">Festo DSBC-D3</span> (۷۲ کد) ←</a>
            <a href="/series/jpc-dnc/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🔄 معادل ISO 15552 برند <span class="mono" dir="ltr">JPC DNC</span> ←</a>
            <a href="/guides/iso-15552-pneumatic-cylinder-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">📘 راهنمای جامع خرید جک استاندارد ISO 15552 و محاسبه نیرو ←</a>
            <a href="/guides/pneumatic-cross-reference-guide/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🔄 جدول جامع معادل‌یابی Festo DSBC با SMC، Norgren و JPC ←</a>
            <a href="/brands/festo/" style="background: #F8FAFC; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.7rem 0.85rem; text-decoration: none; color: #10243A; font-size: 0.82rem; font-weight: 700;">🇩🇪 کاتالوگ ۴۰۰ کد برند فستو (Festo) ←</a>
          </div>
        </div>
      </div>
    </section>"""

    main_html = f"""
    <nav aria-label="مسیر راهنما (Breadcrumb)" style="background: #F1F5F9; border-bottom: 1px solid #E1E7EE; padding: 0.75rem 0; font-size: 0.82rem;">
      <div class="container" style="display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; color: #475569;">
        <a href="/" style="color: #087F8C; font-weight: 700;">صفحه اصلی</a>
        <span aria-hidden="true">←</span>
        <a href="/products/" style="color: #087F8C; font-weight: 700;">محصولات</a>
        <span aria-hidden="true">←</span>
        <a href="/brands/{esc(family['manufacturerId'])}/" style="color: #087F8C; font-weight: 700;">برند {esc(family['brand'])}</a>
        <span aria-hidden="true">←</span>
        <strong style="color: #10243A;">سری <span dir="ltr" class="mono">{esc(family['code'])}</span></strong>
      </div>
    </nav>

    <section class="section" style="background: #FFFFFF; border-bottom: 1px solid #E1E7EE; padding: 2.25rem 0;">
      <div class="container">
        <span class="section-eyebrow">مرجع مهندسی خانواده محصول · {esc(family['brand'])}</span>
        <h1 style="font-size: clamp(1.35rem, 3.2vw, 1.9rem); font-weight: 900; color: #10243A; margin: 0.35rem 0 0.65rem;">
          {esc(series_h1)}
        </h1>
        <p style="font-size: 0.92rem; color: #334155; line-height: 1.9; max-width: 900px; margin-bottom: 1rem;">
          {series_intro}
        </p>

        <div style="background: #F0FDF4; border: 1px solid #BBF7D0; border-right: 4px solid #087F8C; border-radius: 12px; padding: 1.05rem 1.25rem; margin-bottom: 1.15rem;">
          <span style="font-size: 0.78rem; font-weight: 800; color: #087F8C; display: block; margin-bottom: 0.3rem;">⚡ پاسخ سریع مهندسی (Quick Engineering Answer)</span>
          <p style="font-size: 0.88rem; color: #1E293B; line-height: 1.85; margin: 0;">
            {esc(build_series_quick_answer(family, fam_products))}
          </p>
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.75rem;">
{config_grid_html}
        </div>

        <div style="margin-top: 1rem; display: flex; flex-wrap: wrap; gap: 0.65rem; align-items: center;">
          <a href="{esc(family['sourceUrl'])}" target="_blank" rel="noopener noreferrer" class="btn btn-outline-tech btn-sm">
            📄 مشاهده مستند مرجع سازنده برای سری {esc(family['code'])} ↗
          </a>
          <a href="/compare/" class="btn btn-outline-tech btn-sm">
            ⚖️ مرکز مقایسه فنی و معادل‌یابی
          </a>
          <a href="/compare/{'rexroth-aventics-hf03-lg-0820055051-replacement' if family['id'] == 'rexroth-hf03-lg' else ('festo-dsbc-vs-iso-15552-cylinders' if family['uiCategory'] == 'cylinders' else ('festo-mfh-vs-jpc-4v-solenoid-valves' if family['uiCategory'] == 'valves' else 'festo-ms-vs-jpc-frl-air-preparation'))}/" class="btn btn-outline-tech btn-sm">
            🔄 راهنمای مقایسه فنی سری {esc(family['code'])} با معادل‌ها
          </a>
          <a href="/festo-cross-reference.html" class="btn btn-outline-tech btn-sm">
            📋 جدول جامع معادل‌یابی JPC
          </a>
          <a href="/#calculator" class="btn btn-outline-tech btn-sm">
            ⚙️ محاسبه‌گر نیروی جک پنوماتیک
          </a>
        </div>
      </div>
    </section>
{dsbc_guide_section_html}{get_commercial_section(f"/series/{fam_id}/")}
    <section class="section" style="padding: 2rem 0 1.25rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.15rem, 3vw, 1.75rem);">
          <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin-bottom: 1rem;">
            ماتریس مقایسه فنی و جدول کدهای سری <span dir="ltr" class="mono">{esc(family['code'])}</span> ({len(fam_products)} مدل)
          </h2>
          <div class="table-responsive">
            <table class="tech-comparison-table" aria-label="ماتریس مقایسه کدهای فنی سری {esc(family['code'])}">
              <thead>
                <tr>
                  <th scope="col">کد مدل سازنده</th>
                  <th scope="col">شماره سفارش (Article No.)</th>
                  <th scope="col">قطر / سایز پورت</th>
                  <th scope="col">کورس / آرایش و ولتاژ</th>
                  <th scope="col">فشار کاری</th>
                  <th scope="col">عملیات و استعلام</th>
                </tr>
              </thead>
              <tbody>
{variants_table_body}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>

    <section class="section" style="padding: 1rem 0 1.25rem;">
      <div class="container">
        <div style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 14px; padding: clamp(1.15rem, 3vw, 1.75rem);">
          <span class="section-eyebrow">محاسبات مهندسی و راهنمای انتخاب سریع</span>
          <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin: 0.25rem 0 1rem;">
            پرسش‌های متداول محاسبه و انتخاب در سری <span dir="ltr" class="mono">{esc(family['code'])}</span>
          </h2>
{faqs_html}
        </div>
      </div>
    </section>

    <section class="section" style="padding: 0.5rem 0 2.25rem;">
      <div class="container">
        <div style="background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 14px; padding: clamp(1.15rem, 3vw, 1.6rem);">
          <span class="section-eyebrow">دانشنامه مهندسی و معادل‌یابی JPC</span>
          <h2 style="font-size: 1.1rem; font-weight: 800; color: #10243A; margin: 0.2rem 0 0.85rem;">
            راهنماهای مهندسی مرتبط
          </h2>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 0.65rem;">
            <a href="/guides/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 800;">📚 مرکز جامع راهنماهای مهندسی و خرید (/guides/) ←</a>
            <a href="/guides/iso-15552-pneumatic-cylinder-guide/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 700;">📘 راهنمای خرید جک ISO 15552 (Festo DSBC و DNC) ←</a>
            <a href="/guides/solenoid-valve-selection-guide/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 700;">⚡ راهنمای انتخاب شیر برقی ۵/۲ و ۵/۳ (VUVG/MFH/4V) ←</a>
            <a href="/guides/pneumatic-cross-reference-guide/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 700;">🔄 جدول جامع معادل‌یابی پنوماتیک (Festo ↔ SMC ↔ JPC) ←</a>
            <a href="/guides/frl-air-preparation-guide/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 700;">🌬️ مرکز جامع انتخاب واحد مراقبت هوا (FRL) ←</a>
            <a href="/guides/pneumatic-troubleshooting-guide/" style="background: #FFFFFF; border: 1px solid #E1E7EE; border-radius: 8px; padding: 0.75rem 0.9rem; text-decoration: none; color: #10243A; font-size: 0.83rem; font-weight: 700;">🛠️ مرکز عیبیابی مدارهای پنوماتیک و تشخیص رزوه ←</a>
          </div>
        </div>
      </div>
    </section>
{build_b2b_bom_callout(context_label=series_h1, product_id="jpc-dnc-63-200", bom_code=f"SERIES-{family['code'].upper()}-BOM")}
"""

    page_title = (
        f"جک استاندارد فستو سری DSBC (ISO 15552) | لیست قیمت، معادل JPC و جدول {family['skuCount']} کد فنی"
        if is_festo_dsbc
        else (
            f"{family['titleFa']} | مشخصات فنی و استعلام قیمت | JPC Iran"
            if family["skuCount"] == 1
            else f"{family['titleFa']} | ماتریس مقایسه {family['skuCount']} کد فنی و استعلام قیمت | JPC Iran"
        )
    )
    page_meta_desc = (
        f"خرید و استعلام قیمت جک استاندارد فستو سری DSBC (ISO 15552، قطر ۳۲ تا ۱۲۵ میلی‌متر، ضربه‌گیر PPVA/PPSA): جدول کامل {family['skuCount']} کد فنی و شماره سفارش + معادل اقتصادی JPC DNC از لاله‌زار تهران."
        if is_festo_dsbc
        else f"ماتریس مقایسه، راهنمای محاسبه و انتخاب، و استعلام قیمت {family['skuCount']} مدل از {family['titleFa']} در شرکت جلالی پنوماتیک لاله‌زار تهران."
    )

    return render_full_html_page(
        title=page_title,
        meta_description=page_meta_desc,
        canonical_url=canonical_url,
        base_prefix=base_prefix,
        active_section=family["uiCategory"],
        jsonld_str=jsonld_str,
        main_html=main_html,
        page_category_attr=family["uiCategory"],
    )
