"""Walk the delegate chain for ONE implementer task, outside Claude's context.

  python chain.py --tier sonnet --worktree <scratch worktree> --brief brief.md \
      --verify "npm test -- foo" [--min-tests 12] [--allow "src/**" ...] [--protect "test/**" ...] [--task T3]
  python chain.py --stats        # success rate per model, from hops.jsonl
  python chain.py --test         # self-check

Hops: free models through OpenCode -> Antigravity agy (Google plan quota) -> Codex. Each hop: run, check the diff, run --verify HERE (never
trust the model's own claim), one retry with the failing output, else stash and move on. Launch it with
run_in_background and read only the last line:
  RESULT done    -> exit 0, work committed in the worktree
  RESULT failed  -> exit 2, every hop failed: Anthropic floor
  RESULT parked  -> exit 3, Codex usage limit: wait for the reset, do not burn Anthropic on it
A model that 404s is recorded dead and skipped from then on; a pool that hits its free cap is skipped
until the cap resets. Every hop is appended to hops.jsonl so the roster can be pruned on evidence.
"""
import argparse, fnmatch, json, os, re, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).parent
STATE, HOPS = HERE / "chain_state.json", HERE / "hops.jsonl"
RUN, CUR, DONE = HERE / "running", {}, threading.Event()   # heartbeat: running/<task>.json, read by the pane
JOBS = HERE / "jobs.jsonl"   # start/result events per run, read by the delegate-chain pane
OC = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ai.opencode.desktop/resources/opencode-cli.exe"
AGY = Path(os.environ.get("LOCALAPPDATA", "")) / "agy/bin/agy.exe"   # Antigravity CLI (Google AI Pro plan quota)
OUT = HERE / "hop-out"   # raw hop transcripts. Never next to the brief: a brief inside the worktree made them
                         # count as model edits outside --allow (15 of 26 such failures, 2026-12-02..16).

# ROSTER. Edit here when models rotate (list: `opencode-cli models`, openrouter.ai/models?q=free).
# OpenRouter ids must also be declared in opencode.json or OpenCode will not find them.
# nvidia/ ids use the NVIDIA key stored in OpenCode (own quota pool, ~40 RPM); no opencode.json entry needed.
# Order = measured success (`--stats`); pools alternate so one cap doesn't sink the next hop.
# 2026-11-24 reorder: ERNIE 10/17, DeepSeek Zen 10/23; dropped Inkling x2 (0/5, dead) and Ling (0/6).
# NVIDIA GLM 5.3 Flash / DeepSeek are untested on real tasks; Nemotron Ultra 0/6 (strays outside --allow).
# 2026-11-25 (vendor benchmarks, untested here): + Particle-1 (DeepSeek V4.1 Flash RL'd for ~45% fewer
# tokens, same pass rate per Particle), + Nemotron 3.5 Super VL (~71% SWE-bench Verified, secondary source),
# + Nemotron 3.5 Lightning leads haiku (51.6% SWE-bench Verified on NVIDIA's card; Flint has no score).
# Real success excluding caps: ERNIE 10/13, DeepSeek Zen 10/16. Logs outrank vendor numbers when reordering.
FREE = {
    "haiku": ["opencode/nemotron-3.5-lightning-free", "opencode/glm-5.3-flash-free", "opencode/flint-40b-free",
              "openrouter/cohere/north-mini-code:free", "openrouter/inclusionai/ling-3.2-flash:free"],
    # 2026-12-16: dropped ERNIE (free tier ended 12-06), Particle-1 (0/16) and NVIDIA DeepSeek (0/8, 7x no diff).
    "sonnet": ["opencode/deepseek-v4.1-flash-free", "nvidia/z-ai/glm-5.3-flash",
               "nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia/nvidia/nemotron-3-ultra-550b-a55b"],
    "opus": [],   # measured 2026-10/11: free models fail Opus-tier work (10+ red tests). Straight to Codex.
    "fable": [],
}
# Antigravity (agy): two plan quota pools, "agy-claude" and "agy-gemini" (`agy usage`). Runs after the free models,
# before Codex: Codex caps parked 8 runs 2026-12-02..16. Gemini 4: Neon ranks above Carbon on Arena's coding
# index (#5 vs #7), Hydrogen is the light model. Untested here as of 2026-12-16: reorder by `--stats`.
# "claude-<family>-*-<effort>" resolves to the newest version `agy models` lists (newest_agy). Gemini stays pinned:
# its variants are ranked by name (Neon/Carbon/Hydrogen), not by version.
AGY_FALLBACK = "5-5"   # used only when `agy models` cannot be read
AGY_ROSTER = {
    "haiku": [],
    "sonnet": ["gemini-4-neon-high", "claude-sonnet-*-high"],
    "opus": ["claude-opus-*-high", "gemini-4-neon-xhigh"],
    "fable": ["claude-opus-*-high", "gemini-4-carbon-high"],
}
CODEX = {"haiku": "luna", "sonnet": "terra", "opus": "sol", "fable": "astra"}

