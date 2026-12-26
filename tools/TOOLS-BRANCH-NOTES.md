# The tools branch: what lands, how it was proved, what to know before touching publish.py

Branch `tools-gate-defects`, landing 00:05 on 26 December as the only change in that window. Gate
and publish chain only; no content. This note is for whoever lands it, reverts part of it, or next
opens `tools/publish.py`.

It lives in `tools/` rather than the repo root because `deploy_docs.py` treats every root file that
is not `README.md` as a site file: a root `.md` here would be mirrored into `docs/` and served.

## Landing state

The branch bases on 55bc328. main has moved since: e13e264 carries the keyword work and the dates
for the 57 pages it touched, and it changes no file this branch changes, so the landing is a merge
and not a fast-forward. Verified on a copy of the branch with e13e264 merged in:

    python3 tools/gate.py                    # local gate: PASS (0 failures)
    python3 tools/deploy_docs.py --check     # 1198 site file(s) identical to the tree
    python3 tools/planlist.py --check        # 501 option(s) match data.js
    python3 tools/sitemaplastmod.py --check  # every lastmod matches the page's own history

The gate takes about 57 seconds there, so give the window room for it.

## The eleven commits, in order

| # | commit | one line |
|---|---|---|
| 1 | b3aa1bb | `deploy_docs --check` fails on a file published under `docs/` that the tree does not have |
| 2 | affee6a | `planlist` treats a non-matching anchor as a failure; the gate counts the planner datalist against `data.js` |
| 3 | 681e96c | `hubsync` stops on a crashed search-card rebuild; the gate counts search cards against `data.js` |
| 4 | a828702 | `fix_alias_recipe` never walks the `docs/` mirror |
| 5 | 2e47119 | `publish.py`: the fixers run before the gate, and a non-fatal drift report says what they would change |
| 6 | dd5a8b4 | `sitemaplastmod --write` joins the fixer chain |
| 7 | 44af47c | `restcheck`: delete the selftest the merge left shadowed |
| 8 | 9f61dd2 | the gate runs `restcheck --selftest`, which `BUILD_ORDER.md` already said it ran |
| 9 | 2f8a642 | `fix_plurals` is the last writer before the mirror |
| 10 | 21b865f | the fixer order is a dependency chain the code enforces (restnote joins the chain here) |
| 11 | 16aec63 | the dates are stamped after the commit that moved them, as a second dates-only commit |

Each one is revertable alone. 2f8a642 is a one-line move; 21b865f is the structure the rest of the
publish commits rely on, so revert it last.

## The four defects the audit found, and how to re-run each proof

The convention in all four: plant the defect, watch the old tool pass it and the new tool stop on
it. Every tool now has a `--selftest` that does this on its own copy of the tree.

### 1. `deploy_docs.py --check` was blind to extra published files (b3aa1bb)

Check mode printed "published but not a site file" and pruned nothing, and only write mode counted
`pruned`, so `if changed or pruned: return 1` could never fire for an extra file. `gate.
docsmirrorcheck` is that subprocess alone, and `.githooks/pre-push` and `publish.py` both read exit
0 as "the mirror is the tree", so a page that existed only inside `docs/` was served with every
check green.

Re-run it:

    mkdir -p docs/r/retired-dish
    echo notes > docs/notes.txt
    printf '<!doctype html>\n' > docs/r/retired-dish/index.html
    python3 tools/deploy_docs.py --check      # exit 1: "2 file(s) (0 stale, 2 published but not a site file)"
    rm -rf docs/r/retired-dish docs/notes.txt
    python3 tools/deploy_docs.py --check      # exit 0: "1198 site file(s) identical to the tree"
    python3 tools/deploy_docs.py --selftest   # PASS on the new code, FAIL on the old one

The old code printed both lines and exited 0 on the planted tree.

### 2. `planlist.py` reported a no-op as done (affee6a)

`new, n = re.subn(...)` discarded `n` and then compared strings, so a page whose `<datalist
id="recipeNames">` anchor had moved printed "(already current)" and exited 0 having written nothing.
Nothing counted the datalist against `data.js` either, which is how the planner sat 16 Saudi dishes
behind the catalogue without any check noticing.

Re-run it (the planted anchor proof used a copy of `planner/index.html` with the id renamed and the
real `data.js`):

    cp -r . /tmp/planproof && cd /tmp/planproof
    sed -i 's/<datalist id="recipeNames">/<datalist id="recipeNamesList">/' planner/index.html
    python3 tools/planlist.py            # "FAIL: the datalist anchor matched 0 time(s) ... nothing written", exit 1
    python3 tools/planlist.py --check    # on the real tree today: "485 option(s) against 501 title(s)", exit 1
    python3 tools/planlist.py --selftest # PASS: moved anchor caught, short list caught

The old code printed "(already current)" and exited 0 on the moved anchor.

### 3. `hubsync.py` ignored a crashed rebuild, and nothing counted the cards (681e96c)

`hubsync` ran `searchcards.py --write` and printed stdout or stderr without reading the return code,
so a crashed rebuild was printed as text and the publish carried on with the old cards. And deleting
the koshari card from `search/index.html` passed the whole gate.

