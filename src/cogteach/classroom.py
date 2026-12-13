from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict
from .models import LearnerProfile, ErrorTrace

@dataclass(frozen=True,slots=True)
class ColdCallPlan:
    learner_id:str
    wait_seconds:float
    prompt:str
    support_level:str
    selection_reason:str

class ColdCallSelector:
    """Equity-aware deterministic rotation; never selects by low ability or public failure."""
    def select(self, learners:tuple[LearnerProfile,...], participation_counts:dict[str,int], last_selected:dict[str,int], turn:int, prompt:str, wait_seconds:float=5.0)->ColdCallPlan:
        if not learners: raise ValueError("at least one learner required")
        # Prioritize those least recently called, then least often called; stable ID breaks ties.
        chosen=min(learners,key=lambda p:(last_selected.get(p.learner_id,-10**9),participation_counts.get(p.learner_id,0),p.learner_id))
        support="scaffolded" if chosen.confidence<.35 or chosen.recent_success<.45 else "standard"
        return ColdCallPlan(chosen.learner_id,max(3.0,wait_seconds),prompt,support,"Equitable participation rotation; support is adjusted without lowering the learning goal.")

@dataclass(frozen=True,slots=True)
class ShowCallReport:
    anonymized_examples:tuple[dict,...]
    common_error_patterns:tuple[tuple[str,int],...]
    teacher_questions:tuple[str,...]
    next_instructional_move:str

class ShowCallAnalyzer:
    def analyze(self,traces:tuple[ErrorTrace,...],max_examples:int=3)->ShowCallReport:
        deviations=[t for t in traces if t.expected!=t.observed]
        counts=defaultdict(int)
        for t in deviations: counts[t.error_type]+=1
        examples=tuple({"objective_id":t.objective_id,"task_step":t.task_step,"expected":t.expected,"observed":t.observed,"error_type":t.error_type,"work":t.anonymized_work} for t in deviations[:max_examples])
        patterns=tuple(sorted(counts.items(),key=lambda x:(-x[1],x[0])))
        questions=("What was the learner trying to do at this step?","Which assumption or representation produced the divergence?","What is the smallest correction that preserves the valid reasoning?","Can we test the correction on a new example?")
        move="reteach_the_most_frequent_prerequisite_error" if patterns else "extend_with_a_transfer_problem"
        return ShowCallReport(examples,patterns,questions,move)

@dataclass(frozen=True, slots=True)
class NoOptOutState:
    learner_id: str
    original_prompt: str
    current_prompt: str
    hint_index: int = 0
    phase: str = "initial_response"
    completed: bool = False

class NoOptOutLoop:
    """Supportive return-to-learner sequence after an initial non-response or error."""
    def __init__(self, learner_id: str, prompt: str, hints: tuple[str, ...], model_answer: str):
        if not learner_id.strip() or not prompt.strip() or not model_answer.strip():
            raise ValueError("learner, prompt and model answer are required")
        self.hints=tuple(hints); self.model_answer=model_answer
        self.state=NoOptOutState(learner_id,prompt,prompt)

    def respond(self, answer: str, validator) -> NoOptOutState:
        if self.state.completed: return self.state
        if self.state.phase == "return_to_learner":
            if validator(answer):
                self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
                    self.state.original_prompt,self.state.hint_index,"completed",True)
            else:
                self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
                    self.model_answer,self.state.hint_index,"model_and_restate",False)
            return self.state
        if validator(answer):
            self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
                self.state.original_prompt,self.state.hint_index,"completed",True)
        elif self.state.hint_index < len(self.hints):
            idx=self.state.hint_index
            self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
                self.hints[idx],idx+1,"scaffold",False)
        else:
            self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
                self.model_answer,self.state.hint_index,"model_and_restate",False)
        return self.state

    def model_then_return(self) -> NoOptOutState:
        if self.state.phase != "model_and_restate":
            raise PermissionError("model answer is only shown after scaffold attempts")
        self.state=NoOptOutState(self.state.learner_id,self.state.original_prompt,
            self.state.original_prompt,self.state.hint_index,"return_to_learner",False)
        return self.state