# No bare "404": a model writing an HTTP handler would get itself marked dead.
DEAD = re.compile(r"no longer available|unavailable for free|model not found|model_not_found|not supported when using Codex|not a valid model|no endpoints found|not recognized as a known model", re.I)
# Zen's cap ("Free usage limit reached") looks account-wide; reset time unknown, so the pool rests 12h.
CAP = re.compile(r"free usage limit|free-models-per-day|free-limit|daily limit|usage limit|try again at", re.I)
INFRA = re.compile(r"\b429\b|rate.?limit|quota|upstream|provider reported an error|idle timeout|EPERM|Traceback", re.I)


def classify(text):
    """dead | cap | infra | None, from a harness's output."""
    for name, rx in (("dead", DEAD), ("cap", CAP), ("infra", INFRA)):
        if rx.search(text):
            return name
    return None


def matches(path, globs):
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.replace("**/", "")) for g in globs)


def load_state():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {"dead": {}, "cooldown": {}}


def pool(model):
    if model.startswith("claude-"):
        return "agy-claude"
    if model.startswith("gemini-"):
        return "agy-gemini"
    return model.split("/")[0] if "/" in model else "codex"  # "opencode" (Zen), "openrouter", "nvidia", "codex"


def newest_agy(pattern, listing):
    """"claude-opus-*-high" + the text of `agy models` -> newest matching slug. No "*" -> returned as is."""
    if "*" not in pattern:
        return pattern
    rx = re.compile(r"(?m)^" + re.escape(pattern).replace(r"\*", r"(\d+(?:-\d+)*)") + r"(?=\s|$)")
    found = [(tuple(int(n) for n in m.group(1).split("-")), m.group(0)) for m in rx.finditer(listing)]
    return max(found)[1] if found else pattern.replace("*", AGY_FALLBACK)


def agy_listing():
    return sh([str(AGY), "models"], HERE, 60)[1]


