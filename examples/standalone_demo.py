from cogteach import (
    CognitiveInstructionEngine, LearnerProfile, LearningObjective,
    InstructionalDesign, QuizItem, LoadBand, LoadEstimate,
)

engine = CognitiveInstructionEngine()
learner = LearnerProfile("learner-001", prior_knowledge=0.2, recent_success=0.55)
objective = LearningObjective(
    "fractions.add.unlike", "Add fractions with unlike denominators",
    prerequisite_ids=("fractions.equivalence",), element_count=5,
    element_interactivity=0.8, cognitive_complexity=0.7,
)
design = InstructionalDesign(
    "lesson.fractions.01", objective, worked_example=True,
    segment_count=3, split_attention_risk=0.3,
    redundant_information=0.1, irrelevant_information=0.05,
    visual_verbal_coordination=0.8,
)
load = engine.estimate_load(learner, design)
print("CLT estimate:", load)

lesson = engine.lesson(objective, (
    "Find a common denominator",
    "Convert both fractions",
    "Add the numerators",
    "Simplify the result",
))
print("Opening move:", lesson.initial())

quiz_items = (
    QuizItem("q1", objective.objective_id, "What denominator is common to 1/3 and 1/4?", .35),
    QuizItem("q2", objective.objective_id, "Convert 1/3 to twelfths.", .45),
    QuizItem("q3", objective.objective_id, "Explain why denominators are not added.", .75, cumulative=True),
)
print("Checkpoint:", engine.quiz_planner().plan_checkpoint(quiz_items, load, learner.recent_success))
