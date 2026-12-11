# ناكل إيه النهاردة

## Pre-publish check

`python3 preflight.py` from the repo root checks every page against its own path (canonical, og:url, og:image, directory links, share tags) and exits 1 on any mismatch. `audit/canonical-aliases.json` lists the one deliberate exception: `r/hummus` is a merged duplicate whose canonical points at `r/hommos-tahina`. The full content gate (counts, sources, sitemap, spelling) is the same run plus the content checks.

## البوابة: preflight.py جوّه سكريبت النشر

كل نشر بيعدّي من `python3 tools/publish.py "<رسالة الكوميت>"` (من جذر الريبو). السكريبت بيشغّل قبل الـpush، بالترتيب:

1. `python3 /tmp/gate.py` — الصفحات واللينكات والسايت‌ماب والـJSON-LD.
2. `python3 preflight.py` — لكل صفحة في الريبو (258 صفحة، وصفات وصفحات أقسام): الكانونيكال و`og:url` لازم يطابقوا مكان الصفحة على الديسك، و`og:image` لازم يكون صورة الصفحة نفسها وموجودة فعلاً، ومفيش لينك لـ`index.html`، وتاجز الشير كاملة، وكل قسم في قائمة الهيدر (اللي `menu.js` بيبنيها من `data.js`) ليه صفحة.
3. `python3 /tmp/srccheck.py` — كل مصدر مسجّل بيتحل وبيسمّي الطبخة بتاعته.

لو أي واحدة فيهم فشلت، السكريبت بيوقف قبل الكوميت، فمافيش push خالص. ده البوابة الحقيقية للنشر.

`.github/workflows/preflight.yml` اختياري ومش حاجز: GitHub Pages في مشروع زي ده بينشر من الـpush على الفرع نفسه، فتشغيل الـworkflow بيدّي إشارة فشل بس ومش بيمنع النشر. لو الملف اتحط، محتاج توكن بصلاحية `workflow`.

### فين السكريبتات
كل حاجة بقت جوّه الريبو، فمافيش حاجة بتضيع لو الصندوق اتفصل:

| الملف | بيعمل إيه |
| --- | --- |
| `tools/publish.py` | النشر: بيولّد كروت البحث، بيشغّل البوابة، بيعمل كوميت وpush، وبيتحقق من الليڤ |
| `tools/gate.py` | الصفحات واللينكات والسايت‌ماب والـJSON-LD (و`--live` بعد النشر) |
| `preflight.py` | الكانونيكال و`og:url` و`og:image` لكل صفحة + أقسام قائمة الهيدر + مطابقة كروت البحث لـ`data.js` |
| `tools/srccheck.py` | كل مصدر مسجّل بيتحل وبيسمّي الطبخة بتاعته |
| `tools/servecheck.py` | الصفحات الليڤ بتقدّم بايتس الكوميت الجديد |
| `prerender_search.js` | بيولّد كروت البحث الساكنة من `data.js` (بيتشغّل جوّه النشر) |

الأمر الوحيد اللي محتاج تحفظه: `python3 tools/publish.py "<رسالة الكوميت>"`.

### السكريبتات بتتقدّم على الموقع — ده مقصود
`preflight.py` و`prerender_search.js` و`tools/*.py` بيتخدموا على نفس المسار الليڤ (مثلاً `/preflight.py`) لأن الريبو عليه `.nojekyll` وPages بيقدّم كل ملف فيه زي ما هو. **ده مقصود ومش تسريب**: الملفات دي مفيهاش ولا سر ولا مفتاح — التوكن في الڤولت مش في الريبو — وفايدتها إن أي حد (أو أي أچنت) يقدر يشوف البوابة اللي بتحمي الموقع. **ما تحذفهاش** عشان "تنضّف" الموقع: حذفها بيكسر البوابة. اللي **مش** بيتقدّم عن قصد هو `audit/` (لستة المصادر والتقييمات) — ده متجاهَل في `.gitignore` وبيتتبّع منه `audit/canonical-aliases.json` بس.