def agy_pools_out():
    """Pools whose 5-hour or weekly quota is used up, from `agy usage --json`: {pool: reset epoch}."""
    names = {"Gemini Models": "agy-gemini", "Claude and GPT models": "agy-claude"}
    try:
        data = json.loads(sh([str(AGY), "usage", "--json"], HERE, 60)[1].strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {}
    out = {}
    for g in data.get("command", {}).get("data", {}).get("groups", []):
        for b in g.get("buckets", []):
            if b.get("remaining_fraction", 1) <= 0.02 and g.get("name") in names:
                t = b.get("reset_time")
                when = time.mktime(time.strptime(t[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone if t else time.time() + 5 * 3600
                out[names[g["name"]]] = max(out.get(names[g["name"]], 0), when)
    return out


def sh(cmd, cwd, timeout=120, **kw):
    # Drop $PWD: OpenCode takes its project root from it, and Git Bash leaves the LAUNCHING shell's folder
    # there. With it set, a model's sandbox root was the parent folder and it edited a sibling repo
    # (seen 2026-11-13). Unset, OpenCode uses the real cwd. (Setting it to a Windows path hangs OpenCode.)
    kw["env"] = {k: v for k, v in (kw.get("env") or os.environ).items() if k != "PWD"}
    try:
        # stdin closed: `opencode run` waits on an open stdin forever, printing nothing (the "silent hang").
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, stdin=subprocess.DEVNULL, **kw)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        out = e.stdout or b""
        return 124, (out.decode("utf-8", "replace") if isinstance(out, bytes) else out) + "\nTIMEOUT"


def pid_alive(pid):
    """Windows liveness. Never os.kill(pid, 0): on Windows that calls TerminateProcess and kills the process."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.get_last_error() == 5   # ERROR_ACCESS_DENIED: process exists, we just cannot query it
    try:
        code = wintypes.DWORD()
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def prune_running(keep):
    """Startup: delete running/*.json whose pid is dead, whose beat is older than 2*timeout, or that is corrupt.
    Never touches `keep` (the task this run is about to write) or a live, fresh file."""
    if not RUN.is_dir():
        return
    for f in RUN.glob("*.json"):
        if f.stem == keep:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if pid_alive(d["pid"]) and time.time() - float(d["beat"]) <= 2 * float(d["timeout"]):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            pass   # unreadable or corrupt: delete
        f.unlink(missing_ok=True)


def heartbeat(a):
    """Every 10s: who is alive, which hop, how long, and whether the worktree is changing (progress hint)."""
    RUN.mkdir(exist_ok=True)
    f, tmp = RUN / f"{a.task}.json", RUN / f"{a.task}.tmp"
    last_change = time.time()
    seen = (0, 0.0)
    while not DONE.is_set():
        files = [l[3:].strip().strip('"') for l in git(a.worktree, "--no-optional-locks", "status", "--porcelain").splitlines()]
        mt = 0.0
        for n in files:
            try:
                mt = max(mt, (Path(a.worktree) / n).stat().st_mtime)
            except OSError:
                pass
        if (len(files), mt) != seen:
            seen, last_change = (len(files), mt), time.time()
        tmp.write_text(json.dumps({"pid": os.getpid(), "task": a.task, "tier": a.tier, **CUR, "timeout": a.timeout,
                                   "beat": time.time(), "changed": len(files), "last_change": last_change}))
        os.replace(tmp, f)
        DONE.wait(10)
    f.unlink(missing_ok=True)


def git(wt, *a):
    return sh(["git", *a], wt)[1].strip()


def run_opencode(model, brief, wt, timeout):
    env = dict(os.environ, OPENCODE_CONFIG=str(HERE / "opencode.json"))
    code, out = sh([str(OC), "run", "--standalone", "--format", "json", "-m", model, brief], wt, timeout, env=env)
    return out + ("" if '"text"' in out else "\nNO FINAL TEXT")


def run_agy(model, brief, wt, timeout):
    # accept-edits: workspace edits auto-approved. agy-settings.json allows test runners, read-only git and
    # read-only file cmdlets (chained with ; or | only), denies the web. A denied call ENDS a headless run.
    # Without the cmdlet rule, Claude Opus ended its run on its first PowerShell file listing (2026-12-17).
    brief = ("Headless run: a shell command that is not a test runner, read-only git, or a read-only file cmdlet "
             "(Get-ChildItem, Get-Content, Select-String) is denied and ends your run. Prefer your file tools.\n\n" + brief)
    code, out = sh([str(AGY), "-p", brief, "--model", model, "--output-format", "json", "--mode", "accept-edits",
                    "--settings", str(HERE / "agy-settings.json"), "--print-timeout", f"{timeout}s"], wt, timeout + 60)
    return out


def run_codex(slug, brief, wt, timeout):
    return sh(["codex", "exec", "-s", "workspace-write", "-C", str(wt), "-m", slug, brief], wt, timeout)[1]


def count_tests(out):
    """Passing tests in a verify log: pytest/jest "12 passed", unittest "Ran 12 tests", node --test / TAP "pass 12"."""
    for pat in (r"(\d+)\s+(?:passed|pass\b|tests? passed|ok\b)", r"Ran (\d+) tests?",
                r"(?m)^\S{0,4}\s*pass\s+(\d+)\s*$"):  # \S{0,4}: node's "ℹ" or "#" prefix, also when mis-decoded
        if counts := [int(n) for n in re.findall(pat, out)]:
            return max(counts)
    return 0


def check(wt, base, a):
    """Why this attempt is not acceptable, or None. Runs the verify command itself."""
    changed = [l.split(None, 1)[-1].strip('"') for l in git(wt, "status", "--porcelain").splitlines()]
    changed += git(wt, "diff", "--name-only", base, "HEAD").split()
    if not changed:
        return "no diff", ""
    if a.allow and (off := [f for f in changed if not matches(f, a.allow)]):
        return f"touched files outside --allow: {off[:3]}", ""
    existed = set(git(wt, "ls-tree", "-r", "--name-only", base).splitlines())
    if a.protect and (bad := [f for f in changed if f in existed and matches(f, a.protect)]):
        return f"edited protected files: {bad[:3]}", ""
    code, out = sh(a.verify, wt, a.verify_timeout, shell=True)
    tail = "\n".join(out.splitlines()[-40:])
    if code != 0:
        return f"verify exit {code}", tail
    if a.min_tests and (n := count_tests(out)) < a.min_tests:
        return f"verify ran {n} tests, need {a.min_tests}", tail
    return None, tail


def attempt(run, model, a, base, log):
    """One hop: run, check, one retry with the failing output. Returns (ok, reason)."""
    brief = a.brief_text
    for n in (1, 2):
        CUR.update(model=model, hop=n, hop_start=time.time())
        out = run(model, brief, a.worktree, a.timeout)
        OUT.mkdir(exist_ok=True)
        raw = OUT / f"hop-{a.task}-{re.sub(r'[^A-Za-z0-9.-]+', '_', model)}-{n}.out"
        raw.write_text(out, encoding="utf-8", errors="replace")   # for debugging a hop; do not read by default
        why, tail = check(a.worktree, base, a)
        kind = classify(out[-6000:]) if why else None
        if why is None:
            git(a.worktree, "add", "-A")
            git(a.worktree, "commit", "-q", "-m", f"delegate({model}): {a.task}")
            return True, "done"
        state = load_state()   # re-read: a parallel chain may have written since this hop began (lost dead marks)
        if kind == "dead":
            state["dead"][model] = time.strftime("%Y-%m-%d")
        elif kind == "cap":
            state["cooldown"][pool(model)] = time.time() + 12 * 3600
        if kind:
            STATE.write_text(json.dumps(state, indent=1))
            why = f"{kind}: {why}"
        log(f"  {model} try {n}: {why}")
        if kind or not tail or n == 2:   # infra failure or nothing to learn from: no retry
            break
        brief = (a.brief_text + "\n\nYour previous attempt is still in the working tree. The verify command "
                 f"`{a.verify}` failed. Fix it without loosening any check. Last lines:\n{tail}")
    if git(a.worktree, "status", "--porcelain"):
        git(a.worktree, "stash", "push", "-u", "-m", f"delegate: {model} failed {a.task}")
    if git(a.worktree, "rev-parse", "HEAD") != base:
        git(a.worktree, "branch", "-f", f"delegate-failed-{a.task}-{int(time.time())}", "HEAD")  # keep the trail
        git(a.worktree, "reset", "-q", "--hard", base)
    return False, why


def stats():
    rows = [json.loads(l) for l in HOPS.read_text().splitlines()] if HOPS.exists() else []
    by = {}
    for r in rows:
        by.setdefault(r["model"], []).append(r["ok"])
    for m, v in sorted(by.items(), key=lambda x: -sum(x[1]) / len(x[1])):
        print(f"{sum(v):3}/{len(v):<3} {m}")
    print("dead:", load_state()["dead"])


def demo():
    assert classify("poolside/laguna-s-2.1:free is no longer available on OpenRouter") == "dead"
    assert classify("Free usage limit reached. Connect a provider") == "cap"
    assert classify("Rate limit exceeded: free-models-per-day-high-balance") == "cap"
    assert classify("Upstream idle timeout exceeded") == "infra"
    assert classify("all good, 12 passed") is None
    assert matches("src/a/b.ts", ["src/**"]) and not matches("docs/x.md", ["src/**"])
    assert matches("b.test.ts", ["**/*.test.ts"])
    assert pool("claude-opus-5-5-high") == "agy-claude" and pool("gemini-4-neon-high") == "agy-gemini"
    ls = "claude-opus-5-5-high\tOpus\nclaude-opus-5-6-low\tx\nclaude-opus-5-6-high\tx\nclaude-sonnet-5-5-high\tx\n"
    assert newest_agy("claude-opus-*-high", ls) == "claude-opus-5-6-high"
    assert newest_agy("claude-opus-*-high", ls + "claude-opus-6-high\tx") == "claude-opus-6-high"
    assert newest_agy("claude-sonnet-*-high", ls) == "claude-sonnet-5-5-high"
    assert newest_agy("claude-opus-*-high", "error") == "claude-opus-5-5-high"
    assert newest_agy("gemini-4-neon-high", ls) == "gemini-4-neon-high"
    assert pool("gpt-6.1-sol") == "codex" and pool("nvidia/z-ai/glm-5.3-flash") == "nvidia"
    print("ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=list(FREE)); ap.add_argument("--worktree", type=Path)
    ap.add_argument("--brief", type=Path); ap.add_argument("--verify"); ap.add_argument("--task", default="task")
    ap.add_argument("--min-tests", type=int, default=0)
    ap.add_argument("--allow", nargs="*", default=[]); ap.add_argument("--protect", nargs="*", default=[])
    ap.add_argument("--timeout", type=int, default=1200); ap.add_argument("--verify-timeout", type=int, default=900)
    ap.add_argument("--no-free", action="store_true"); ap.add_argument("--no-codex", action="store_true")
    ap.add_argument("--no-agy", action="store_true")
    ap.add_argument("--agy-model", choices=["opus", "sonnet"], help="print the newest agy slug of that family")
    ap.add_argument("--stats", action="store_true"); ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.agy_model:
        return print(newest_agy(f"claude-{a.agy_model}-*-high", agy_listing()))
    if a.test:
        return demo()
    if a.stats:
        return stats()
    if not (a.tier and a.worktree and a.brief and a.verify):
        ap.error("--tier --worktree --brief --verify are required")
    a.brief_text = a.brief.read_text(encoding="utf-8")
    if len(a.brief_text) > 28000:
        sys.exit("brief over 28k chars: Windows cannot pass it as an argument. Trim it or point at files.")
    if git(a.worktree, "status", "--porcelain"):
        sys.exit("worktree is dirty: commit or stash first, so a failed hop can be stashed cleanly")
    base = git(a.worktree, "rev-parse", "HEAD")
    trail = []
    prune_running(a.task)

    def job(**kw):
        with JOBS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "task": a.task, "tier": a.tier, **kw}) + chr(10))

    job(event="start")
    threading.Thread(target=heartbeat, args=(a,), daemon=True).start()

    def log(s):
        print(s, flush=True)

    def record(model, ok, why):
        trail.append(f"{model} {'done' if ok else 'failed (' + why + ')'}")
        with HOPS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M"), "tier": a.tier, "model": model, "ok": ok,
                                "why": why, "task": a.task}) + "\n")

    def finish(word, code):
        line = (f"RESULT {word} task={a.task} base={base[:9]} head={git(a.worktree, 'rev-parse', '--short', 'HEAD')}"
                f" | {' -> '.join(trail) or 'no hop ran'}")
        job(event="result", line=line)
        DONE.set()
        time.sleep(0.2)   # let the heartbeat thread delete its file
        print(line)
        sys.exit(code)

    for model in ([] if a.no_free else FREE[a.tier]):
        st = load_state()
        if model in st["dead"] or st["cooldown"].get(pool(model), 0) > time.time():
            log(f"  skip {model}: {'dead' if model in st['dead'] else 'pool capped'}")
            continue
        ok, why = attempt(run_opencode, model, a, base, log)
        record(model, ok, why)
        if ok:
            finish("done", 0)
    if not a.no_agy and AGY.exists():
        out_pools = agy_pools_out()
        listing = agy_listing()
        for model in [newest_agy(m, listing) for m in AGY_ROSTER[a.tier]]:
            st = load_state()
            if model in st["dead"] or max(st["cooldown"].get(pool(model), 0), out_pools.get(pool(model), 0)) > time.time():
                log(f"  skip {model}: {'dead' if model in st['dead'] else 'quota used up'}")
                continue
            ok, why = attempt(run_agy, model, a, base, log)
            record(model, ok, why)
            if ok:
                finish("done", 0)
    if not a.no_codex:
        sys.path.insert(0, str(HERE))
        from codex_models import slugs
        cache = json.loads((Path.home() / ".codex/models_cache.json").read_text(encoding="utf-8"))
        for slug in slugs(CODEX[a.tier], cache.get("models", [])):
            st = load_state()
            if slug in st["dead"] or st["cooldown"].get("codex", 0) > time.time():
                log(f"  skip {slug}: {'dead' if slug in st['dead'] else 'pool capped'}")   # was missing: 12 wasted hops
                continue
            ok, why = attempt(run_codex, slug, a, base, log)
            record(slug, ok, why)
            if ok:
                finish("done", 0)
            if not why.startswith(("dead", "cap", "infra")):
                break   # a real verify failure: an older version will not do better
        if trail and "failed (cap" in trail[-1]:
            finish("parked (Codex usage limit; retry after its reset)", 3)
    finish("failed", 2)


if __name__ == "__main__":
    main()
