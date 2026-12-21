# specs

مصدر البناء لكل وصفة: ملف JSON لكل وصفة (`spec_<id>.json`) وملف كميات المرجع (`qty_<id>.json`).
`tools/gen.py specs/spec_<id>.json` بيبني الصفحة، و`tools/syncdata.py` بيزامن سجل `data.js`.

**قاعدتان:**
1. مفيش `src` ولا رابط في أي ملف هنا. روابط المصادر مكانها الوحيد `audit/sources.json`.
2. المجلد ده مش بيتنشر. `tools/deploy_docs.py` بيستثنيه، و`preflight.py` و`tools/gate.py`
   بيفشلوا لو ظهر أي ملف منه تحت `docs/` أو في `sitemap.xml`.
