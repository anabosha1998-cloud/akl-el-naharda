#!/usr/bin/env python3
"""يفشل لو أي ملف جافاسكريبت في الريبو غير صالح.

اتنين من ملفاتنا بيحرّكوا الموقع كله: assets/data.js و docs/assets/data.js. أي نص مقطوع أو مكرر فيهم
بيوقّف البحث والجدول وعجلة الحظ ومطبخ الإنقاذ عند الزائر، من غير أي رسالة على السيرفر.
الشيك ده بيمرّ على كل .js في الشجرة (r/، assets/، docs/، tools/) وبيرفض أي ملف مش صالح.

لو node موجود بيستخدم `node --check` (نفس اللي المتصفح بيعمله)، ولو مش موجود بيرجع لفحص بايثون:
تحليل JSON لمصفوفة window.RECIPES، وتوازن الأقواس والعلامات لأي ملف تاني.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for i, a in enumerate(sys.argv):
    if a == "--root" and i + 1 < len(sys.argv):
        ROOT = pathlib.Path(sys.argv[i + 1]).resolve()

NODE = shutil.which("node")


def py_check(path):
    """بديل بلا node: JSON صالح للمصفوفة، وتوازن الأقواس والاقتباسات لأي ملف."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    if "window.RECIPES" in txt:
        try:
            start = txt.index("[", txt.index("window.RECIPES"))
            arr, end = json.JSONDecoder().raw_decode(txt[start:])
        except Exception as e:  # noqa: BLE001
            return "RECIPES array is not valid JSON: %s" % e
        if not isinstance(arr, list) or not arr:
            return "RECIPES array is empty or not a list"
        return None
    depth = {"{": 0, "[": 0, "(": 0}
    pairs = {"}": "{", "]": "[", ")": "("}
    in_str = None
    prev = ""
    for ch in txt:
        if in_str:
            if ch == in_str and prev != "\\":
                in_str = None
        elif ch in "\"'`":
            in_str = ch
        elif ch in depth:
            depth[ch] += 1
        elif ch in pairs:
            depth[pairs[ch]] -= 1
            if depth[pairs[ch]] < 0:
                return "unbalanced %s" % ch
        prev = ch
    if in_str:
        return "unterminated string"
    bad = [k for k, v in depth.items() if v]
    if bad:
        return "unbalanced " + " ".join(bad)
    return None


def main():
    fails = []
    files = sorted(p for p in ROOT.rglob("*.js")
                   if "node_modules" not in p.parts and ".git" not in p.parts)
    mode = "node --check" if NODE else "python fallback (node not installed)"
    for p in files:
        rel = str(p.relative_to(ROOT))
        if NODE:
            r = subprocess.run([NODE, "--check", str(p)], capture_output=True, text=True)
            if r.returncode != 0:
                msg = (r.stderr or "").strip().splitlines()
                first = next((l for l in msg if "Error" in l), msg[-1] if msg else "invalid")
                fails.append((rel, first[:120]))
        else:
            why = py_check(p)
            if why:
                fails.append((rel, why))
    for rel, why in fails[:20]:
        print("FAIL js %-38s %s" % (rel, why))
    print("jscheck: %d file(s) checked with %s, %d failure(s)" % (len(files), mode, len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
