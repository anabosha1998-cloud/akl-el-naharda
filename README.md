# ناكل إيه النهاردة

## Pre-publish check

`python3 preflight.py` from the repo root checks every page against its own path (canonical, og:url, og:image, directory links, share tags) and exits 1 on any mismatch. `audit/canonical-aliases.json` lists the one deliberate exception: `r/hummus` is a merged duplicate whose canonical points at `r/hommos-tahina`. The full content gate (counts, sources, sitemap, spelling) is the same run plus the content checks.

## البوابة: preflight.py جوّه سكريبت النشر

كل نشر بيعدّي من `python3 /tmp/publish.py "<رسالة الكوميت>"`. السكريبت بيشغّل قبل الـpush، بالترتيب:

1. `python3 /tmp/gate.py` — الصفحات واللينكات والسايت‌ماب والـJSON-LD.
2. `python3 preflight.py` — لكل صفحة في الريبو (258 صفحة، وصفات وصفحات أقسام): الكانونيكال و`og:url` لازم يطابقوا مكان الصفحة على الديسك، و`og:image` لازم يكون صورة الصفحة نفسها وموجودة فعلاً، ومفيش لينك لـ`index.html`، وتاجز الشير كاملة، وكل قسم في قائمة الهيدر (اللي `menu.js` بيبنيها من `data.js`) ليه صفحة.
3. `python3 /tmp/srccheck.py` — كل مصدر مسجّل بيتحل وبيسمّي الطبخة بتاعته.

لو أي واحدة فيهم فشلت، السكريبت بيوقف قبل الكوميت، فمافيش push خالص. ده البوابة الحقيقية للنشر.

`.github/workflows/preflight.yml` اختياري ومش حاجز: GitHub Pages في مشروع زي ده بينشر من الـpush على الفرع نفسه، فتشغيل الـworkflow بيدّي إشارة فشل بس ومش بيمنع النشر. لو الملف اتحط، محتاج توكن بصلاحية `workflow`.
