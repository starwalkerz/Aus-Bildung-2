from __future__ import annotations
from dataclasses import dataclass
from .models import AxisState, MasteryRecord
from .mastery import verify_mastery_record

@dataclass(frozen=True, slots=True)
class InquiryDirective:
    action: str
    axis: AxisState
    learner_id: str
    question: str
    references: tuple[str, ...] = ()
    rubric: None = None
    scripted_steps: None = None

@dataclass(frozen=True, slots=True)
class VoluntaryScaffoldRequest:
    learner_id: str
    objective_id: str
    reason: str

class BildungWorkspace:
    """Open inquiry available after mastery; re-entry to structured learning is voluntary."""
    def __init__(self, mastery_record: MasteryRecord):
        if not verify_mastery_record(mastery_record):
            raise PermissionError("a valid mastery record is required to enter Bildung")
        self.mastery_record=mastery_record
        self.axis=AxisState.BILDUNG

    def inquire(self, question: str, references: tuple[str, ...] = ()) -> InquiryDirective:
        if not question.strip(): raise ValueError("an inquiry question is required")
        return InquiryDirective("open_ended_inquiry",self.axis,self.mastery_record.learner_id,question,tuple(references))

    def request_scaffold(self, request: VoluntaryScaffoldRequest) -> dict:
        if request.learner_id != self.mastery_record.learner_id:
            raise PermissionError("only the learner who earned this mastery record may request re-entry")
        if not request.objective_id.strip() or not request.reason.strip():
            raise ValueError("objective and reason are required")
        return {"action":"voluntary_ausbildung_reentry","axis":AxisState.AUSBILDUNG.value,
                "learner_id":request.learner_id,"objective_id":request.objective_id,"reason":request.reason}
