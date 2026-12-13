from __future__ import annotations
from dataclasses import dataclass
from .models import LoadEstimate, LoadBand, ResponseRecord

@dataclass(frozen=True, slots=True)
class QuizItem:
    item_id: str
    objective_id: str
    prompt: str
    difficulty: float = 0.5
    cumulative: bool = False
    def __post_init__(self):
        if not self.item_id.strip() or not self.objective_id.strip() or not self.prompt.strip():
            raise ValueError("quiz item id, objective and prompt are required")
        if not 0 <= self.difficulty <= 1: raise ValueError("difficulty must be in [0,1]")

@dataclass(frozen=True, slots=True)
class QuizPlan:
    items: tuple[QuizItem, ...]
    checkpoint_after_segment: bool
    response_mode: str
    rationale: str

class HighFrequencyQuizPlanner:
    """Plans brief checks for understanding; selects existing authored items, never invents answers."""
    def plan_checkpoint(self, items: tuple[QuizItem, ...], load: LoadEstimate,
                        recent_success: float, segment_index: int = 0) -> QuizPlan:
        if not 0 <= recent_success <= 1: raise ValueError("recent_success must be in [0,1]")
        if not items: raise ValueError("at least one authored quiz item is required")
        # Keep checks short when load is high; increase challenge, not volume, as success rises.
        count = 1 if load.band in (LoadBand.HIGH, LoadBand.EXCESSIVE) else 2 if recent_success < .75 else 3
        chosen = tuple(sorted(items, key=lambda x: (abs(x.difficulty-(.35+.55*recent_success)), x.item_id))[:count])
        mode = "single_step_response" if load.band in (LoadBand.HIGH, LoadBand.EXCESSIVE) else "retrieval_then_explanation"
        return QuizPlan(chosen, True, mode,
                        f"Brief check after segment {segment_index}; volume adapted to estimated load and challenge to recent success.")

    def cumulative_review(self, items: tuple[QuizItem, ...], history: tuple[ResponseRecord, ...],
                          max_items: int = 5) -> QuizPlan:
        if max_items < 1: raise ValueError("max_items must be positive")
        # Prefer cumulative items and concepts with the least recent independent evidence.
        last_seen = {}
        for r in history:
            if not r.hint_used and not r.open_book:
                last_seen[r.item_id] = max(last_seen.get(r.item_id, -10**9), r.timestamp_day)
        ranked = sorted(items, key=lambda x: (not x.cumulative, last_seen.get(x.item_id, -10**9), x.item_id))
        return QuizPlan(tuple(ranked[:max_items]), False, "closed_book_independent_retrieval",
                        "Cumulative review prioritizes due and previously under-sampled material.")
