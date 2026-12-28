#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a new price section (printers, monitors, routers) from live merchant reads.

Two outputs, both cloned from published pages because the generators are frozen:
  prices/<section>/<slug>.html   one page per model, from prices/mobiles/vivo-y05e-2b.html
  prices/<section>/index.html    the section index, from the shell of prices/audio/index.html
                                 (header/footer/search stay exactly as published) with a body
                                 written here from the same records.

Data: build/data/section-<section>-<date>.json — one record per model with the exact Cairo
read time, the merchant's own price, and the spec table read off the product page.

    python3 build/build-price-section.py --section printers [--apply]
"""
import html
import importlib.util
import json
import os
import re
import sys
from model_bidi import isolate_html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APPLY = '--apply' in sys.argv
FORCE = '--force' in sys.argv

spec = importlib.util.spec_from_file_location('bpb', os.path.join(HERE, 'build-phones-brands.py'))
bpb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bpb)

SECTIONS = {
    'food-processors': dict(
        table='محضرات الطعام بسعرها',
        title='أسعار محضرات الطعام في مصر',
        heading='أسعار محضرات الطعام في مصر',
        desc='أسعار محضرات طعام في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل محضر طعام هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ '
               'اللي اتقرأ فيه.'),
        note=('اللي بيفرق في محضر الطعام: القدرة بالوات، وسعة الوعاء باللتر، وعدد الوظائف '
              'والملحقات اللي جاية معاه.'),
        col='القدرة'),
    'pet-supplies': dict(
        table='مستلزمات الحيوانات الأليفة بسعرها',
        title='أسعار مستلزمات الحيوانات الأليفة في مصر',
        heading='أسعار مستلزمات الحيوانات الأليفة في مصر',
        desc='أسعار طعام ورمل وأسرّة قطط وكلاب في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مستلزم للحيوانات الأليفة هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه '
               'المتجر والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في مستلزمات الحيوانات: الوزن أو المقاس، والنوع (طعام جاف أو رمل أو '
              'سرير)، وهل المنتج لكل المراحل ولا للبالغين.'),
        col='النوع'),
    'tools-equipment': dict(
        table='الأدوات والمعدات بسعرها',
        title='أسعار الأدوات والمعدات في مصر',
        heading='أسعار الأدوات والمعدات في مصر',
        desc='أسعار شنيور وشنط عدة وعدد يدوية في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل أداة وكل شنيور هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في الأداة: القدرة بالواط أو المقاس بالبوصة، وعدد القطع في الطقم، '
              'ومدة الضمان المنشورة على صفحة المتجر.'),
        col='النوع'),
    'school-supplies': dict(
        table='المستلزمات المدرسية بسعرها',
        title='أسعار المستلزمات المدرسية في مصر',
        heading='أسعار المستلزمات المدرسية في مصر',
        desc='أسعار شنط مدرسية في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل شنطة مدرسية هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في الشنطة المدرسية: المقاس بالسنتيمتر أو البوصة، وعدد السوست، '
              'وهل هي ووتر بروف، وإيه اللي جاي معاها من مقلمة أو حافظة.'),
        col='النوع'),
    'office-supplies': dict(
        table='الأدوات المكتبية بسعرها',
        title='أسعار الأدوات المكتبية في مصر',
        heading='أسعار الأدوات المكتبية في مصر',
        desc='أسعار آلات حاسبة وأقلام وحافظات مستندات في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل أداة مكتبية هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في الأداة المكتبية: عدد القطع أو الألوان، والمقاس، والخامة، '
              'وهل الماركة ورقم الموديل منشورين على الصفحة.'),
        col='النوع'),
    'car-supplies': dict(
        table='مستلزمات السيارة بسعرها',
        title='أسعار مستلزمات السيارة في مصر',
        heading='أسعار مستلزمات السيارة في مصر',
        desc='أسعار مستلزمات تنظيف وراحة السيارة في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مستلزم سيارة هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في مستلزمات السيارة: المقاس، والخامة، وسعة الحمل أو القدرة بالواط، '
              'وهل الماركة منشورة على صفحة المنتج.'),
        col='النوع'),
    'home-supplies': dict(
        table='مستلزمات المنزل بسعرها',
        title='أسعار مستلزمات المنزل في مصر',
        heading='أسعار مستلزمات المنزل في مصر',
        desc='أسعار مستلزمات منزلية في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل مستلزم منزلي هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ '
               'اللي اتقرأ فيه.'),
        note=('اللي بيفرق في المستلزمات المنزلية: المقاسات، والخامة، وعدد القطع في الطقم، '
              'وهل الضمان منشور على صفحة المنتج.'),
        col='النوع'),
    'lighting-decor': dict(
        table='الديكور والإضاءة بسعرها',
        title='أسعار الديكور والإضاءة في مصر',
        heading='أسعار الديكور والإضاءة في مصر',
        desc='أسعار نجف وساعات حائط وتابلوهات في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل قطعة ديكور أو إضاءة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في الديكور والإضاءة: المقاسات بالسنتيمتر، ونوع الإضاءة (نجفة أو معلقة أو '
              'أرضية)، وعدد اللمبات، والخامة.'),
        col='النوع'),
    'storage-units': dict(
        table='التخزين والتنظيم بسعره',
        title='أسعار وحدات التخزين والتنظيم في مصر',
        heading='أسعار وحدات التخزين والتنظيم في مصر',
        desc='أسعار جزامات ووحدات أدراج وأركان قهوة في مصر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل وحدة تخزين هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ '
               'اللي اتقرأ فيه.'),
        note=('اللي بيفرق في وحدة التخزين: المقاسات بالسنتيمتر، والخامة (إم دي إف أو شيب بورد)، '
              'وعدد الدرف والأدراج، ومدة التوصيل المنشورة.'),
        col='النوع'),
    'office-furniture': dict(
        table='كراسي ومكاتب بسعرها',
        title='أسعار كراسي ومكاتب المكتب في مصر',
        heading='أسعار كراسي ومكاتب المكتب في مصر',
        desc='أسعار كراسي مكتب ومكاتب في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل كرسي مكتب وكل مكتب هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ اللي اتقرأ فيه.'),
        note=('اللي بيفرق في كرسي أو مكتب: المقاسات بالسنتيمتر، والخامة، وعدد الأدراج أو الأرفف، '
              'ومدة التوصيل المنشورة على صفحة المتجر.'),
        col='النوع'),
    'printers': dict(
        table='الطابعات بسعرها',
        title='أسعار الطابعات في مصر',
        heading='أسعار الطابعات في مصر',
        desc='أسعار طابعات ليزر وحبر في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل طابعة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('الفرق اللي بيفرق فعلاً في الطابعة: نوع الطباعة (ليزر أو حبر) وتكلفة الصفحة، '
              'والواي فاي وطباعة الموبايل، وهل فيها سكانر وماكينة تصوير ولا لأ.'),
        col='النوع'),
    'monitors': dict(
        table='الشاشات بسعرها',
        title='أسعار الشاشات في مصر',
        heading='أسعار الشاشات في مصر',
        desc='أسعار شاشات الكمبيوتر في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل شاشة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه.'),
        note=('اللي بيفرق في الشاشة: المقاس والدقة، ومعدل التحديث، ونوع اللوحة، والمنافذ.'),
        compare=('../../c98.html', 'مقارنة تلات شاشات جيمنج (27 و24.5 بوصة): سامسونج G55C مقابل لينوفو ليجون 27-10 و25-10'),
        col='المقاس'),
    'tvs': dict(
        table='التليفزيونات بسعرها',
        title='أسعار التليفزيونات في مصر',
        heading='أسعار التليفزيونات في مصر',
        desc='أسعار تليفزيونات سامسونج وشاومي وإل جي وساري في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل تليفزيون هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في التليفزيون: المقاس والدقة، ونوع اللوحة (LED أو QLED أو Nano)، '
              'وهل سمارت بنظام جوجل ولا تيزن، والريسيفر الداخلي.'),
        col='المقاس'),
    'air-conditioners': dict(
        table='التكييفات بسعرها',
        title='أسعار التكييفات في مصر',
        heading='أسعار التكييفات في مصر',
        desc='أسعار تكييفات سبليت في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل تكييف هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في التكييف: القدرة بالحصان، والتبريد لوحده ولا تبريد وتسخين، '
              'وهل إنفرتر ولا عادي، ومدة الضمان.'),
        col='القدرة'),
    'furniture': dict(
        table='الأثاث بسعره',
        title='أسعار الأثاث في مصر',
        heading='أسعار الأثاث في مصر',
        desc='أسعار أثاث المنزل في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل قطعة أثاث هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ '
               'اللي اتقرأ فيه.'),
        note=('اللي بيفرق في قطعة الأثاث: الخامة والتنجيد، والمقاسات بالسنتيمتر، '
              'ومدة التوصيل المنشورة على صفحة المتجر.'),
        col='النوع'),
    'vacuums': dict(
        table='المكانس بسعرها',
        title='أسعار المكانس الكهربائية في مصر',
        heading='أسعار المكانس الكهربائية في مصر',
        desc='أسعار مكانس كهربائية في مصر من فريش وهيونداي وتوشيبا وبوش وكارشر، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مكنسة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في المكنسة: القدرة بالوات وسعة الخزان، وهل بكيس ولا بدون كيس، '
              'وهل تشفط سوائل ولا أتربة بس، وطول الكابل.'),
        col='النوع'),
    'blenders': dict(
        table='الخلاطات بسعرها',
        title='أسعار الخلاطات في مصر',
        heading='أسعار الخلاطات في مصر',
        desc='أسعار خلاطات كهربائية في مصر من تورنيدو ووان لايف وميانتا وكينوود وسوكاني، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل خلاط هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في الخلاط: القدرة بالوات وسعة الوعاء، وعدد السرعات، وهل معاه مطحنة '
              'وكبة، ونوع الوعاء استانلس ولا بلاستيك.'),
        col='القدرة'),
    'microwaves': dict(
        table='الميكروويف بسعرها',
        title='أسعار الميكروويف والأفران الكهربائية في مصر',
        heading='أسعار الميكروويف في مصر',
        desc='أسعار ميكروويف وأفران كهربائية في مصر من فريش وميديا وتوشيبا وإل جي وجالانز، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل ميكروويف هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في الميكروويف: السعة باللتر والقدرة بالوات، وهل سولو ولا مع شواية، '
              'وهل أنفرتر ولا عادي، وهل بلت ان ولا على الرخامة.'),
        col='السعة'),
    'irons': dict(
        table='المكاوي بسعرها',
        title='أسعار المكاوي في مصر',
        heading='أسعار المكاوي في مصر',
        desc='أسعار مكاوي بخار في مصر من فيليبس وتيفال وباناسونيك وتورنيدو وون لايف وألترا، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مكواة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في المكواة: القدرة بالوات، وسعة الخزان، ونوع القاعدة (ستانلس أو سيراميك '
              'أو تيتانيوم)، وهل بخار بس ولا بخار مع كي جاف.'),
        col='النوع'),
    'fans': dict(
        table='المراوح بسعرها',
        title='أسعار المراوح في مصر',
        heading='أسعار المراوح في مصر',
        desc='أسعار مراوح ستاند ومكتب وسقف في مصر من أرزوم وتوشيبا وألترا وميديا تيك وميانتا، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مروحة هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في المروحة: المقاس بالبوصة وعدد الريش، وعدد السرعات، وهل ستاند ولا مكتب '
              'ولا سقف، وهل معاها ريموت وتايمر.'),
        col='النوع'),
    'dispensers': dict(
        table='الموزعات بسعرها',
        title='أسعار مبردات المياه في مصر',
        heading='أسعار مبردات المياه في مصر',
        desc='أسعار مبردات مياه في مصر من كولدير وتوشيبا وفريش وهيونداي وألترا، كل سعر مقروء من صفحة المنتج بتاريخه.',
        intro=('كل مبرد مياه هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في مبرد المياه: عدد الحنفيات، والتحميل علوي ولا سفلي، وهل فيه ثلاجة '
              'داخلية، وسعة خزان المياه الساخنة والباردة.'),
        col='الحنفيات'),
    'routers': dict(
        table='الراوترات بسعرها',
        title='أسعار الراوترات في مصر',
        heading='أسعار الراوترات في مصر',
        desc='أسعار راوترات الواي فاي في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل راوتر هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه.'),
        note='اللي بيفرق في الراوتر: سرعة الواي فاي ومعياره، وعدد المنافذ، وتغطية الترددات.',
        col='السرعة'),
    'chargers': dict(
        table='الشواحن والپاور بانك بسعرها',
        title='أسعار الشواحن والپاور بانك في مصر',
        heading='الشواحن والپاور بانك',
        desc='أسعار شواحن الحيطة والسيارة والپاور بانك في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل شاحن وباور بانك هنا بسعره المقروء من صفحة المنتج عند التاجر، وجنبه المتجر '
               'والتاريخ والوقت اللي اتقرأ فيه السعر. السعر من غير تاريخ مش معلومة.'),
        note=('اللي بيفرق في الشاحن: القدرة بالوات، وعدد المنافذ ونوعها، وهل بيشحن لابتوب ولا موبايل بس. '
              'وفي الباور بانك: السعة بالمللي أمبير، والقدرة، وعدد المنافذ.'),
        col='القدرة'),
    'dishwashers': dict(
        table='غسالات الأطباق بسعرها',
        title='أسعار غسالات الأطباق في مصر',
        heading='أسعار غسالات الأطباق في مصر',
        desc='أسعار غسالات أطباق في مصر، كل سعر مقروء من صفحة المنتج عند التاجر بتاريخه.',
        intro=('كل غسالة أطباق هنا بسعرها المقروء من صفحة المنتج عند التاجر، وجنبه المتجر والتاريخ اللي '
               'اتقرأ فيه. السعر من غير تاريخ مش معلومة، لأن المتجر بيغيّره من غير إشعار.'),
        note=('اللي بيفرق في غسالة الأطباق: عدد الأفراد اللي بتشيلهم (13 أو 14 أو 15 فرد)، وعدد البرامج، '
              'وهل عرضها 60 ولا 45 سم، واستهلاك المياه في الدورة، ومستوى الصوت، وهل فيها نصف حمولة وتأخير تشغيل.'),
        col='السعة'),
}


def section_arg():
    for i, a in enumerate(sys.argv):
        if a == '--section' and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    sys.exit('usage: build-price-section.py --section printers [--apply]')


def load_records(section):
    p = os.path.join(ROOT, 'build', 'data', f'section-{section}.json')
    if not os.path.exists(p):
        sys.exit('missing ' + p)
    return json.load(open(p, encoding='utf-8'))


def row_html(rec, cfg):
    spec_bits = ' · '.join(v for _, v in bpb.spec_rows(rec['specs'])[:2])
    return (f'<tr><td><a href="{rec["slug"]}.html">{html.escape(rec["name"])}</a></td>'
            f'<td>{rec["store"]}</td><td>{html.escape(spec_bits)}</td>'
            f'<td class="num">{bpb.egp(rec["price"])} جنيه</td>'
            f'<td>{rec["date"]}، {rec["clock"]} {rec["half"]}</td></tr>')


def build_index(section, cfg, recs, shell):
    body_rows = '\n'.join(row_html(r, cfg) for r in sorted(recs, key=lambda x: x['price']))
    body = (
        '<div class="wrap"><div class="simple">\n'
        f'<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / '
        f'{cfg["heading"]}</span>\n'
        f'<h1>{cfg["heading"]}</h1>\n'
        f'<div class="meta">بقلم محمود صلاح | آخر تحديث {recs[0]["date"]}</div>\n'
        f'<p>{cfg["intro"]}</p>\n'
        '<div class="sec-h"><h2>' + cfg['table'] + '</h2></div>\n'
        '<table class="cmp"><thead><tr><th>المنتج</th><th>المتجر</th><th>أهم المواصفات</th>'
        '<th>السعر</th><th>مقروء في</th></tr></thead><tbody>\n'
        + body_rows +
        '\n</tbody></table>\n'
        f'<div class="sec-h"><h2>إيه اللي بيفرق</h2></div>\n<p>{cfg["note"]}</p>\n'
        + (f'<p><a href="{cfg["compare"][0]}">{cfg["compare"][1]}</a></p>\n' if cfg.get('compare') else '') +
        f'<p>لو بتدور على جهاز تاني، <a href="../">قسم الأسعار</a> فيه كل الأقسام، و'
        f'<a href="../models/">فهرس كل موديل بسعره</a> فيه الموبايلات والأجهزة بسعرها وتاريخها.</p>\n'
        '<div class="pstrip"><a href="../">قسم الأسعار</a><a href="../models/">كل موديل بسعره</a></div>\n'
        '</div></div>\n')
    h = shell
    i, j = h.find('</header>') + len('</header>'), h.find('<footer')
    if i <= 0 or j <= 0:
        sys.exit('shell has no header/footer')
    h = h[:i] + body + h[j:]
    h = re.sub(r'<title>.*?</title>', f'<title>{cfg["title"]} | اشتري صح</title>', h, count=1)
    h = re.sub(r'(<meta name="description" content=")[^"]*(")',
               lambda m: m.group(1) + html.escape(cfg['desc'], quote=True) + m.group(2), h, count=1)
    h = re.sub(r'(<link rel="canonical" href=")[^"]*(")',
               lambda m: m.group(1) + f'https://ishtiri-sah.github.io/prices/{section}/' + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
               lambda m: m.group(1) + cfg['title'] + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*(")',
               lambda m: m.group(1) + f'https://ishtiri-sah.github.io/prices/{section}/' + m.group(2), h, count=1)
    return isolate_html(h)


def main():
    section = section_arg()
    cfg = SECTIONS[section]
    recs = load_records(section)
    out_dir = os.path.join(ROOT, 'prices', section)
    os.makedirs(out_dir, exist_ok=True)
    tpl = open(os.path.join(ROOT, 'prices', 'mobiles', 'vivo-y05e-2b.html'), encoding='utf-8').read()
    shell = open(os.path.join(ROOT, 'prices', 'audio', 'index.html'), encoding='utf-8').read()
    only = None
    if '--slug' in sys.argv:
        only = sys.argv[sys.argv.index('--slug') + 1]
    for rec in recs:
        if only and rec.get('slug') != only:
            continue
        page = bpb.build_page(rec, tpl, cfg)
        # A page that already exists was not written by this builder: it is published and
        # hand-maintained. Overwriting it with a template clone is how a Vivo Y05e record got
        # into every microwave page on 22 Dec. Refuse unless --force.

        page = page.replace('https://ishtiri-sah.github.io/prices/mobiles/', f'https://ishtiri-sah.github.io/prices/{section}/')
        page = page.replace('../mobiles/', '../' + section + '/')
        page = page.replace('الأسعار</a> / موبايلات /', 'الأسعار</a> / ' + cfg['heading'] + ' /')
        page = page.replace('href="./">كل الموبايلات بأسعارها</a>', f'href="./">{cfg["heading"]}</a>')
        # the template's breadcrumb names its own section; this page's names this one
        page = page.replace('"name": "موبايلات"', '"name": "%s"' % cfg['heading'])
        p = os.path.join(out_dir, rec['slug'] + '.html')
        if os.path.exists(p) and not FORCE:
            print('refuse (already published) ' + os.path.relpath(p, ROOT))
            continue
        bleed = [b for b in ('vivo-y05e-2b', 'فيفو Y05e', 'vivo y05e', 'سبارك جو',
                             'بطارية 5150', 'موبايلات تحت 15') if b in page]
        if bleed:
            sys.exit('template bleed: the page built for %s still carries the template product %r - refusing'
                     % (rec['slug'], bleed[0]))
        print(('wrote ' if APPLY else 'would write ') + os.path.relpath(p, ROOT))
        if APPLY:
            open(p, 'w', encoding='utf-8').write(isolate_html(page))
    idx = build_index(section, cfg, recs, shell)
    ip = os.path.join(out_dir, 'index.html')
    if os.path.exists(ip) and not FORCE:
        print('refuse (already published) ' + os.path.relpath(ip, ROOT))
        return
    print(('wrote ' if APPLY else 'would write ') + os.path.relpath(ip, ROOT))
    if APPLY:
        open(ip, 'w', encoding='utf-8').write(idx)


if __name__ == '__main__':
    main()
