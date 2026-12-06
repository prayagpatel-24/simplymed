"""Collect the research data: run every benchmark case through the real pipeline.

    python -m eval.experiment                 (from the backend folder)
    python -m eval.experiment --runs 3 --delay 40 --call-gap 45
    python -m eval.experiment --dry-run       (demo provider, no key, kept separate)

Each run uses app.pipeline.simplify, unchanged, with a recording wrapper around the AI.
That gives both study conditions from one call to the pipeline:
    A = the AI's first usable answer (no safety layer)
    B = the final answer after the safety check and its one corrected retry

Safe to stop and restart: finished runs are kept in data/runs.jsonl and skipped. A run
where the AI service failed is thrown away and redone, because the pipeline hides a
failed retry and it would otherwise look like "the retry did not help".
"""

import argparse
import asyncio
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from app import readability
from app.pii import scrub
from app.pipeline import PlanParseError, parse_plan, simplify
from app.prompt import build_system_prompt
from app.providers import BaseProvider, MockProvider, ProviderError, get_provider
from app.safety import check_plan

from .benchmark import CASES

HERE = Path(__file__).parent / "experiment"
DATA_DIR = HERE / "data"
DRY_RUN_DIR = HERE / "dry_run"

# Give up for now after this many failures in a row (usually the free daily limit).
MAX_FAILURES_IN_A_ROW = 5
WAIT_AFTER_FAILURE = 65


class RecordingProvider(BaseProvider):
    """Passes calls through to the real provider and remembers every answer."""

    def __init__(self, inner: BaseProvider, call_gap: float = 0):
        self.inner = inner
        self.name, self.model = inner.name, inner.model
        self.call_gap = call_gap
        self.answers: list[str] = []
        self.errors: list[str] = []

    async def complete_json(self, system: str, user: str) -> str:
        # Free tiers limit tokens per minute. Without a pause, a long case and its retry
        # would go over the limit every time, and only long cases would lose their data.
        if self.answers:
            await asyncio.sleep(self.call_gap)
        try:
            answer = await self.inner.complete_json(system, user)
        except ProviderError as e:
            self.errors.append(str(e))
            raise
        self.answers.append(answer)
        return answer


def _parse(raw: str):
    try:
        return parse_plan(raw)
    except PlanParseError:
        return None


def _code_version() -> str:
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "app"], capture_output=True, text=True).stdout.strip()
        return commit + ("+changes" if dirty else "")
    except OSError:
        return "unknown"


def prompt_version() -> str:
    return hashlib.sha256(build_system_prompt("en").encode()).hexdigest()[:12]


def _log_failure(path: Path | None, case: dict, run: int, recorder: "RecordingProvider") -> None:
    """Keep a record of AI-service failures (limits, errors). The run itself is redone."""
    if path:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"case": case["id"], "run": run, "model": recorder.model,
                                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "calls_before_failure": len(recorder.answers), "errors": recorder.errors}) + "\n")


async def run_once(case: dict, run: int, provider: BaseProvider, call_gap: float = 0,
                   failure_log: Path | None = None) -> dict | None:
    """One case, one run. Returns the record, or None if the AI service failed."""
    recorder = RecordingProvider(provider, call_gap)
    started = time.monotonic()
    try:
        result = await simplify(case["text"], "en", recorder, age=case["age"])
    except ProviderError:
        _log_failure(failure_log, case, run, recorder)
        return None
    except PlanParseError as e:
        # The AI gave unusable answers twice. That is a real outcome, so it is recorded.
        return {"case": case["id"], "run": run, "status": "unusable_answer", "error": str(e)[:200],
                "provider": recorder.name, "model": recorder.model, "calls": len(recorder.answers)}
    if recorder.errors:
        _log_failure(failure_log, case, run, recorder)
        return None  # A failed call inside the retry would be mistaken for "no improvement".

    scrubbed, _ = scrub(case["text"])
    parsed = [_parse(a) for a in recorder.answers]
    first_index = next(i for i, p in enumerate(parsed) if p is not None)
    first = parsed[first_index]
    second = parsed[first_index + 1] if first_index + 1 < len(parsed) else None
    retried = first_index + 1 < len(parsed)
    final = result["plan"]

    return {
        "case": case["id"],
        "run": run,
        "status": "ok",
        "provider": recorder.name,
        "model": recorder.model,
        "prompt_version": prompt_version(),
        "code_version": _code_version(),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seconds": round(time.monotonic() - started, 1),
        "calls": len(recorder.answers),
        "json_retries": first_index,
        "retried": retried,
        "retry_used": retried and final != first.model_dump(),
        "plan_a": first.model_dump(),
        "plan_retry": second.model_dump() if second else None,
        "plan_b": final,
        "safety_a": check_plan(scrubbed, first, "en"),
        "safety_b": result["safety"],
        "readability_a": readability.compare(scrubbed, first, "en"),
        "readability_b": result["readability"],
    }


def load_done(path: Path) -> set[tuple[str, int]]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8") as f:
        return {(r["case"], r["run"]) for r in map(json.loads, f)}


async def collect(provider: BaseProvider, out_dir: Path, runs: int, delay: float, only: str | None = None,
                  wait_after_failure: float = WAIT_AFTER_FAILURE, call_gap: float = 0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "runs.jsonl"
    done = load_done(path)
    cases = [c for c in CASES if not only or c["id"] == only]
    # All of run 1 first, so an early stop still leaves every case covered once.
    todo = [(c, r) for r in range(1, runs + 1) for c in cases if (c["id"], r) not in done]
    print(f"{provider.name} ({provider.model}): {len(todo)} runs to do, {len(done)} already saved")

    finished = failures = 0
    for case, run in todo:
        record = None
        while record is None:
            record = await run_once(case, run, provider, call_gap, out_dir / "service_failures.jsonl")
            if record is None:
                failures += 1
                if failures >= MAX_FAILURES_IN_A_ROW:
                    print(f"\nStopped after {failures} failures in a row, probably the free daily limit. "
                          f"Saved {finished} new runs. Run the same command later to continue.")
                    return {"finished": finished, "remaining": len(todo) - finished, "stopped": True}
                print(f"  AI service problem on {case['id']}; waiting {wait_after_failure:g}s")
                await asyncio.sleep(wait_after_failure)
        failures = 0
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        finished += 1
        note = "unusable answer" if record["status"] != "ok" else (
            f"retried, {'used' if record['retry_used'] else 'not used'}" if record["retried"] else "no retry needed")
        print(f"  [{finished}/{len(todo)}] {case['id']} run {run}: {note}")
        await asyncio.sleep(delay)
    print(f"\nDone. Saved {finished} new runs to {path}")
    return {"finished": finished, "remaining": 0, "stopped": False}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3, help="times to repeat each case")
    parser.add_argument("--delay", type=float, default=6.0, help="seconds between runs")
    parser.add_argument("--call-gap", type=float, default=45.0, help="seconds between AI calls inside one run")
    parser.add_argument("--only", help="run a single case id")
    parser.add_argument("--dry-run", action="store_true", help="demo provider, saved separately, never counted as data")
    args = parser.parse_args()

    if args.dry_run:
        asyncio.run(collect(MockProvider(), DRY_RUN_DIR, args.runs, 0, args.only))
        return
    provider = get_provider()
    if provider.name == "mock":
        raise SystemExit("AI_PROVIDER is mock, so this would not be real data. Set AI_PROVIDER and the "
                         "API key in backend/.env, or use --dry-run to test the scripts.")
    asyncio.run(collect(provider, DATA_DIR, args.runs, args.delay, args.only, call_gap=args.call_gap))


if __name__ == "__main__":
    main()
