from __future__ import annotations
from .models import LearnerProfile, InstructionalDesign, LoadEstimate, LoadBand

def estimate_cognitive_load(learner: LearnerProfile, design: InstructionalDesign) -> LoadEstimate:
    """Transparent heuristic load model; scores are decision aids, not direct measures."""
    obj=design.objective
    # Element interactivity is scaled logarithmically: doubling element count does not double load.
    element_pressure=min(1.0, (obj.element_count.bit_length()-1)/6)
    intrinsic=0.55*obj.element_interactivity + 0.25*obj.cognitive_complexity + 0.20*element_pressure
    # Prior knowledge reduces effective intrinsic demand, but never below a floor.
    intrinsic_eff=intrinsic*(1.0-0.65*learner.prior_knowledge)
    segmentation_penalty=max(0.0, 0.65-design.segment_count/ max(1,obj.element_count))
    effective_split_attention=design.split_attention_risk*(1.0-0.50*design.visual_verbal_coordination)
    # Redundant narration is more costly when the learner already knows the material (expertise reversal).
    redundancy_cost=design.redundant_information*(0.65+0.35*learner.prior_knowledge)
    extraneous=(0.30*effective_split_attention + 0.25*redundancy_cost +
                0.25*design.irrelevant_information + 0.20*segmentation_penalty)
    extraneous=min(1.0,extraneous)
    # Schema-building effort is tracked separately; it is not assumed to be a universally distinct load store.
    schema_effort=min(1.0, 0.45*obj.transfer_distance + 0.30*(1-learner.prior_knowledge) + 0.25*design.learner_control)
    usable=max(0.15, 1.0-0.45*learner.fatigue-0.25*(1-learner.language_proficiency))
    total=intrinsic_eff+extraneous
    ratio=total/usable
    band=LoadBand.LOW if ratio<0.45 else LoadBand.MODERATE if ratio<0.75 else LoadBand.HIGH if ratio<1.0 else LoadBand.EXCESSIVE
    rec=[]
    if intrinsic_eff>0.60: rec += ["Activate prerequisites before introducing the full task.","Reduce simultaneous interacting elements; teach a coherent sub-skill first."]
    if extraneous>0.30: rec += ["Remove irrelevant detail and redundant explanation.","Integrate labels, diagrams and explanations to reduce split attention."]
    if design.segment_count < max(2,obj.element_count//2): rec.append("Segment the explanation into short, learner-paced units with checks between segments.")
    if learner.prior_knowledge<0.35 and design.worked_example: rec.append("Use a complete worked example, then fade support gradually.")
    if learner.prior_knowledge>=0.65: rec.append("Consider completion problems or faded examples instead of another full worked example.")
    if learner.fatigue>0.7: rec.append("Shorten the session and defer high-interactivity material.")
    if not rec: rec.append("Current design appears within the heuristic load budget; verify with learner performance and feedback.")
    return LoadEstimate(round(intrinsic_eff,4),round(extraneous,4),round(schema_effort,4),round(total,4),round(usable,4),band,tuple(rec))

def worked_example_fading(prior_knowledge: float, mastery: float) -> tuple[float,...]:
    """Returns fraction of solution steps left visible, from full model toward independent work."""
    for x in (prior_knowledge,mastery):
        if not 0<=x<=1: raise ValueError("inputs must be in [0,1]")
    support=max(0.0,min(1.0,1.0-0.55*prior_knowledge-0.45*mastery))
    return tuple(round(v,3) for v in (1.0, max(0.0,support), max(0.0,support*0.55), 0.0))
