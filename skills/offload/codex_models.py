"""Print Codex model slugs for a family (sol|terra|luna|astra), newest version first.

Usage: python codex_models.py <family>
Reads ~/.codex/models_cache.json, which Codex refreshes itself, so new versions appear without editing any skill.
Try the first slug; on a model-specific limit or model-not-found, fall back to the next.
"""
import json, re, sys
from pathlib import Path


def slugs(family, models):
    out = []
    for m in models:
        hit = re.fullmatch(rf"gpt-([\d.]+)-{re.escape(family)}", m.get("slug", ""))
        if hit and m.get("visibility") == "list":
            out.append((tuple(int(p) for p in hit.group(1).split(".")), m["slug"]))
    return [s for _, s in sorted(out, reverse=True)]


def demo():
    ms = [{"slug": s, "visibility": "list"} for s in ("gpt-6-sol", "gpt-6.1-sol", "gpt-5.6-sol", "gpt-6.1-terra")]
    ms.append({"slug": "gpt-7-sol", "visibility": "hide"})
    assert slugs("sol", ms) == ["gpt-6.1-sol", "gpt-6-sol", "gpt-5.6-sol"], slugs("sol", ms)
    assert slugs("terra", ms) == ["gpt-6.1-terra"]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--test":
        demo(); print("ok"); sys.exit()
    cache = json.loads((Path.home() / ".codex" / "models_cache.json").read_text(encoding="utf-8"))
    found = slugs(sys.argv[1], cache.get("models", []))
    if not found:
        sys.exit(f"no listed models for family {sys.argv[1]!r}")
    print("\n".join(found))
