#!/usr/bin/env python3
"""A note that repeats must render once.

Some ingredient rows carry the same note twice: inside the name in brackets
(«سكر (للشربات)») and again in the small note under it («للشربات»). This pass drops
the small note when it merely repeats what the name already says, and leaves the
name, the quantity and every row where the two genuinely differ untouched.

The name is never rewritten: the source cross-check matches the source's own row
text against the page, so the row text has to stay as it is.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DUP = re.compile(r'<span class="ing-n">(.*?)\s*\(([^()]*)\)</span><em class="ing-sub">([^<]*)</em>')


def main():
    total = 0
    for path in sorted(list(ROOT.glob('r/*/index.html')) + list(ROOT.glob('docs/r/*/index.html'))):
        text = path.read_text(encoding='utf-8')

        def repl(m):
            nonlocal total
            if m.group(2).strip() == m.group(3).strip():
                total += 1
                return '<span class="ing-n">%s (%s)</span>' % (m.group(1), m.group(2))
            return m.group(0)

        new = DUP.sub(repl, text)
        if new != text:
            path.write_text(new, encoding='utf-8')
            print('  cleaned', path.relative_to(ROOT))
    print('fix_ingsub: %d repeated note(s) dropped' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
