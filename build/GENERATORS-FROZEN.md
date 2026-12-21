# المولدات متجمّدة — ١٤ ديسمبر ٢٠٢٦

قرار: **الـHTML المنشور هو المصدر**. مفيش rebuild كامل. أي صفحة محتاجة تعديل تتعدل جراحيًا، والـdiff يتراجع قبل النشر.

سبب التجميد: قِسنا كل مولّد على حدة (شغّلناه على نسخة من الريبو، سجّلنا الـdiff، ورجّعنا كل حاجة). مفيش مولّد واحد بيعيد إنتاج اللايف. لو اشتغلوا كلهم بيغيّروا **١١٩ ملف**، وأغلب التغيير مش تواريخ: سطر البحث (`search.js`) بيتشال، وبلوكات `hub-depth` و`pstrip` بتختفي، وفافيكون ولاحقة العنوان بيتغيّروا في صفحات معينة.

كل مولّد دلوقتي بيرفض يشتغل إلا لو `ALLOW_REBUILD=1` موجود في البيئة. الفشل بصوت عالي، ومفيش كتابة قبل الفحص.

| المولّد | بيكتب إيه | ملفات بتتغير لو اشتغل | اللي مكسور فيه |
|---|---|---|---|
| `build-ac.py` | صفحات التكييفات + فهارسها | ٩ | بيشيل سطر `search.js`، بيشيل بلوك `pstrip`، وتواريخ قديمة |
| `build-appliances.py` | صفحات الأجهزة المنزلية (تلاجات وغيرها) | ١٨ | بيشيل `search.js`، وتواريخ قديمة |
| `build-audio.py` | صفحات الصوتيات | ٩ | بيشيل `search.js` و`pstrip`، وتواريخ قديمة |
| `build-furniture.py` | صفحات الأثاث | ٦ | بيشيل `search.js`، وتواريخ قديمة |
| `build-home.py` | صفحات أدوات البيت (مكانس وغيرها) | ٧ | بيشيل `search.js` و`pstrip`، وتواريخ قديمة |
| `build-kitchen.py` | `prices/index.html` (صفوف المطبخ) | ١ | بيشيل بلوك `pstrip` |
| `build-laptops.py` | صفحات اللابتوبات | ٩ | بيشيل `search.js` و`pstrip`، وتواريخ قديمة |
| `build-mobiles-merchant.py` | صفحات موبايلات من متاجر | ٦ | بيشيل `search.js` و`pstrip` |
| `build-pages.py` | c23–c25 (والقوالب اللي بناها مولّدات تانية) | ٤ | بيشيل `search.js`، بيغيّر لاحقة العنوان «\| اشتري صح»، بيضيف فافيكون مش موجود في اللايف |
| `build-storage.py` | صفحات التخزين | ٢٥ | بيشيل `search.js` و`pstrip` |
| `build-watches.py` | صفحات الساعات | ٧ | بيشيل `search.js` و`pstrip`، وتواريخ قديمة |
| `build-water-heaters.py` | صفحات سخانات المياه | ١٧ | بيشيل `search.js` و`pstrip` |
| `build-5g.py` | `prices/5g.html` | ١ | مش شغال أصلًا: بيعتمد على `bp` من `/tmp/site-work` اللي مش موجود |
| `build-under15k.py` | `prices/under-15k.html` | ١ | نفس المشكلة: بيعتمد على `/tmp/site-work` |
| `disabled-build-heaters.py` | كان بيكتب `c30.html` | ١ | **غلط نسخ/لزق**: بيكتب صفحة مقارنة قلاية هوائية فوق صفحة الدفايات. اتعطّل واتغير اسمه، وبيرفض يشتغل |
| `build-flagships.py` | كان بيبني c27–c29 | ٣ | التمبليت اللي بنى الصفحات دي (كان في `/tmp/site-work`) اتمسح. بيرفض يشتغل ويقول السبب |
| `build-prices.py` | قسم `/prices/` كله من أحدث snapshot | ٠ | **مش مجمّد**: بيعيد إنتاج اللايف بالحرف (٠ تغيير)، وهو المسار الأسبوعي لتحديث الأسعار |

## لو حبيت تعمل rebuild بعدين

الترتيب اللي اللايف اتبنى بيه: المولّدات ← `add-hub-depth.py` ← `add-buylinks.py`/`pstrip` ← `header-search.py` ← الفافيكون واللاحقة. الخطوات اللي بعد المولّدات هي اللي بتضيف الحاجات اللي المولّدات بتشيلها، ومحدش منها موجود في الريبو بشكل كامل.

يعني الـrebuild مشروع قائم بذاته: نجمع الـpipeline كامل، نشغّله في فرع منفصل، ونراجع ١١٩ ملف صفحة صفحة قبل أي نشر. لحد ساعتها: تعديلات جراحية فقط.

- **monitors**: `build/build-price-section.py --section monitors` reads `build/data/section-monitors.json` and clones a mobile page template. Any rebuild of the monitors section must be followed by `python3 build/finish.py` before a push: an unreviewed rebuild once put a page at 8,599 while its newest read was 6,499, and the `section pages` / `price conflicts` gates are what catch that.
