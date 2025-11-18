#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Terminal Bench — Per-Difficulty Package Validator
(strict hyphenated naming for ALL tasks)
--------------------------------------------------------------------

Strict on *task folder name* (hyphenated, lower-case):

  <uuid>-terminal-bench-<slug>-(easy|medium|hard)

STRICT directory naming (ALL tasks - NO underscores accepted):
  - ONLY hyphenated: model-run-logs (NOT model_run_logs)
  - ONLY hyphenated: sft-task (NOT sft_task)
  - ONLY hyphenated: golden-solution-log (NOT golden_solution_log)

HARD-ONLY VARIANT (Tencent):
  Auto-detected by presence of claude-sonnet-4-5-20250929 directory.
  Additional requirements:
  - ONLY 2 models allowed: golden-solution-log, claude-sonnet-4-5-20250929
  - Test case names MUST match exactly between oracle and SOTA
  - No extra model directories permitted
  - Oracle must PASS, SOTA must FAIL

STANDARD VARIANT:
  - 3-4 models required (depends on difficulty)
  - Standard expectations apply

Other checks:
  - required files and tests folder
  - model directories contain expected artifacts
  - each required model has exactly one run dir named exactly the task name
  - SFT rule: any *.ipynb in sft-task/ whose final difficulty token before
    ".ipynb" matches the task difficulty (optionally followed by -sft)
