# قواعد قراءة السعر والتوفر

اتكتبت ١٩ ديسمبر ٢٠٢٦ بعد لبس حصل على خمس صفحات رنين.

## ١. من فين تتقرا الصفحة
- النسخة **العربية** من صفحة المنتج، وبطلب **طازج** (`?cache-buster`). الكاش بيرجّع أسعار قديمة ومختلفة.
- النسخة الإنجليزية المتكيشة مش حجة، ومتتستخدمش في أي مقارنة.
- أي تعارض بين نسختين أو قراءتين = **متكتبش رقم**؛ اكتب «السعر مش مقروء» وبلّغ.

## ٢. التوفر من الحقول، مش من النص
- `isAvailable` الأولية في كومبوننت المنتج: `"1"` يعني متوفر.
- `availability` في JSON-LD، **بشرط** إن سعر الـoffer مطابق لسعر الصفحة اللي هنكتبه. سعر مش مطابق أو مفيش offer = «مش مقروء»، ومفيش علامة توفر.
- نص «غير متوفر» / «Out of stock» في الـDOM **مش دليل**: بيظهر جوه عنصر مخفي `x-show="!isAvailable"` + `x-cloak`، وأي استخراج نصي بيقراه قبل ما الجافاسكريبت يخفيه. عشان كده استخراج النص طلّع العلامة على منتجات متوفرة.
- `is_in_stock` بيتكرر للمنتجات الفرعية — **ممنوع** تاخد أول قيمة؛ لازم تتأكد إنها بتاعة المنتج نفسه.

## ٣. لما تعلّم صفحة «غير متوفر»
- العلامة تتكتب بس لما الحقول تقول مش متوفر.
- الصفحة تفضل في الخريطة، وآخر سعر متحقق يفضل بتاريخه تحتها، ومراجعة بعد ٣٠ يوم.
- لو الحقول مش مقروءة أصلًا (المتجر رافض، صفحة واقعة، فحص مرسوم مش متاح)، مفيش علامة جديدة — والحالة تتسجل في `build/data/unavailable-now.json` بملاحظة سببها.

## ٤. القرار على الخمس صفحات (١٩ ديسمبر ٢٠٢٦، ٠٩:٥٤)
خمس صفحات رنين: إل جي S4NW36R43EA ٥ حصان · شارب AY-XP24UHE ٣ حصان · فريش جامبو ٥ عيون ٩٠ · زانوسي ZGH65414XA · لينوفو LOQ 15IAX9E.
**الخمسة متوفرين، والعلامة اتشالت.** الدليل: كل صفحة فيها offer في JSON-LD بسعر مطابق لسعر صفحتنا (٩٤٠٩٩ · ٥٠٠٩٩ · ١٣٠٣٨ · ١١٨٩٠ · ٥٢١٠٢) و`availability: InStock`، و`isAvailable: "1"` في كومبوننت المنتج. النص الخام «غير متوفر» هو العنصر المخفي اللي القاعدة رقم ٣ بتحذّر منه — يعني الحالة دي هي المثال اللي اتكتبت عشانه.
واتشالت كمان ٣ صفحات مش مقروءة (مفيش لينك متجر عليها أصلاً): كينجستون SDCS2، جيجابايت GP-VSD1TB، دبليو دي WDBYFT0040BBK. والـ٨ الباقيين معلّمين بدليل: `availability: OutOfStock` وسعر مطابق.
الأداة: `python3 build/check-raneen-stock.py` بتمشي على كل الصفحات المعلّمة وتقول متوفر / ناقص / مش مقروء.

## ٥. القارئ المعتمد لرنين (١٩ ديسمبر ٢٠٢٦)
`build/check-raneen-stock.py` هو القارئ المعتمد لرنين. أي وكيل يقدر يشغّله من صندوق الريبو:

    python3 build/check-raneen-stock.py --urls build/data/raneen-queue.txt --out build/data/raneen-stock.json

- **مفيش browser lease ومفيش متصفح.** HTTPS GET عادي بـUser-Agent بتاع متصفح ديسكتوب، وده اللي بيعدّي الـVarnish.
- **405 أو جسم فاضي = هيدرز غلط، مش حجب.** اللي بيقرا من متصفح سحابي بياخد 405؛ السكربت مش بياخده.
- **دمج بالمفتاح:** الملف مفتاحه الرابط. قراية «مش مقروء» **ما بتمسحش** قراية ناجحة موجودة؛ الشك بيحل محل الشك، مش محل الحقيقة.
- سعر ٠ أو غياب الـoffer = مفيش سعر، والمنتج يخرج من الدفعة. الصفحة اللي رجعت إنجليزي رغم `/ar/` تتسجل بلغتها الحقيقية.

## A quoted price in a guide (c*.html)

A guide is not a product page: it is never sold and never "due for a read", so the price gates
skip `c\d+.html`. But any price a guide quotes is still a claim about money, and it carries two
obligations:

1. **Its own read date**, printed next to the number («مقروء 13 ديسمبر 2026»), never a bare figure.
2. **A link to the live price page of that product** (`/prices/...`), so a reader can see today's
   price instead of trusting a number typed months ago.

A number with no date and no link is a source of failure, not a citation. The guide owner keeps
this in step on their next editorial pass.
