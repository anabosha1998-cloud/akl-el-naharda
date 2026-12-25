# ترتيب البناء

الترتيب اللي بيشتغل. الخطوات اللي مكتوب جنبها **!** هي اللي بتتكسر بصمت لو اتأخرت أو اتنسيت.

```
1.  tools/gen.py specs/spec_<id>.json [--update]      # الصفحة من الـspec
2.  tools/restnote.py --write                          # سطر الراحة + totalTime
3.  tools/rx_recipe.py --only <ids>                    # كارت التخزين
4.  tools/cardtime.py --write                          # ctime وcrest في data.js
5.  tools/ingsync.py --write                           # مقادير الـJSON-LD
6.  tools/tipsync.py --write                           # النصيحة في الـJSON-LD
7.  tools/syncdata_from_pages.py --write               # data.js من الصفحات
8.  tools/meta.py --write                              # وسوم الوصف
9.  tools/fix_twitter.py                               # ! بعد gen، لأن gen بيسيب تويتر قديم
10. tools/fix_keywords.py
11. tools/stepids.py --write
12. tools/fix_numerals.py --write                      # ! بعد gen، لأن الـspecs بتكتب أرقام عربية-هندية
13. tools/slimcatalog.py                               # ! بعد data.js
14. tools/hubsync.py                                   # كروت الأقسام + كروت صفحة البحث
15. tools/relate.py --write                            # ! كروت «جرّبي كمان» من البيانات الحالية
16. tools/fix_plurals.py
17. tools/cardtime.py --write                          # تاني، بعد أي إعادة بناء للكروت
18. tools/slimcatalog.py
19. tools/stamp_assets.py
20. tools/deploy_docs.py
21. git commit                                         # ! قبل sitemaplastmod، عشان التواريخ تتحسب من التاريخ الفعلي
22. tools/sitemaplastmod.py --write
23. tools/stamp_assets.py && tools/deploy_docs.py
24. git commit
25. tools/gate.py
```

## اللي بيتكسر لو اتنسي

- **`fix_numerals.py` بعد `gen.py`**: الـspecs مكتوبة بأرقام عربية-هندية (٢٤٠، ٨–١٠)، و`gen.py` بينقلها زي ما هي. الصفحة لازم تعرض أرقام غربية، فمن غير الخطوة دي الخطوات بتطلع بـ٢٤٠.
- **`syncdata_from_pages.py` بعد ما الصفحات تخلص**: البوابة بتقارن `data.js` بالصفحات، فأي تعديل بعد السينك بيسيب `data.js` متأخر.
- **`fix_twitter.py` بعد `gen.py`**: `gen.py` بيكتب وسوم تويتر من قالب قديم، فالوسوم بتخالف الـOpen Graph.
- **`sitemaplastmod.py` بعد الكوميت**: التاريخ بيتحسب من تاريخ الملف في git، فلو اتشغل قبل الكوميت بيتحسب من الحالة القديمة والبوابة بتفشل.
- **`restnote.py` بعد أي إعادة بناء**: `gen.py` بيمسح سطر الراحة، ولازم يرجع.
- **`relate.py` في السلسلة**: من غيره كروت «جرّبي كمان» بتتجمد على البيانات القديمة، وده اللي خلّى كارت كبدة يفضل 27 بعد ما الصفحة بقت 22.

## ترتيب الـfixers في `publish.py`

`publish.py` مش بيعتمد على ترتيب القايمة: `order_problems()` بيفحص الحواف دي قبل أي خطوة وبيقف
بالسبب لو اتكسرت، فأي إعادة ترتيب بتفشل بصوت عالي بدل ما تسيب الانحراف يرجع بصمت:

- `restnote.py` قبل `hubsync.py` (وقبل `cardtime` و`searchcards` و`relate`): الكروت بتتبني من سطر الراحة اللي هو بيكتبه.
- كل كاتب صفحة قبل `sitemaplastmod.py`: التواريخ بتتختم من اللي الكتّاب غيّروه.
- `fix_plurals.py` آخر كاتب قبل `deploy_docs.py`: أي كاتب بعده بيرجّع «12 أفراد» والصورة بتحملها.

الخطوتين `restnote.py` و`sitemaplastmod.py` بياخدوا `--write` من السلسلة نفسها: التانيين بيكتبوا
افتراضيًا، ودول الاتنين بيطبعوا الفرق بس من غير العلامة.

## البوابة

`tools/gate.py` بيشغّل الفحوص كلها، وفيه نيجاتيفات مزروعة بتتأكد إن الفحص نفسه لسه بيمسك:
`cardtime --selftest` (الوقت، الـcrest، كارت القسم، كارت الوصية، الوقت القديم)، `restcheck --selftest`
(راحة جوّه خطوة مقابل راحة بعدها)، و`servedtreecheck` (أي ملف مش في جرد اللي الموقع بيقدّمه).

## قبل النشر

- الدفع بالرابط المكتوب، مش `origin`.
- البوابة لازم تعدّي، والـlead-line diff لازم يكون صفر إلا لو التغيير مقصود ومكتوب في رسالة الكوميت.
- بعد الدفع: اقرا الصفحات من الرابط الحيّ، مش من الشجرة.
