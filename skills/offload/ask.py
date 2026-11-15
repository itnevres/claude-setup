"""Send a prompt (+ optional files) to a free cloud model and print the reply.

Usage: python ask.py <gemini|nemotron|nemotron-ultra|dots|any/openrouter-model-id> "prompt" [file ...]
Keys:  GEMINI_API_KEY (aistudio.google.com/apikey), OPENROUTER_API_KEY (openrouter.ai/keys)
Override models with OFFLOAD_GEMINI_MODEL / OFFLOAD_NEMOTRON_MODEL / OFFLOAD_NEMOTRON_ULTRA_MODEL / OFFLOAD_DOTS_MODEL.
"""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path

PROVIDERS = {  # name: (endpoint, key env var, model env var, default model)
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
               "GEMINI_API_KEY", "OFFLOAD_GEMINI_MODEL", "gemini-flash-latest"),
    "nemotron": ("https://openrouter.ai/api/v1/chat/completions",
                 "OPENROUTER_API_KEY", "OFFLOAD_NEMOTRON_MODEL", "nvidia/nemotron-3.5-super-vl:free"),
    "nemotron-ultra": ("https://openrouter.ai/api/v1/chat/completions",
                       "OPENROUTER_API_KEY", "OFFLOAD_NEMOTRON_ULTRA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free"),
    "dots": ("https://openrouter.ai/api/v1/chat/completions",
             "OPENROUTER_API_KEY", "OFFLOAD_DOTS_MODEL", "dots-studio/dots-3-note-preview:free"),
}


def build_prompt(prompt, files):
    parts = [prompt]
    for f in files:
        parts.append(f"\n\n===== FILE: {f} =====\n{Path(f).read_text(encoding='utf-8', errors='replace')}")
    return "".join(parts)


def main():
    if len(sys.argv) < 3 or (sys.argv[1] not in PROVIDERS and "/" not in sys.argv[1]):
        sys.exit(__doc__)
    # A name with a slash is an OpenRouter model id, used as given (e.g. inclusionai/ling-3.2-flash:free).
    url, key_env, model_env, default_model = PROVIDERS.get(
        sys.argv[1], ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", "", sys.argv[1]))
    key = os.environ.get(key_env)
    if not key:
        sys.exit(f"{key_env} not set")
    body = {"model": os.environ.get(model_env, default_model),
            "messages": [{"role": "user", "content": build_prompt(sys.argv[2], sys.argv[3:])}]}
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:2000]}")
    sys.stdout.reconfigure(encoding="utf-8")
    print(data["choices"][0]["message"]["content"])


if __name__ == "__main__":
    main()