"""

import argparse
import json
import re
import sys
import shutil
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import uuid4

# -----------------------
# Version banner
# -----------------------
VERSION = "v2.6.0-auto-zip-extraction"

# -----------------------
# Config
# -----------------------

ALLOWED_DOMAINS = {
    # Engineering / Dev
    "software-engineering","software-development","application-development","frontend-development",
    "build-and-deployment","ui-ux-optimization","games-development","algorithm-design",
    "system-administration","file-operations","file-system","security","protocol-analysis","debugging",
    # Data & ML
    "data-science","data-analysis","data-preprocessing","data-querying","machine-learning",
    "model-training","scientific-computing","mathematics",
    # Other
    "personal-assistant",
}
ALLOWED_DOMAINS_LC = {d.lower() for d in ALLOWED_DOMAINS}

REQUIRED_TASK_FILES = {
    "Dockerfile","docker-compose.yaml","run-tests.sh","solution.sh","task.yaml"
}
# Only "tests" is fixed; logs/SFT are matched via variant helper.
REQUIRED_TASK_DIRS_FIXED = {"tests"}
REQUIRED_TEST_FILE = "tests/test_outputs.py"

# Models required per difficulty (canonical names) add claude-sonnet-4-20250514 if you want to make it for standard task, currently not checking
REQUIRED_MODELS = {
    "hard":   ["golden_solution_log","claude-sonnet-4-5-20250929","qwen3-coder-480b-a35b-instruct"],
    "medium": ["golden_solution_log","claude-sonnet-4-5-20250929","qwen3-coder-480b-a35b-instruct"],
    "easy":   ["golden_solution_log","claude-sonnet-4-20250514","qwen3-coder-480b-a35b-instruct","qwen3-235b-a22b-instruct-2507"],
}

# Hard-only variant: only claude-sonnet-4-5-20250929, qwen, claude-sonnet-4-20250514-currently not checking
REQUIRED_MODELS_HARD_ONLY = {
    "hard": ["golden_solution_log", "claude-sonnet-4-5-20250929", "qwen3-coder-480b-a35b-instruct"],
}

# ACCEPTABLE DIRECTORY SPELLINGS PER MODEL (used when locating dirs)
# Hard-only: ONLY accept hyphenated versions
MODEL_NAME_VARIANTS = {
    "golden_solution_log": ["golden-solution-log"],
    "claude-sonnet-4-20250514": ["claude-sonnet-4-20250514"],
    "qwen3-coder-480b-a35b-instruct": ["qwen3-coder-480b-a35b-instruct"],
    "qwen3-235b-a22b-instruct-2507": ["qwen3-235b-a22b-instruct-2507"],
    "claude-sonnet-4-5-20250929": ["claude-sonnet-4-5-20250929"],
}

# Artifacts expected at model directory level
MODEL_LEVEL_ARTIFACTS = ["results.json","run_metadata.json","run.log","tb.lock"]

# Expectations (semantics: "can" = pass OR fail acceptable; missing/timeout/unknown are NOT acceptable)
EXPECTATIONS = {
    "easy": {
        "claude-sonnet-4-5-20250929": "passed",
        "golden_solution_log": "passed",
        "qwen3-coder-480b-a35b-instruct": "can",
        "qwen3-235b-a22b-instruct-2507": "failed",
    },
    "medium": {
        "claude-sonnet-4-5-20250929": "passed",
        "golden_solution_log": "passed",
        "qwen3-coder-480b-a35b-instruct": "failed",
    },
    "hard": {
        "claude-sonnet-4-5-20250929": "failed",
        "golden_solution_log": "passed",
        "qwen3-coder-480b-a35b-instruct": "failed",
    },
}

# Hard-only expectations
EXPECTATIONS_HARD_ONLY = {
    "hard": {
        "golden_solution_log": "passed",
        "claude-sonnet-4-5-20250929": "failed",
        "qwen3-coder-480b-a35b-instruct": "failed",
    },
}

# UUID search (loose) for diagnostics
UUID_SEARCH_RE = re.compile(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})")

# STRICT canonical task name (hyphens only)
STRICT_TASK_RE = re.compile(
    r"^(?P<uuid>[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})-terminal-bench-(?P<slug>[a-z0-9-]+)-(?P<diff>easy|medium|hard)$"
)

# TOLERANT discovery patterns so we can find the task dir and then error precisely
_UUID_PART = r"(?P<uuid>[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"
_SLUG_PART = r"(?P<slug>[a-z0-9_-]+)"        # allow _ only during discovery
_TB_PART   = r"(?:terminal[-_]?bench)"
TASK_PATTERNS = [
    re.compile(rf"^{_UUID_PART}[-_]{_TB_PART}[-_]{_SLUG_PART}[-_](?P<diff>easy|medium|hard)$", re.IGNORECASE),
    re.compile(rf"^{_UUID_PART}[-_]{_SLUG_PART}[-_](?P<diff>easy|medium|hard)$", re.IGNORECASE),
    re.compile(rf"^{_TB_PART}[-_]{_SLUG_PART}[-_](?P<diff>easy|medium|hard)$", re.IGNORECASE),
    re.compile(rf"^{_SLUG_PART}[-_](?P<diff>easy|medium|hard)$", re.IGNORECASE),
]

# -----------------------
# Logging helpers
# -----------------------
LOG_FILE: Optional[Path] = None

def _mk_logfile(base: Path) -> Path:
    here = Path(__file__).resolve().parent
    out = here / "_tb_validation_logs"
    out.mkdir(parents=True, exist_ok=True)
    label_src = base.parent if base.name.lower() in {"tasks","task"} and base.parent != base else base
    label = re.sub(r"[^a-z0-9_.-]+","-", label_src.name.lower()).strip("-._")[:60]
    ts = datetime.now().strftime("%Y%m%d__%H%M%S")
    uniq = uuid4().hex[:6]
    return out / f"validate_{label}_{ts}_{uniq}.log"

def logf(s: str = "") -> None:
    if LOG_FILE:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(s.rstrip() + "\n")

def console(s: str = "") -> None:
    print(s)

def error(msg: str) -> str: return f"[ERROR] {msg}"
def warn(msg: str) -> str:  return f"[WARN]  {msg}"
def is_error(msg: str) -> bool: return msg.startswith("[ERROR]")

# -----------------------
# Terminal blocks
# -----------------------
def _term_width(default: int=120) -> int:
    try:
        import shutil as _sh
        return max(90, _sh.get_terminal_size().columns)
    except Exception:
        return default

def box_header(title: str) -> List[str]:
    w = _term_width()
    return ["┏" + "━"*(w-2) + "┓",
            "┃ " + title.center(w-4) + " ┃",
            "┗" + "━"*(w-2) + "┛"]

def print_block(lines: List[str]) -> None:
    for ln in lines: console(ln); logf(ln)

# -----------------------
# Auto Zip Extraction
# -----------------------
def auto_extract_zip() -> Optional[Path]:
    """Scan working directory for zip file, extract it, and copy Tasks folder."""
    cwd = Path.cwd()
    zips = list(cwd.glob("*.zip"))
    if not zips:
        return None
    if len(zips) > 1:
        console(warn(f"Multiple zip files found: {[z.name for z in zips]}, using first one"))
    zip_path = zips[0]
    console(f"Found zip: {zip_path.name}")
    zip_name = zip_path.stem
    extract_dir = cwd / zip_name
    if extract_dir.exists():
        console(f"Extracted folder already exists: {extract_dir.name}")
    else:
        console(f"Extracting {zip_path.name}...")
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(cwd)
        console(f"Extracted to: {extract_dir.name}")
    tasks_src = extract_dir / "Tasks"
    if not tasks_src.exists():
        console(error(f"Tasks folder not found in {extract_dir.name}"))
        return None
    tasks_dst = cwd / "Tasks"
    if tasks_dst.exists():
        console(f"Tasks folder already exists in working directory")
    else:
        console(f"Copying Tasks folder to working directory...")
        shutil.copytree(tasks_src, tasks_dst)
        console(f"Tasks folder copied")
    return cwd

# -----------------------
# CLI
# -----------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Validate a single-variant Terminal Bench package (path treated as package root)."
    )
    p.add_argument("base", help="Path to package root or inner task dir; the script discovers structure from within.")

    # Default: enforce expectations ON; user can opt out with --no-enforce-expectations
    enf = p.add_mutually_exclusive_group()
    enf.add_argument("--enforce-expectations", dest="enforce_expectations", action="store_true",
                     help="Fail on verdict mismatches for required models (default).")
    enf.add_argument("--no-enforce-expectations", dest="enforce_expectations", action="store_false",
                     help="Do NOT fail on verdict mismatches (opt-out).")
    p.set_defaults(enforce_expectations=True)

    p.add_argument("--json", default="", help="Write JSON summary to path or '-' for stdout.")
    p.add_argument("--fail-fast", action="store_true", help="Stop on first structural error.")
    p.add_argument("--debug-tree", action="store_true", help="Print a compact directory tree.")
    return p.parse_args()

# -----------------------
# Core helpers
# -----------------------
def _name_lc(p: Path) -> str:
    try: return p.name.lower()
    except Exception: return str(p.name).lower()

def _norm(s: str) -> str:
    """Case-insensitive + treat '-' and '_' as equivalent (also collapse spaces)."""
    s = s.strip().lower().replace(" ", "")
    s = s.replace("-", "_")
    return s

def find_variant_dir(parent: Path, candidates: List[str], strict_hyphen: bool = False) -> Optional[Path]:
    """
    Return the first subdirectory in 'parent' matching any candidate name.
    If strict_hyphen=True, only accept hyphenated versions (no underscore equivalence).
    """
    if strict_hyphen:
        # Exact match only (case-insensitive)
        cand_lower = {c.lower(): c for c in candidates}
        for child in parent.iterdir():
            if not child.is_dir():
                continue
            if child.name.lower() in cand_lower:
                return child
    else:
        # Original behavior: treat '-' and '_' as equivalent
        cand_norm = {_norm(c): c for c in candidates}
        for child in parent.iterdir():
            if not child.is_dir():
                continue
            if _norm(child.name) in cand_norm:
                return child
    return None

def normalize_flag(v: Any) -> str:
    if isinstance(v, bool): return "passed" if v else "failed"
    if isinstance(v, dict):
        for k in ("status","result","verdict","outcome","value"):
            if k in v: return normalize_flag(v[k])
        return "failed"
    if v is None: return "missing"
    s = str(v).strip().lower()
    if s in {"passed","pass","ok","success","true"}: return "passed"
    if s in {"failed","fail","error","false"}:      return "failed"
    if s in {"timeout","timed_out","time_out"}:     return "timeout"
    if s in {"missing","not_found"}:                return "missing"
    return "failed"

def expected_match_and_display(actual: str, expected: Union[str, None]) -> Tuple[bool, Optional[str]]:
    if expected is None: return True, None
    spec = str(expected).strip().lower()
    if spec == "can":
        return actual in {"passed","failed"}, "passed OR failed (CAN PASS)"
    if spec in {"passed","failed"}:
        return actual == spec, spec
    return actual == spec, spec

def read_results_json(model_dir: Path) -> Tuple[Dict[str,str], str, List[str]]:
    msgs: List[str] = []
    p = model_dir / "results.json"
    if not p.is_file():
        msgs.append(error(f"results.json not found at model level: {p}"))
        return {}, "missing", msgs

    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        msgs.append(error(f"Failed to parse JSON: {p} ({e})"))
        return {}, "unknown", msgs

    merged: Dict[str,str] = {}
    fmodes: List[str] = []

def get_test_names_from_results(model_dir: Path) -> set:
    """Extract test case names from results.json."""
    p = model_dir / "results.json"
    if not p.is_file():
        return set()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            pr = data.get("parser_results")
            if isinstance(pr, dict):
                return set(pr.keys())
            res = data.get("results")
            res_list = [res] if isinstance(res, dict) else (res if isinstance(res, list) else [])
            for r in res_list:
                if isinstance(r, dict):
                    pr = r.get("parser_results")
                    if isinstance(pr, dict):
                        return set(pr.keys())
    except Exception:
        pass
    return set()

def read_results_json(model_dir: Path) -> Tuple[Dict[str,str], str, List[str]]:
    msgs: List[str] = []
    p = model_dir / "results.json"
    if not p.is_file():
        msgs.append(error(f"results.json not found at model level: {p}"))
        return {}, "missing", msgs

    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        msgs.append(error(f"Failed to parse JSON: {p} ({e})"))
        return {}, "unknown", msgs

    merged: Dict[str,str] = {}
    fmodes: List[str] = []

    if isinstance(data, dict):
        pr = data.get("parser_results")
        if isinstance(pr, dict):
            for k, v in pr.items(): merged[k] = normalize_flag(v)
        fm = data.get("failure_mode")
        if fm: fmodes.append(str(fm).strip().lower())
        res = data.get("results")
        res_list = [res] if isinstance(res, dict) else (res if isinstance(res, list) else [])
        for r in res_list:
            if not isinstance(r, dict): continue
            fm = r.get("failure_mode")
            if fm: fmodes.append(str(fm).strip().lower())
            pr = r.get("parser_results")
            if isinstance(pr, dict):
                for k, v in pr.items(): merged[k] = normalize_flag(v)

    if merged:
        if any(v == "failed" for v in merged.values()):
            verdict = "failed"
        elif all(v == "passed" for v in merged.values()):
            verdict = "passed"
        else:
            verdict = "unknown"
        return merged, verdict, msgs

    if "test_timeout" in fmodes: return {}, "timeout", msgs
    return {}, "unknown", msgs

# -----------------------
# Discovery helpers
# -----------------------
def _find_tasks_dir(root: Path) -> Tuple[Optional[Path], List[str], List[str]]:
    errs, warns = [], []
    if _name_lc(root) == "tasks":
        return root, errs, warns
    cand = root / "Tasks"
    if cand.is_dir():
        return cand, errs, warns
    for child in root.iterdir():
        if child.is_dir() and _name_lc(child) == "tasks":
            warns.append(warn(f"Using case-insensitive Tasks folder: {child.name}"))
            return child, errs, warns
    errs.append(error(f"Tasks/ folder not found under: {root}"))
    return None, errs, warns

def _match_task_dir_name(name_lc: str) -> Optional[Tuple[Optional[str], str, str]]:
    for pat in TASK_PATTERNS:
        m = pat.match(name_lc)
        if m:
            uid = m.groupdict().get("uuid")
            slug = m.group("slug").lower().replace("__", "_").strip("-_")
            diff = m.group("diff").lower()
            return (uid.lower() if uid else None, slug, diff)
    return None

def _pick_single_domain(tasks_dir: Path) -> Tuple[Optional[str], Optional[Path], List[str], List[str]]:
    errs, warns = [], []
    cands = []
    for child in tasks_dir.iterdir():
        if child.is_dir() and _name_lc(child) in ALLOWED_DOMAINS_LC:
            cands.append(child)
    if not cands:
        errs.append(error(f"No allowed domain folder found under: {tasks_dir}"))
        return None, None, errs, warns
    if len(cands) > 1:
        errs.append(error(f"Multiple domain folders found under {tasks_dir}: {[c.name for c in cands]} — expected exactly one"))
        return None, None, errs, warns
    domain = _name_lc(cands[0])
    return domain, cands[0], errs, warns

def _pick_single_task_dir(domain_dir: Path) -> Tuple[Optional[Path], Optional[str], Optional[str], Optional[str], List[str], List[str]]:
    errs, warns = [], []
    matches = []
    for child in domain_dir.iterdir():
        if not child.is_dir():
            continue
        nm = _name_lc(child)
        m = _match_task_dir_name(nm)
        if m:
            uid, slug, diff = m
            matches.append((child, uid, slug, diff))

    if not matches:
        errs.append(error(f"No task folder found under: {domain_dir}"))
        return None, None, None, None, errs, warns

    if len(matches) > 1:
        errs.append(error(f"Multiple task folders found: {[c[0].name for c in matches]} — single-variant package must contain exactly one task folder"))
        return None, None, None, None, errs, warns

    c, uid, slug, diff = matches[0]
    return c, uid, slug, diff, errs, warns

# -----------------------
# JSON structs
# -----------------------
@dataclass
class ModelResult:
    model: str
    actual: str
    expected: Optional[str]
    matches: Optional[bool]
    errors: List[str]
    warnings: List[str]

@dataclass
class PackageSummary:
    package_root: str
    domain: str
    slug: str
    difficulty: str
    task_dir: str
    errors: List[str]
    warnings: List[str]
    models: List[ModelResult]
    verdict_mismatches: List[str]

# -----------------------
# SFT helpers (strict hyphenated naming)
# -----------------------
SFT_DIFF_SUFFIX_RE = re.compile(
    r"(?:^|[-])(easy|medium|hard)(?=(?:[-]sft)?\.ipynb$)", re.IGNORECASE
)

def _sft_matches_difficulty(ipynb: Path, difficulty: str) -> bool:
    """Check if SFT notebook matches difficulty with STRICT hyphenated naming."""
    name_lower = ipynb.name.lower()
    # Check for underscores in filename (not allowed)
    if '_sft' in name_lower or f'_{difficulty}' in name_lower:
        return False
    m = SFT_DIFF_SUFFIX_RE.search(name_lower)
    return bool(m and m.group(1).lower() == difficulty)

# -----------------------
# Validation
# -----------------------
def _detect_hard_only(mroot: Path) -> bool:
    """Detect if this is a hard-only variant by checking for claude-sonnet-4-5-20250929."""
    if not mroot or not mroot.is_dir():
        return False
    for child in mroot.iterdir():
        if child.is_dir() and _norm(child.name) == _norm("claude-sonnet-4-5-20250929"):
            return True
    return False

def _check_extra_models(mroot: Path, allowed_models: List[str]) -> List[str]:
    """Check for extra model directories not in allowed list."""
    errors = []
    if not mroot or not mroot.is_dir():
        return errors
    
    allowed_norm = {_norm(m) for m in allowed_models}
    for child in mroot.iterdir():
        if child.is_dir():
            child_norm = _norm(child.name)
            if child_norm not in allowed_norm:
                errors.append(error(f"Unexpected model directory found: {child.name} (only {', '.join(allowed_models)} allowed)"))
    return errors

def validate_package(base: Path, enforce: bool, fail_fast: bool) -> PackageSummary:
    errors: List[str] = []
    warnings: List[str] = []
    models_out: List[ModelResult] = []
    mismatches: List[str] = []

    pkg_root = base

    # 1) Find Tasks/
    tasks_dir, e1, w1 = _find_tasks_dir(pkg_root)
    errors += e1; warnings += w1
    if not tasks_dir:
        for m in e1 + w1: logf(m)
        return PackageSummary(str(pkg_root), "", "", "", "", errors, warnings, models_out, mismatches)

    # 2) Find single domain folder
    domain, domain_dir, e2, w2 = _pick_single_domain(tasks_dir)
    errors += e2; warnings += w2
    if not domain_dir:
        for m in e2 + w2: logf(m)
        return PackageSummary(str(pkg_root), domain or "", "", "", "", errors, warnings, models_out, mismatches)

    # 3) Pick single task dir (tolerant discovery)
    task_dir, uid_guess, slug_guess, difficulty, e4, w4 = _pick_single_task_dir(domain_dir)
    errors += e4; warnings += w4
    if not task_dir or not difficulty:
        return PackageSummary(str(pkg_root), domain or "", slug_guess or "", difficulty or "", "", errors, warnings, models_out, mismatches)

    name_lc = _name_lc(task_dir)

    # -------------------------
    # STRICT NAME ENFORCEMENT (only strict thing)
    # -------------------------
    m_strict = STRICT_TASK_RE.match(task_dir.name)
    if not m_strict:
        # Diagnose common issues for a precise error list
        if "_" in task_dir.name:
            msg = error(f"Task folder uses underscores; expected hyphens only: '{task_dir.name}'")
            errors.append(msg); logf(msg)

        if "terminal-bench" not in name_lc:
            msg = error(f"Task folder missing 'terminal-bench' segment: '{task_dir.name}'")
            errors.append(msg); logf(msg)

        m_uuid = UUID_SEARCH_RE.search(task_dir.name)
        if not m_uuid:
            msg = error(f"Task folder missing UUID: '{task_dir.name}'")
            errors.append(msg); logf(msg)
        else:
            msg = error(f"Task folder must be exactly '<uuid>-terminal-bench-<slug>-<difficulty>' (found: '{task_dir.name}')")
            errors.append(msg); logf(msg)
    else:
        # strict fields
        uid = m_strict.group("uuid")
        slug = m_strict.group("slug")
        difficulty = m_strict.group("diff")
        uid_guess, slug_guess = uid, slug

    uid = uid_guess
    slug = slug_guess

    # 4) If package looks like tb-*, enforce tb-<domain>-<slug>-<difficulty>
    pkg_name_lc = _name_lc(pkg_root)
    if pkg_name_lc.startswith("tb-"):
        expected_pkg = f"tb-{domain}-{slug}-{difficulty}" if (slug and difficulty) else None
        if expected_pkg and pkg_name_lc != expected_pkg:
            err = error(f"Package root name mismatch: expected '{expected_pkg}' but found '{pkg_root.name}'")
            errors.append(err); logf(err)

    # 5) SFT rule: STRICT hyphenated only
    sft_dir = find_variant_dir(tasks_dir, ["sft-task"], strict_hyphen=True)
    if not sft_dir:
        msg = error(f"Missing SFT folder (accepts 'sft_task' or 'sft-task') under {tasks_dir}")
        errors.append(msg); logf(msg)
    else:
        ipynbs = sorted(sft_dir.glob("*.ipynb"))
        if not ipynbs:
            msg = error(f"No SFT notebooks found in {sft_dir}")
            errors.append(msg); logf(msg)
        else:
            matches = [nb for nb in ipynbs if _sft_matches_difficulty(nb, difficulty)]
            if not matches:
                errors.append(error(f"No SFT notebook filename ends with '{difficulty}' (before optional -/_sft)."))
                logf(errors[-1])
            elif len(matches) > 1:
                warnings.append(warn(f"Multiple SFT notebooks match difficulty '{difficulty}': {[p.name for p in matches]} — keep one."))
                logf(warnings[-1])

    # -------------------------
    # Regular structure checks
    # -------------------------
    if not uid or not slug:
        # if strict name failed we may not have uid/slug; abort further checks that depend on them
        return PackageSummary(str(pkg_root), domain or "", slug or "", difficulty or "", str(task_dir), errors, warnings, models_out, mismatches)

    # Required files
    for f in REQUIRED_TASK_FILES:
        if not (task_dir / f).is_file():
            msg = error(f"Missing file in task: {task_dir / f}")
            errors.append(msg); logf(msg)
            if fail_fast: return PackageSummary(str(pkg_root), domain, slug, difficulty, str(task_dir), errors, warnings, models_out, mismatches)

    # Required fixed dirs (tests)
    for d in REQUIRED_TASK_DIRS_FIXED:
        if not (task_dir / d).is_dir():
            msg = error(f"Missing directory in task: {task_dir / d}")
            errors.append(msg); logf(msg)
            if fail_fast: return PackageSummary(str(pkg_root), domain, slug, difficulty, str(task_dir), errors, warnings, models_out, mismatches)

    tests_py = task_dir / REQUIRED_TEST_FILE
    if not tests_py.is_file():
        msg = error(f"Missing tests file: {tests_py}")
        errors.append(msg); logf(msg)

    # model_run_logs: STRICT hyphenated only
    mroot = find_variant_dir(task_dir, ["model-run-logs"], strict_hyphen=True)
    if not mroot:
        msg = error(f"Missing model run logs folder (accepts 'model_run_logs' or 'model-run-logs') under {task_dir}")
        errors.append(msg); logf(msg)
        return PackageSummary(str(pkg_root), domain, slug, difficulty, str(task_dir), errors, warnings, models_out, mismatches)

    expected_run = f"{uid}-terminal-bench-{slug}-{difficulty}"

    # Detect hard-only variant
    is_hard_only = _detect_hard_only(mroot)
    if is_hard_only and difficulty == "hard":
        required_models = REQUIRED_MODELS_HARD_ONLY.get(difficulty, [])
        expectations_map = EXPECTATIONS_HARD_ONLY
        logf("[INFO] Detected hard-only variant (claude-sonnet-4-5-20250929 present)")
        
        # Hard-only strict checks
        # 1. Check for extra models
        extra_errs = _check_extra_models(mroot, ["golden-solution-log", "claude-sonnet-4-5-20250929", "qwen3-coder-480b-a35b-instruct"])
        for e in extra_errs:
            errors.append(e)
            logf(e)
        
        # 2. Check model-run-logs is hyphenated
        if mroot.name != "model-run-logs":
            err = error(f"Hard-only tasks must use 'model-run-logs' (found: {mroot.name})")
            errors.append(err)
            logf(err)
        
        # 3. Check sft-task is hyphenated
        if sft_dir and sft_dir.name != "sft-task":
            err = error(f"Hard-only tasks must use 'sft-task' (found: {sft_dir.name})")
            errors.append(err)
            logf(err)
        
        # 4. Check test case names match between oracle and SOTA
        oracle_dir = find_variant_dir(mroot, ["golden-solution-log"], strict_hyphen=True)
        sota_dir = find_variant_dir(mroot, ["claude-sonnet-4-5-20250929"], strict_hyphen=True)
        if oracle_dir and sota_dir:
            oracle_tests = get_test_names_from_results(oracle_dir)
            sota_tests = get_test_names_from_results(sota_dir)
            if oracle_tests and sota_tests:
                if oracle_tests != sota_tests:
                    missing_in_sota = oracle_tests - sota_tests
                    extra_in_sota = sota_tests - oracle_tests
                    if missing_in_sota:
                        err = error(f"Test case mismatch: SOTA missing tests from oracle: {sorted(missing_in_sota)}")
                        errors.append(err)
                        logf(err)
                    if extra_in_sota:
                        err = error(f"Test case mismatch: SOTA has extra tests not in oracle: {sorted(extra_in_sota)}")
                        errors.append(err)
                        logf(err)
    else:
        required_models = REQUIRED_MODELS.get(difficulty, [])
        expectations_map = EXPECTATIONS

    def _enforce_run_subdir(mdir: Path, expected_name: str, errs_here: List[str], warns_here: List[str]):
        subdirs = [p for p in mdir.iterdir() if p.is_dir()]
        matches = [p for p in subdirs if _name_lc(p) == expected_name]
        if not matches:
            errs_here.append(error(f"Missing run directory '{expected_name}' in {mdir}"))
        if len(subdirs) > 1:
            others = [p.name for p in subdirs if _name_lc(p) != expected_name]
            if others:
                warns_here.append(warn(f"Extra run directories present in {mdir.name}: {others} — only '{expected_name}' should be present."))

    for model in required_models:
        # Resolve the directory using acceptable variants for this model (STRICT)
        variants = MODEL_NAME_VARIANTS.get(model, [model])
        mdir = find_variant_dir(mroot, variants, strict_hyphen=True)
        errs_here: List[str] = []
        warns_here: List[str] = []

        if not mdir:
            pretty = f"{' or '.join(variants)}"
            em = error(f"Missing model directory (accepts: {pretty}) under {mroot}")
            errors.append(em); logf(em)
            actual = "missing"
            expected = expectations_map.get(difficulty, {}).get(model) if enforce else None
            match_ok, disp = expected_match_and_display(actual, expected) if enforce else (None, None)
            if enforce and match_ok is False:
                mismatches.append(f"{difficulty}/{model}: actual=missing expected={disp}")
            models_out.append(ModelResult(model, actual, expected, match_ok, [em], []))
            if fail_fast: break
            continue

        # Model-level artifacts
        for af in MODEL_LEVEL_ARTIFACTS:
            exp = mdir / af
            for p in mdir.rglob(af):
                if p != exp:
                    warns_here.append(warn(f"Ignoring nested {af} at '{p.relative_to(mdir)}'; expecting it at model level."))
                    break
            if not exp.is_file():
                errs_here.append(error(f"Missing model-level artifact: {exp}"))

        # exact run subfolder name + extras warning
        _enforce_run_subdir(mdir, expected_run, errs_here, warns_here)

        # read results.json
        _, actual, rmsgs = read_results_json(mdir)
        for mm in rmsgs:
            (errs_here if is_error(mm) else warns_here).append(mm)

        expected = expectations_map.get(difficulty, {}).get(model) if enforce else None
        match_ok, disp = expected_match_and_display(actual, expected) if enforce else (None, None)
        if enforce and match_ok is False:
            mismatches.append(f"{difficulty}/{model}: actual={actual} expected={disp}")

        models_out.append(ModelResult(model, actual, expected, match_ok, errs_here, warns_here))
        for e in errs_here: errors.append(e); logf(e)
        for w in warns_here: warnings.append(w); logf(w)
        if fail_fast and errs_here: break

    return PackageSummary(str(pkg_root), domain, slug, difficulty, str(task_dir), errors, warnings, models_out, mismatches)

# -----------------------
# Main
# -----------------------
def main():
    global LOG_FILE
    if len(sys.argv) == 1:
        console("No path provided, scanning for zip file...")
        extracted_path = auto_extract_zip()
        if not extracted_path:
            console(error("No zip file found or extraction failed")); sys.exit(1)
        base = extracted_path
    else:
        args = parse_args()
        base = Path(args.base).resolve()
        if not base.exists():
            console(error(f"Base path not found: {base}")); sys.exit(1)
    args = argparse.Namespace(base=str(base), enforce_expectations=True, json="", fail_fast=False, debug_tree=False) if len(sys.argv) == 1 else parse_args()

    console(f"[validator] {VERSION}")
    LOG_FILE = _mk_logfile(base)
    console(f"(full log: {LOG_FILE})")
    logf("RUN CONTEXT")
    logf(f"Base: {base}")
    logf(f"Enforce expectations: {args.enforce_expectations}")
    logf(f"Fail-fast: {args.fail_fast}")
    logf("")

    print_block(box_header("PACKAGE VALIDATION"))
    result = validate_package(base, args.enforce_expectations, args.fail_fast)

    # Per-model compact print (friendly expected display)
    w = _term_width()
    for m in result.models:
        # derive friendly expected display using the same matcher
        exp_disp = None
        if m.expected is not None:
            _ok, exp_disp = expected_match_and_display(m.actual, m.expected)

        title = f" {m.model} "
        top = "╭─" + title + "─" * max(0, w - 3 - len(title) - 1) + "╮"
        bot = "╰" + "─" * (w - 2) + "╯"
        console(top); logf(top)
        console("│ parser_results: (see errors/warnings)" if (m.errors or m.warnings) else "│ parser_results: (not provided)")
        logf("│ parser_results: (see errors/warnings)" if (m.errors or m.warnings) else "│ parser_results: (not provided)")
        console(f"│ actual verdict:   {m.actual}"); logf(f"│ actual verdict:   {m.actual}")
        if m.expected is not None:
            ck = ("OK" if (m.matches is True) else "FAIL")
            disp = exp_disp if exp_disp is not None else str(m.expected)
            console(f"│ expected verdict: {disp}"); logf(f"│ expected verdict: {disp}")
            console(f"│ check:            {ck}");        logf(f"│ check:            {ck}")
        console(bot); logf(bot)

    # ---------- FINAL SUMMARY ----------
    print_block(box_header("FINAL SUMMARY"))
    ok = (not result.errors) and (not args.enforce_expectations or not result.verdict_mismatches)

    lines = [
        f"PACKAGE: {result.package_root}",
        f"DOMAIN / SLUG / DIFF: {result.domain or '(unknown)'} / {result.slug or '(unknown)'} / {result.difficulty or '(unknown)'}",
        f"TASK DIR: {result.task_dir or '(not found)'}",
        f"ERRORS: {len(result.errors)}   WARNINGS: {len(result.warnings)}" + (f"   VERDICT MISMATCHES: {len(result.verdict_mismatches)}" if args.enforce_expectations else ""),
    ]
    for ln in lines: console(ln); logf(ln)

    SHOW_N = 10
    if result.errors:
        console("STRUCTURE / IO ERRORS (first 10):"); logf("STRUCTURE / IO ERRORS (first 10):")
        for e in result.errors[:SHOW_N]:
            console("  " + e); logf("  " + e)

    if args.enforce_expectations and result.verdict_mismatches:
        console("VERDICT MISMATCHES (first 10):"); logf("VERDICT MISMATCHES (first 10):")
        for m in result.verdict_mismatches[:SHOW_N]:
            console("  " + m); logf("  " + m)

    final_line = f"OVERALL RESULT: {'PASSED ✅' if ok else 'FAILED ❌'}"
    console(final_line); logf(final_line)
    
    # Add friendly fix suggestions if failed
    if not ok and result.errors:
        console(""); logf("")
        console("=" * 80); logf("=" * 80)
        console("HOW TO FIX:"); logf("HOW TO FIX:")
        console("=" * 80); logf("=" * 80)
        fixes = []
        for err in result.errors:
            if "terminal-bench" in err.lower() and "missing" in err.lower() and "segment" in err.lower():
                fixes.append("• Rename task folder to: <uuid>-terminal-bench-<slug>-<difficulty>")
            elif "underscore" in err.lower():
                fixes.append("• Replace underscores with hyphens")
            elif "missing run directory" in err.lower():
                fixes.append("• Fix task folder name first (must include 'terminal-bench')")
            elif "model_run_logs" in err or ("model run logs" in err.lower() and "hyphen" in err.lower()):
                fixes.append("• Use 'model-run-logs' NOT model_run_logs")
            elif "sft_task" in err or ("sft" in err.lower() and "underscore" in err.lower()):
                fixes.append("• Use 'sft-task' and '-sft.ipynb' NOT underscores")
            elif "golden_solution_log" in err or ("golden-solution-log" in err.lower() and "must use" in err.lower()):
                fixes.append("• Use 'golden-solution-log' NOT golden_solution_log")
            elif "test case" in err.lower() and "mismatch" in err.lower():
                fixes.append("• Fix test names to match between oracle and SOTA")
        seen = set()
        unique = [f for f in fixes if f not in seen and not seen.add(f)]
        for fix in (unique if unique else ["• Review errors above"]):
            console(fix); logf(fix)
        console(""); logf("")
        console("CORRECT NAMING FOR THIS TASK:"); logf("CORRECT NAMING FOR THIS TASK:")
        
        # Show actual correct names based on the task
        if result.slug and result.difficulty:
            # Extract UUID from errors if available
            uuid_val = None
            for err in result.errors:
                if "terminal-bench" in err.lower() and "missing" in err.lower():
                    # Try to extract UUID from the error message
                    import re
                    match = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", err)
                    if match:
                        uuid_val = match.group(1)
                        break
            
            if uuid_val:
                correct_task_name = f"{uuid_val}-terminal-bench-{result.slug}-{result.difficulty}"
                console(f"  ✓ Task folder: {correct_task_name}"); logf(f"  ✓ Task folder: {correct_task_name}")
                console(f"  ✓ Run directory: {correct_task_name}"); logf(f"  ✓ Run directory: {correct_task_name}")
            console(f"  ✓ SFT notebook: terminal-bench-{result.slug}-{result.difficulty}-sft.ipynb"); logf(f"  ✓ SFT notebook: terminal-bench-{result.slug}-{result.difficulty}-sft.ipynb")
        
        console("  ✓ Model logs dir: model-run-logs"); logf("  ✓ Model logs dir: model-run-logs")
        console("  ✓ SFT dir: sft-task"); logf("  ✓ SFT dir: sft-task")
        console("  ✓ Oracle dir: golden-solution-log"); logf("  ✓ Oracle dir: golden-solution-log")
        
        # Show required agent model directories based on difficulty
        if result.difficulty:
            req_models = REQUIRED_MODELS.get(result.difficulty, [])
            agent_models = [m for m in req_models if m != "golden_solution_log"]
            if agent_models:
                console("  ✓ Agent model dirs:"); logf("  ✓ Agent model dirs:")
                for model in agent_models:
                    # Get the hyphenated version from MODEL_NAME_VARIANTS
                    variants = MODEL_NAME_VARIANTS.get(model, [model])
                    display_name = variants[0] if variants else model
                    console(f"    - {display_name}"); logf(f"    - {display_name}")
        console("=" * 80); logf("=" * 80)
    console(f"(full log: {LOG_FILE})"); logf(f"(full log: {LOG_FILE})")

    if args.json:
        payload = asdict(result)
        j = json.dumps(payload, indent=2)
        if args.json == "-":
            print(j)
        else:
            Path(args.json).write_text(j, encoding="utf-8")

    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
