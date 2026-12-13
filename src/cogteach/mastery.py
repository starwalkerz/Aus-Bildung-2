from __future__ import annotations
from collections import defaultdict
from math import sqrt
from hashlib import sha256
import json
from .models import ResponseRecord, MasteryDecision, MasteryRecord


def _wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    half = z*sqrt((p*(1-p) + z*z/(4*n))/n) / den
    return max(0.0, center-half), min(1.0, center+half)


def evaluate_mastery(
    learner_id: str,
    objective_id: str,
    records: tuple[ResponseRecord, ...],
    threshold: float = .90,
    min_independent_items: int = 8,
    min_episode_cycles: int = 2,
) -> MasteryDecision:
    """Legacy objective-level gate, now cycle-based rather than day-based.

    The richer nine-criterion AggregateCycle API is preferred for new work.
    """
    if not .85 <= threshold <= .95:
        raise ValueError("threshold must be between .85 and .95")
    if min_independent_items < 1 or min_episode_cycles < 1:
        raise ValueError("evidence requirements must be positive")
    by_item = {}
    for r in sorted(records, key=lambda x: x.attempt):
        if (r.learner_id == learner_id and r.objective_id == objective_id
                and not r.hint_used and not r.open_book and r.cycle_id):
            by_item[r.item_id] = r
    evidence = tuple(by_item.values())
    n = len(evidence)
    success = sum(r.correct for r in evidence)
    score = success/n if n else 0.0
    cycles = {r.cycle_id for r in evidence}
    ci = _wilson(success, n)
    mastered = (
        n >= min_independent_items
        and len(cycles) >= min_episode_cycles
        and score >= threshold
    )
    weak = []
    if n < min_independent_items:
        weak.append("insufficient_independent_items")
    if len(cycles) < min_episode_cycles:
        weak.append("insufficient_episode_cycles")
    if score < threshold:
        weak.append("accuracy_below_threshold")
    return MasteryDecision(
        learner_id, objective_id, mastered, round(score, 4), threshold,
        n, n, tuple(round(x, 4) for x in ci), tuple(weak),
        "Mastery requires independent evidence across distinct completed episode cycles; calendar dates are not evidence.",
        min_independent_items, min_episode_cycles,
    )


def issue_mastery_record(
    decision: MasteryDecision,
    records: tuple[ResponseRecord, ...],
    issued_day: int = 0,
) -> MasteryRecord:
    if not decision.mastered:
        raise PermissionError("cannot issue mastery record without a passing decision")
    fresh = evaluate_mastery(
        decision.learner_id, decision.objective_id, records, decision.threshold,
        min_independent_items=decision.required_independent_items,
        min_episode_cycles=decision.required_episode_cycles,
    )
    if not fresh.mastered or fresh.score != decision.score or fresh.evidence_count != decision.evidence_count:
        raise PermissionError("provided evidence does not reproduce the passing mastery decision")
    if issued_day < 0:
        raise ValueError("issued_day must be nonnegative")
    latest = {}
    for r in sorted(records, key=lambda x: x.attempt):
        if (r.learner_id == decision.learner_id and r.objective_id == decision.objective_id
                and not r.hint_used and not r.open_book and r.cycle_id):
            latest[r.item_id] = r
    ids = tuple(sorted(latest))
    cycle_ids = tuple(sorted({r.cycle_id for r in latest.values()}))
    payload = {
        "learner_id": decision.learner_id, "objective_id": decision.objective_id,
        "score": decision.score, "threshold": decision.threshold,
        "required_independent_items": decision.required_independent_items,
        "required_episode_cycles": decision.required_episode_cycles,
        "evidence_ids": ids, "cycle_ids": cycle_ids, "issued_day": issued_day,
    }
    digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return MasteryRecord(decision.learner_id, decision.objective_id, decision, ids, issued_day, digest, cycle_ids)


def mastery_progress(records: tuple[ResponseRecord, ...], learner_id: str, objective_id: str) -> dict:
    groups = defaultdict(list)
    for r in records:
        if r.learner_id == learner_id and r.objective_id == objective_id:
            groups["assisted" if r.hint_used or r.open_book else "independent"].append(r)
    independent = groups["independent"]
    assisted = groups["assisted"]
    return {
        "independent_attempts": len(independent),
        "assisted_attempts": len(assisted),
        "independent_accuracy": sum(r.correct for r in independent)/len(independent) if independent else None,
        "assisted_accuracy": sum(r.correct for r in assisted)/len(assisted) if assisted else None,
        "distinct_episode_cycles": len({r.cycle_id for r in independent if r.cycle_id}),
        "grading_rule": "Only latest independent item evidence with a cycle identifier enters mastery; calendar-day separation is not used.",
    }


def verify_mastery_record(record: MasteryRecord) -> bool:
    """Verify checksum consistency; this is integrity checking, not a signature."""
    if not record.decision.mastered or record.learner_id != record.decision.learner_id or record.objective_id != record.decision.objective_id:
        return False
    payload = {
        "learner_id": record.learner_id, "objective_id": record.objective_id,
        "score": record.decision.score, "threshold": record.decision.threshold,
        "required_independent_items": record.decision.required_independent_items,
        "required_episode_cycles": record.decision.required_episode_cycles,
        "evidence_ids": record.evidence_ids, "cycle_ids": record.cycle_ids,
        "issued_day": record.issued_day,
    }
    expected = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return expected == record.record_hash
