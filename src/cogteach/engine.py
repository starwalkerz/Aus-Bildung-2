from __future__ import annotations
from .models import *
from .clt import estimate_cognitive_load, worked_example_fading
from .direct_instruction import DirectInstructionPlanner, LessonState
from .retrieval import schedule_next, retrieval_quality
from .classroom import ColdCallSelector, ShowCallAnalyzer
from .mastery import evaluate_mastery, issue_mastery_record, mastery_progress
from .quiz import HighFrequencyQuizPlanner
from .bildung import BildungWorkspace

class CognitiveInstructionEngine:
    """A complete, host-agnostic facade over the instructional subsystems."""
    def estimate_load(self,learner:LearnerProfile,design:InstructionalDesign)->LoadEstimate: return estimate_cognitive_load(learner,design)
    def fading_schedule(self,learner:LearnerProfile,mastery:float)->tuple[float,...]: return worked_example_fading(learner.prior_knowledge,mastery)
    def lesson(self,objective:LearningObjective,steps:tuple[str,...],step_threshold:float=.80)->DirectInstructionPlanner: return DirectInstructionPlanner(objective,steps,step_threshold)
    def quiz_planner(self)->HighFrequencyQuizPlanner: return HighFrequencyQuizPlanner()
    def bildung_workspace(self,mastery_record:MasteryRecord)->BildungWorkspace: return BildungWorkspace(mastery_record)
    def cold_call(self)->ColdCallSelector: return ColdCallSelector()
    def show_call(self)->ShowCallAnalyzer: return ShowCallAnalyzer()
    def retrieval_plan(self,objective_id:str,history:tuple[ResponseRecord,...],today:int): return schedule_next(objective_id,history,today)
    def retrieval_score(self,records:tuple[ResponseRecord,...])->float: return retrieval_quality(records)
    def mastery(self,learner_id:str,objective_id:str,records:tuple[ResponseRecord,...],threshold:float=.90,min_items:int=8,min_cycles:int=2): return evaluate_mastery(learner_id,objective_id,records,threshold,min_items,min_cycles)
    def certify(self,decision:MasteryDecision,records:tuple[ResponseRecord,...],issued_day:int): return issue_mastery_record(decision,records,issued_day)
    def progress(self,records:tuple[ResponseRecord,...],learner_id:str,objective_id:str): return mastery_progress(records,learner_id,objective_id)
