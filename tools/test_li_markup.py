#!/usr/bin/env python3
"""اختبارات انحدار: كل parser لازم يشوف <li> اللي عليه attributes.

الصفحات بقى فيها <li id="step-3"> و<li class="ing">، وأي regex مكتوب على "<li>" حرفيًا
بيشوف صفر عناصر وبيعدّي من غير ما ينطق. الاختبارات دي بتفشل على الكود القديم وبتنجح بعد الإصلاح.

    python3 tools/test_li_markup.py -v
"""
import sys, pathlib, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stepqty, fitcheck, meta, syncdata_from_pages

INGS = ('<ul class="ings">'
        '<li class="ing"><span class="ing-q"><bdi>1 كوب</bdi></span> <span class="ing-n">مية</span></li>'
        '<li class="ing"><span class="ing-q"><bdi>2 كوب</bdi></span> <span class="ing-n">دقيق</span></li>'
        '</ul>')
STEPS = ('<ol class="steps">'
         '<li id="step-1"><p>حطي كوب المية في الحلة.</p></li>'
         '<li id="step-2"><p>ضيفي الدقيق وقلّبي.</p></li>'
         '</ol>')
PAGE = ('<article><h1>تجربة</h1>'
        '<ul class="facts"><li><b><bdi>٤٥</bdi></b><span>دقيقة</span></li>'
        '<li><b><bdi>٤</bdi></b><span>أفراد</span></li>'
        '<li><b><bdi>٥٠ ج</bdi></b><span>تكلفة</span></li></ul>'
        + INGS + STEPS + '</article>')


class TestIngredientRows(unittest.TestCase):
    def test_stepqty_rows_sees_attributed_li(self):
        self.assertEqual(len(stepqty.rows(INGS)), 2, "stepqty.rows شاف %d صف بدل 2" % len(stepqty.rows(INGS)))

    def test_fitcheck_rows_sees_attributed_li(self):
        self.assertEqual(len(fitcheck.rows(INGS)), 2, "fitcheck.rows شاف %d صف بدل 2" % len(fitcheck.rows(INGS)))

    def test_meta_counts_attributed_li(self):
        f = meta.fields(PAGE)
        self.assertIsNotNone(f, "meta.fields رجّع None (عدّ المكوّنات = 0)")
        self.assertEqual(f[3], 2, "meta عدّ %d مكوّن بدل 2" % f[3])

    def test_syncdata_reads_attributed_li(self):
        ings = syncdata_from_pages.ings_from_html(INGS)
        self.assertEqual(len(ings), 2, "syncdata قرأ %d صف بدل 2" % len(ings))


class TestSteps(unittest.TestCase):
    def test_stepqty_sees_attributed_step_li(self):
        # الخطوة بتقول كوبين مية والمقادير كوب واحد: لازم تتلقط (×2)
        steps = ('<ol class="steps"><li id="step-1"><p>حطي كوبين مية.</p></li></ol>')
        bad = stepqty.hits(INGS + steps)
        self.assertTrue(bad, "stepqty.hits ما لقطش خطوة فيها <li id=\"step-1\"> (شاف 0 خطوات)")

    def test_syncdata_sees_attributed_step_li(self):
        steps = syncdata_from_pages.steps_from_html(STEPS)
        self.assertEqual(len(steps), 2, "syncdata قرأ %d خطوة بدل 2" % len(steps))


if __name__ == "__main__":
    unittest.main()
