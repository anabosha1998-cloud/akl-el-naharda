# ناكل إيه النهاردة

## Pre-publish check

`python3 preflight.py` from the repo root checks every page against its own path (canonical, og:url, og:image, directory links, share tags) and exits 1 on any mismatch. `audit/canonical-aliases.json` lists the one deliberate exception: `r/hummus` is a merged duplicate whose canonical points at `r/hommos-tahina`. The full content gate (counts, sources, sitemap, spelling) is the same run plus the content checks.
