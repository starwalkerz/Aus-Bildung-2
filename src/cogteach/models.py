from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

def _prob(x: float, name: str) -> None:
    if not 0.0 <= x <= 1.0: raise ValueError(f"{name} must be in [0,1]")

class Phase(str, Enum):
    ORIENT="orient"; I_DO="i_do"; WE_DO="we_do"; YOU_DO="you_do"; RETRIEVAL="retrieval"; MASTERY_REVIEW="mastery_review"; OPEN_INQUIRY="open_inquiry"

class AxisState(str, Enum):
    AUSBILDUNG = "ausbildung"
    BILDUNG = "bildung"

class LoadBand(str, Enum):
    LOW="low"; MODERATE="moderate"; HIGH="high"; EXCESSIVE="excessive"

@dataclass(frozen=True, slots=True)
class LearnerProfile:
    learner_id: str
    prior_knowledge: float = 0.0
    recent_success: float = 0.5
    confidence: float = 0.5
    fatigue: float = 0.0
    accessibility_needs: tuple[str,...] = ()
    language_proficiency: float = 1.0
    def __post_init__(self):
        if not self.learner_id.strip(): raise ValueError("learner_id required")
        for n in ("prior_knowledge","recent_success","confidence","fatigue","language_proficiency"): _prob(getattr(self,n),n)

@dataclass(frozen=True, slots=True)
class LearningObjective:
    objective_id: str
    description: str
    prerequisite_ids: tuple[str,...] = ()
    element_count: int = 1
    element_interactivity: float = 0.5
    cognitive_complexity: float = 0.5
    transfer_distance: float = 0.5
    def __post_init__(self):
        if not self.objective_id.strip() or not self.description.strip(): raise ValueError("objective id and description required")
        if self.element_count < 1: raise ValueError("element_count must be >=1")
        for n in ("element_interactivity","cognitive_complexity","transfer_distance"): _prob(getattr(self,n),n)

@dataclass(frozen=True, slots=True)
class InstructionalDesign:
    design_id: str
    objective: LearningObjective
    worked_example: bool = True
    segment_count: int = 1
    visual_verbal_coordination: float = 0.5
    split_attention_risk: float = 0.0
    redundant_information: float = 0.0
    irrelevant_information: float = 0.0
    learner_control: float = 0.5
    retrieval_prompts: int = 2
    def __post_init__(self):
        if not self.design_id.strip() or self.segment_count < 1 or self.retrieval_prompts < 0: raise ValueError("invalid design configuration")
        for n in ("visual_verbal_coordination","split_attention_risk","redundant_information","irrelevant_information","learner_control"): _prob(getattr(self,n),n)

@dataclass(frozen=True, slots=True)
class LoadEstimate:
    intrinsic: float
    extraneous: float
    schema_effort: float
    total_estimated: float
    usable_capacity: float
    band: LoadBand
    recommendations: tuple[str,...]
    caveat: str = "Model estimate, not a physiological or psychometric measurement."

@dataclass(frozen=True, slots=True)
class ResponseRecord:
    learner_id: str
    objective_id: str
    item_id: str
    correct: bool
    confidence: float = 0.5
    latency_seconds: float | None = None
    hint_used: bool = False
    open_book: bool = False
    attempt: int = 1
    timestamp_day: int = 0  # scheduling metadata only; never used as mastery evidence
    cycle_id: str = ""
    response_text: str = ""
    def __post_init__(self):
        for n in ("learner_id","objective_id","item_id"):
            if not getattr(self,n).strip(): raise ValueError(f"{n} required")
        _prob(self.confidence,"confidence")
        if self.latency_seconds is not None and self.latency_seconds < 0: raise ValueError("latency must be nonnegative")
        if self.attempt < 1: raise ValueError("attempt must be >=1")

@dataclass(frozen=True, slots=True)
class ErrorTrace:
    learner_id: str
    objective_id: str
    task_step: str
    expected: str
    observed: str
    error_type: str = "unclassified"
    anonymized_work: str = ""

@dataclass(frozen=True, slots=True)
class Directive:
    action: str
    phase: Phase
    rationale: str
    target_objective: str | None = None
    payload: Mapping[str,Any] = field(default_factory=dict)

@dataclass(frozen=True, slots=True)
class MasteryDecision:
    learner_id: str
    objective_id: str
    mastered: bool
    score: float
    threshold: float
    evidence_count: int
    independent_evidence_count: int
    confidence_interval: tuple[float,float]
    weak_dimensions: tuple[str,...]
    rationale: str
    required_independent_items: int = 8
    required_episode_cycles: int = 2

@dataclass(frozen=True, slots=True)
class MasteryRecord:
    learner_id: str
    objective_id: str
    decision: MasteryDecision
    evidence_ids: tuple[str,...]
    issued_day: int
    record_hash: str
    cycle_ids: tuple[str, ...] = ()
