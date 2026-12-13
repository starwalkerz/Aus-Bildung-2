from __future__ import annotations
from dataclasses import dataclass
from math import exp
from .models import ResponseRecord

@dataclass(frozen=True,slots=True)
class RetrievalPlan:
    objective_id: str
    due_day: int
    interval_days: int
    difficulty: float
    reason: str

def schedule_next(objective_id:str, history:tuple[ResponseRecord,...], today:int, base_interval:int=1)->RetrievalPlan:
    """SM-2-inspired scheduling with conservative failure reset and explicit evidence filters."""
    valid=sorted((r for r in history if r.objective_id==objective_id and not r.hint_used and not r.open_book),key=lambda r:(r.timestamp_day,r.attempt))
    if not valid: return RetrievalPlan(objective_id,today,1,0.5,"No qualifying closed-book retrieval evidence.")
    recent=valid[-1]; streak=0
    for r in reversed(valid):
        if r.correct: streak+=1
        else: break
    if not recent.correct:
        interval=1; difficulty=min(1.0,recent.confidence+0.2); reason="Retrieval failure: return quickly with a lower-friction prompt and feedback."
    else:
        ease=max(1.3,2.5-0.8*(1-recent.confidence))
        interval=1 if streak==1 else 3 if streak==2 else round(7*(ease/2.5)**(streak-2))
        interval=min(120,max(base_interval,interval)); difficulty=max(0.0,min(1.0,1-recent.confidence)); reason="Successful unaided retrieval: increase spacing cautiously."
    return RetrievalPlan(objective_id,today+interval,interval,difficulty,reason)

def retrieval_quality(records:tuple[ResponseRecord,...])->float:
    """Accuracy weighted by independence and confidence calibration; no credit for hints/open-book."""
    eligible=[r for r in records if not r.hint_used and not r.open_book]
    if not eligible:return 0.0
    total=0.0; weights=0.0
    for r in eligible:
        calibration=1.0-abs(float(r.correct)-r.confidence)
        w=0.75+0.25*calibration
        total+=w*float(r.correct);weights+=w
    return total/weights
