"""Nested instructional cycles: repeatable episodes inside a nine-criterion set.

The cycle model borrows KAIROS's structural ideas (declared cycles, phase-local
progression, repeated wrapping, and aggregation of a cycle stack), not its
time-series or anomaly-detection mathematics.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable


class EpisodePhase(str, Enum):
    LEARNING = "learning"
    QUESTIONING = "questioning"


class AggregateStatus(str, Enum):
    OPEN = "open"
    MASTERED = "mastered"


# Three domains, with three observable criteria in each.
NINE_DRAGONS: dict[str, tuple[str, ...]] = {
    "understanding": (
        "recall",
        "explanation",
        "conceptual_discrimination",
    ),
    "execution": (
        "correct_procedure",
        "independent_execution",
        "error_detection_and_correction",
    ),
    "transfer": (
        "application",
        "novel_application",
        "synthesis",
    ),
}
ALL_CRITERIA = tuple(
    f"{domain}.{criterion}"
    for domain, criteria in NINE_DRAGONS.items()
    for criterion in criteria
)


@dataclass(frozen=True, slots=True)
class CriterionResponse:
    """One question response within a criterion-specific questioning episode."""
    item_id: str
    correct: bool
    hint_used: bool = False
    open_book: bool = False
    confidence: float = 0.5

    def __post_init__(self) -> None:
        if not self.item_id.strip():
            raise ValueError("item_id is required")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")


@dataclass(frozen=True, slots=True)
class EpisodeCycle:
    """One repeatable learning -> questioning episode for one criterion."""
    episode_id: str
    learner_id: str
    objective_id: str
    criterion_id: str
    cycle_number: int = 1
    phase: EpisodePhase = EpisodePhase.LEARNING
    learning_evidence: tuple[str, ...] = ()
    responses: tuple[CriterionResponse, ...] = ()

    def __post_init__(self) -> None:
        for name in ("episode_id", "learner_id", "objective_id", "criterion_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.criterion_id not in ALL_CRITERIA:
            raise ValueError(f"unknown criterion: {self.criterion_id}")
        if self.cycle_number < 1:
            raise ValueError("cycle_number must be >= 1")


@dataclass(frozen=True, slots=True)
class EpisodeResult:
    episode_id: str
    learner_id: str
    objective_id: str
    criterion_id: str
    cycle_number: int
    item_ids: tuple[str, ...]
    correct_count: int
    evidence_count: int
    score: float
    threshold: float

    def __post_init__(self) -> None:
        if self.criterion_id not in ALL_CRITERIA:
            raise ValueError(f"unknown criterion: {self.criterion_id}")
        if not self.episode_id.strip() or not self.learner_id.strip() or not self.objective_id.strip():
            raise ValueError("episode, learner and objective IDs are required")
        if self.cycle_number < 1 or self.evidence_count < 1:
            raise ValueError("cycle_number and evidence_count must be positive")
        if len(self.item_ids) != self.evidence_count or len(set(self.item_ids)) != len(self.item_ids):
            raise ValueError("item_ids must be unique and match evidence_count")
        if not 0 <= self.correct_count <= self.evidence_count:
            raise ValueError("correct_count must be between zero and evidence_count")
        if not 0.0 < self.threshold <= 1.0:
            raise ValueError("threshold must be in (0, 1]")
        if abs(self.score - self.correct_count / self.evidence_count) > 1e-9:
            raise ValueError("score must match correct_count / evidence_count")
        if self.score < self.threshold:
            raise ValueError("an EpisodeResult must satisfy its episode threshold")


@dataclass(frozen=True, slots=True)
class CriterionStatus:
    criterion_id: str
    mastered: bool
    completed_episode_cycles: int
    independent_item_count: int
    score: float
    required_episode_cycles: int
    required_independent_items: int
    threshold: float


@dataclass(frozen=True, slots=True)
class AggregateDecision:
    learner_id: str
    objective_id: str
    mastered: bool
    criteria: tuple[CriterionStatus, ...]
    incomplete_criteria: tuple[str, ...]
    rationale: str


@dataclass(frozen=True, slots=True)
class AggregateCycle:
    """A higher-level set which aggregates completed episode cycles.

    Each criterion is a separate gate. Evidence is not pooled across domains,
    and strength in one criterion cannot compensate for weakness in another.
    """
    aggregate_id: str
    learner_id: str
    objective_id: str
    set_number: int = 1
    results: tuple[EpisodeResult, ...] = ()
    status: AggregateStatus = AggregateStatus.OPEN

    def __post_init__(self) -> None:
        for name in ("aggregate_id", "learner_id", "objective_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.set_number < 1:
            raise ValueError("set_number must be >= 1")


def start_episode(
    episode_id: str,
    learner_id: str,
    objective_id: str,
    criterion_id: str,
    cycle_number: int = 1,
) -> EpisodeCycle:
    return EpisodeCycle(episode_id, learner_id, objective_id, criterion_id, cycle_number)


def record_learning_evidence(episode: EpisodeCycle, evidence: str) -> EpisodeCycle:
    if episode.phase is not EpisodePhase.LEARNING:
        raise PermissionError("learning evidence can only be added during the learning phase")
    if not evidence.strip():
        raise ValueError("learning evidence cannot be empty")
    return EpisodeCycle(
        episode.episode_id, episode.learner_id, episode.objective_id,
        episode.criterion_id, episode.cycle_number, episode.phase,
        episode.learning_evidence + (evidence,), episode.responses,
    )


def begin_questioning(episode: EpisodeCycle) -> EpisodeCycle:
    if episode.phase is not EpisodePhase.LEARNING:
        raise PermissionError("episode is not in the learning phase")
    if not episode.learning_evidence:
        raise PermissionError("at least one learning-evidence record is required")
    return EpisodeCycle(
        episode.episode_id, episode.learner_id, episode.objective_id,
        episode.criterion_id, episode.cycle_number, EpisodePhase.QUESTIONING,
        episode.learning_evidence, episode.responses,
    )


def record_question_response(
    episode: EpisodeCycle, response: CriterionResponse
) -> EpisodeCycle:
    if episode.phase is not EpisodePhase.QUESTIONING:
        raise PermissionError("question responses can only be added during questioning")
    if any(r.item_id == response.item_id for r in episode.responses):
        raise ValueError("item_id must be unique within an episode cycle")
    return EpisodeCycle(
        episode.episode_id, episode.learner_id, episode.objective_id,
        episode.criterion_id, episode.cycle_number, episode.phase,
        episode.learning_evidence, episode.responses + (response,),
    )


def evaluate_episode(
    episode: EpisodeCycle,
    *,
    min_independent_items: int = 5,
    threshold: float = 0.80,
) -> EpisodeResult | None:
    """Return a completed result only when the episode passes.

    Assisted/open-book attempts remain formative and do not enter the score.
    A failed episode remains repeatable; it cannot be added to the aggregate.
    """
    if episode.phase is not EpisodePhase.QUESTIONING:
        raise PermissionError("only a questioning-phase episode can be evaluated")
    if min_independent_items < 1:
        raise ValueError("min_independent_items must be >= 1")
    if not 0.0 < threshold <= 1.0:
        raise ValueError("threshold must be in (0, 1]")
    independent = tuple(
        r for r in episode.responses if not r.hint_used and not r.open_book
    )
    n = len(independent)
    correct = sum(r.correct for r in independent)
    score = correct / n if n else 0.0
    if n < min_independent_items or score < threshold:
        return None
    return EpisodeResult(
        episode.episode_id, episode.learner_id, episode.objective_id,
        episode.criterion_id, episode.cycle_number,
        tuple(r.item_id for r in independent), correct, n, score, threshold,
    )


def repeat_episode(
    previous: EpisodeCycle, new_episode_id: str
) -> EpisodeCycle:
    """Start a fresh cycle after a failed or completed episode."""
    if previous.phase is not EpisodePhase.QUESTIONING:
        raise PermissionError("an episode can only be repeated after questioning")
    return start_episode(
        new_episode_id, previous.learner_id, previous.objective_id,
        previous.criterion_id, previous.cycle_number + 1,
    )


def add_episode_result(
    aggregate: AggregateCycle, result: EpisodeResult
) -> AggregateCycle:
    if aggregate.status is AggregateStatus.MASTERED:
        raise PermissionError("a mastered aggregate cycle is closed")
    if (result.learner_id, result.objective_id) != (
        aggregate.learner_id, aggregate.objective_id
    ):
        raise ValueError("episode result belongs to a different learner or objective")
    if any(r.episode_id == result.episode_id for r in aggregate.results):
        raise ValueError("episode result already exists in this aggregate cycle")
    if any(
        r.criterion_id == result.criterion_id and r.cycle_number == result.cycle_number
        for r in aggregate.results
    ):
        raise ValueError("cycle_number must be unique within each criterion")
    if any(
        item in prior.item_ids
        for item in result.item_ids
        for prior in aggregate.results
        if prior.criterion_id == result.criterion_id
    ):
        raise ValueError("question items cannot be reused to inflate criterion evidence")
    return AggregateCycle(
        aggregate.aggregate_id, aggregate.learner_id, aggregate.objective_id,
        aggregate.set_number, aggregate.results + (result,), aggregate.status,
    )


def evaluate_aggregate(
    aggregate: AggregateCycle,
    *,
    required_episode_cycles: int = 2,
    required_independent_items: int = 10,
    threshold: float = 0.90,
) -> AggregateDecision:
    if required_episode_cycles < 1 or required_independent_items < 1:
        raise ValueError("evidence requirements must be positive")
    if not 0.0 < threshold <= 1.0:
        raise ValueError("threshold must be in (0, 1]")
    statuses = []
    for criterion in ALL_CRITERIA:
        results = tuple(r for r in aggregate.results if r.criterion_id == criterion)
        # Unique episode cycles and unique item IDs only; no calendar-day logic.
        cycles = {r.cycle_number for r in results}
        items = {item for r in results for item in r.item_ids}
        n = sum(r.evidence_count for r in results)
        correct = sum(r.correct_count for r in results)
        score = correct / n if n else 0.0
        passed = (
            len(cycles) >= required_episode_cycles
            and len(items) >= required_independent_items
            and score >= threshold
        )
        statuses.append(CriterionStatus(
            criterion, passed, len(cycles), len(items), score,
            required_episode_cycles, required_independent_items, threshold,
        ))
    incomplete = tuple(s.criterion_id for s in statuses if not s.mastered)
    mastered = not incomplete
    return AggregateDecision(
        aggregate.learner_id, aggregate.objective_id, mastered,
        tuple(statuses), incomplete,
        ("All nine criteria independently satisfy the cycle and evidence gates."
         if mastered else
         "The aggregate remains open; each incomplete criterion needs further qualifying episode-cycle evidence."),
    )


def close_aggregate(
    aggregate: AggregateCycle,
    decision: AggregateDecision,
    *,
    required_episode_cycles: int = 2,
    required_independent_items: int = 10,
    threshold: float = 0.90,
) -> AggregateCycle:
    if not decision.mastered:
        raise PermissionError("cannot close an aggregate cycle before all nine criteria pass")
    if (aggregate.learner_id, aggregate.objective_id) != (
        decision.learner_id, decision.objective_id
    ):
        raise ValueError("decision belongs to a different learner or objective")
    fresh = evaluate_aggregate(
        aggregate,
        required_episode_cycles=required_episode_cycles,
        required_independent_items=required_independent_items,
        threshold=threshold,
    )
    if not fresh.mastered or fresh.criteria != decision.criteria:
        raise PermissionError("aggregate evidence does not reproduce the passing decision")
    return AggregateCycle(
        aggregate.aggregate_id, aggregate.learner_id, aggregate.objective_id,
        aggregate.set_number, aggregate.results, AggregateStatus.MASTERED,
    )
