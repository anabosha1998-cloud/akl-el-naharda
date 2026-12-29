#!/usr/bin/env python3
"""الدفع من غير ما حد يقدر يبلع كود البوابة.

`gate | grep && push` بيدفع والبوابة حمرا، لأن grep بيرجّع نجاح لما يلاقي سطر. الملف ده
بيخلي الدفع يستحيل من غير بوابة خضرا: بيشغّل البوابة، بيقرا كود الخروج بتاعها (مش نص
مطبوع)، ولو مش صفر بيقف. وبعدين بس بينادي pushflow.

    python3 tools/push_after_gate.py [--root DIR]
"""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if "--root" in sys.argv:
    ROOT = pathlib.Path(sys.argv[sys.argv.index("--root") + 1]).resolve()

g = subprocess.run([sys.executable, str(ROOT / "tools" / "gate.py")], cwd=str(ROOT),
                   capture_output=True, text=True)
tail = (g.stdout or g.stderr).strip().splitlines()
print("\n".join(tail[-3:]))
if g.returncode != 0:
    print("push_after_gate: البوابة فشلت (exit %d) — مفيش دفع" % g.returncode)
    sys.exit(1)
sys.path.insert(0, str(ROOT / "tools"))
import pushflow  # noqa: E402
sys.exit(pushflow.push_checked(str(ROOT), True))
