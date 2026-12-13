from __future__ import annotations
from dataclasses import dataclass
from .models import LearnerProfile, LearningObjective, Phase, Directive

@dataclass(frozen=True,slots=True)
class LessonState:
    objective_id: str
    phase: Phase = Phase.ORIENT
    current_step: int = 0
    verified_steps: tuple[bool,...] = ()
    step_scores: tuple[float,...] = ()

class DirectInstructionPlanner:
    """Explicit modelling -> guided practice -> independent practice with verified gates."""
    def __init__(self, objective: LearningObjective, steps: tuple[str,...], step_threshold: float=.80):
        if not steps or not 0<step_threshold<=1: raise ValueError("steps and valid threshold required")
        self.objective=objective; self.steps=tuple(steps); self.threshold=step_threshold
    def initial(self) -> Directive:
        return Directive("state_objective_and_activate_prerequisites",Phase.ORIENT,"Make the goal, success criteria and prerequisite knowledge explicit.",self.objective.objective_id,{"objective":self.objective.description})
    def plan(self, state: LessonState, learner: LearnerProfile) -> Directive:
        if state.objective_id != self.objective.objective_id: raise ValueError("lesson state/objective mismatch")
        if state.phase is Phase.ORIENT: return Directive("model_complete_thinking_and_solution",Phase.I_DO,"Teacher models a worked example and makes decision steps visible.",self.objective.objective_id,{"step":self.steps[state.current_step],"think_aloud":True,"worked_example_support":round(max(0.0,1.0-0.55*learner.prior_knowledge-0.45*learner.recent_success),3)})
        if state.phase is Phase.I_DO: return Directive("guided_practice_with_prompts",Phase.WE_DO,"Shift responsibility gradually; check every critical step.",self.objective.objective_id,{"step":self.steps[state.current_step],"prompt_level":"high"})
        if state.phase is Phase.WE_DO: return Directive("independent_attempt",Phase.YOU_DO,"Learner attempts without answer-bearing prompts.",self.objective.objective_id,{"step":self.steps[state.current_step],"prompt_level":"minimal"})
        if state.phase is Phase.YOU_DO:
            if len(state.step_scores)<=state.current_step or state.step_scores[state.current_step]<self.threshold:
                return Directive("reteach_and_repractice_current_step",Phase.I_DO,"Independent step evidence below threshold; do not advance.",self.objective.objective_id,{"step":self.steps[state.current_step],"threshold":self.threshold})
            if state.current_step+1<len(self.steps): return Directive("advance_to_next_step",Phase.I_DO,"Current step independently verified.",self.objective.objective_id,{"next_step":self.steps[state.current_step+1]})
            return Directive("begin_cumulative_retrieval",Phase.RETRIEVAL,"All instructional steps passed; verify durable independent recall.",self.objective.objective_id,{"step_count":len(self.steps)})
        return Directive("lesson_phase_complete",state.phase,"No further direct-instruction action required.",self.objective.objective_id)
    def record_independent_step(self,state:LessonState,score:float)->LessonState:
        if not 0<=score<=1: raise ValueError("score must be in [0,1]")
        scores=list(state.step_scores); verified=list(state.verified_steps)
        while len(scores)<=state.current_step: scores.append(0.0); verified.append(False)
        scores[state.current_step]=score; verified[state.current_step]=score>=self.threshold
        return LessonState(state.objective_id,Phase.YOU_DO,state.current_step,tuple(verified),tuple(scores))
    def advance(self,state:LessonState)->LessonState:
        if state.phase is Phase.ORIENT: return LessonState(state.objective_id,Phase.I_DO,state.current_step,state.verified_steps,state.step_scores)
        if state.phase is Phase.I_DO: return LessonState(state.objective_id,Phase.WE_DO,state.current_step,state.verified_steps,state.step_scores)
        if state.phase is Phase.WE_DO: return LessonState(state.objective_id,Phase.YOU_DO,state.current_step,state.verified_steps,state.step_scores)
        if state.phase is Phase.YOU_DO and state.current_step<len(state.verified_steps) and state.verified_steps[state.current_step]:
            return LessonState(state.objective_id,Phase.I_DO,state.current_step+1,state.verified_steps,state.step_scores)
        raise PermissionError("phase cannot advance without required evidence")