Re-run it:

    # the return code: a tree where searchcards.py exits 3
    python3 tools/hubsync.py             # now exits 1: "the search-card rebuild FAILED (exit 3), nothing published"
    # the count: copy search/index.html, drop one card's data-id, run the check on it
    python3 tools/searchcards.py --check     # 501 cards for 501 recipes, both pages
    python3 tools/searchcards.py --selftest  # PASS: an intact page passes, one card removed fails

### 4. `fix_alias_recipe.py` stripped the mirror (a828702)

`ROOT.rglob("*/index.html")` reached into `docs/`, and `here` was computed relative to `ROOT`, so
every mirror page - whose canonical points at the root URL - looked like an alias and lost its
Recipe node: 501 mirror pages went to 0 while the root pages were fine. Only `publish.py`'s ordering
saved the site, because `deploy_docs.py` runs later and re-copies.

Re-run it:

    python3 tools/fix_alias_recipe.py --selftest   # PASS: the tree's alias loses its Recipe, both mirror pages keep theirs
    python3 tools/fix_alias_recipe.py              # on a clean tree: "0 aliased page(s) cleaned"

The old code reported "3 aliased page(s) cleaned" on a three-page tree with a two-page mirror and
took the mirror's Recipe nodes from 2 to 0.

## The three ordering dependencies the publish now enforces

`publish.py` checks these before it runs anything (`order_problems()`), and exits with the reason if
a reorder breaks one. They are dependencies, not preferences:

1. `restnote.py` before `hubsync.py`, and before `cardtime`, `searchcards`, `relate`. The hub and
   search cards are built from the rest line it writes; a card built before it has no rest crest and
   fails the rest check afterwards. Before this branch `restnote` was not in the chain at all.
2. Every page writer before `sitemaplastmod.py`. It stamps each page's date from what the writers
   changed.
3. `fix_plurals.py` last, immediately before `deploy_docs.py`. Any writer after it can put
   «12 أفراد» back and the mirror then carries it - that is what happened with the 74 forms in
   `docs/faransi`.

`tools/BUILD_ORDER.md` documents the same three edges in Arabic.

## Two limits worth knowing

- **The dates lag one batch without the second commit.** A page's date comes from the commit that
  changed it, so stamping before the commit publishes the previous commit's date - which is exactly
  what the reviewer found on `r/balonat-batatis` and `r/makserat-siniya-moqarmesha`. 16aec63 closes
  it: after the main commit is pushed, `date_commit()` runs `sitemaplastmod --write` against the
  history that now includes it, and if anything moved, makes a second commit touching only date
  fields and the mirror, gates it, and pushes it. Two commits; the second is trivially reviewable.
  Do not "simplify" it back into one commit by stamping earlier, and do not amend the first commit
  to carry the dates: that would push a tree the gate never judged.
- **The gate takes about 57 seconds in a full clone** (it was about 40 before `sitemaplastmod` ran
  inside it). Nothing in `publish.py` depends on a timeout, but a script or a window step that
  assumed 40 seconds has less headroom.

## If you are about to touch `publish.py`

- `FIXERS` is a list of `(step, args)`. `restnote.py` and `sitemaplastmod.py` need `--write`: they
  print a diff and write nothing without it, which is how the first `sitemaplastmod` run in the
  chain did nothing and the gate failed again on the same two pages.
- The flow sits under `if __name__ == "__main__":`, so `import publish` gives you `FIXERS`,
  `order_problems()` and `date_commit()` without running a publish.
- The drift report is non-fatal by design: it prints one line per parity check and appends the block
  to `.git/publish-drift.log`. If a publish needed a fixer run, read that log - it is the record
  that something bypassed the pipeline.
- The gate runs after the fixers, so anything the fixers cannot repair (bad content, unsafe
  instructions, broken structured data, a mirror that is not the tree) is what still stops a
  publish. Do not move it back to the top: that turns every drift into a blocked publish.
- **Proof runs must be structurally unable to reach the network.** During this branch a copy had its
  `pushflow.py` replaced by a stub that was never committed; one `git reset --hard` restored the
  real one and the date step pushed a temporary branch and posted a commit status before refusing
  to touch main. Nothing landed, but the lesson is the rule: commit the stub, or run the copy with
  no credentials, or with no network. A proof that can push is a rehearsal.

## ملاحظة للي بعدي: ملفات اللِدجر مش في الشجرة

`make_gate_record.py` محتاج أربع ملفات شغّالة مش متتبَّعة: `sources.json`، `derived.json`، `hacks.json`، `audit-verdicts.json`. مكانها الأصلي هو نسخة النشر، وبتوصل مع الحزم (`/downloads/*.tarball`)، مش مع الريبو.

لو السجل (`audit/gate-record.json`) بقى قديم بعد تعديل في `audit/srcqty.json` أو `citations.json` أو `srcserves.json`، متولّدوش من غير الأربعة — الأداة بترفض وده صح، لأن الكتابة من غيرهم بتستبدل المدخلات المتتبَّعة بمدخلات فاضية. رجّع الأربعة من أحدث حزمة لِدجر، وبعدها شغّل `make_gate_record.py`، وبعدها البوابة.
