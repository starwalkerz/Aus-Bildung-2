import argparse, json
from .models import LearnerProfile, LearningObjective, InstructionalDesign
from .clt import estimate_cognitive_load

def main():
    p=argparse.ArgumentParser(prog="cogteach",description="Standalone cognitive-instruction engine")
    sub=p.add_subparsers(dest="command",required=True)
    c=sub.add_parser("clt-estimate",help="Estimate instructional cognitive-load pressures")
    c.add_argument("--learner",required=True);c.add_argument("--prior-knowledge",type=float,default=0);c.add_argument("--elements",type=int,default=4);c.add_argument("--interactivity",type=float,default=.7);c.add_argument("--split-attention",type=float,default=0);c.add_argument("--irrelevant",type=float,default=0);c.add_argument("--segments",type=int,default=2)
    a=p.parse_args()
    if a.command=="clt-estimate":
        learner=LearnerProfile(a.learner,prior_knowledge=a.prior_knowledge)
        obj=LearningObjective("objective","Example objective",element_count=a.elements,element_interactivity=a.interactivity)
        design=InstructionalDesign("design",obj,segment_count=a.segments,split_attention_risk=a.split_attention,irrelevant_information=a.irrelevant)
        result=estimate_cognitive_load(learner,design)
        print(json.dumps({"intrinsic":result.intrinsic,"extraneous":result.extraneous,"schema_effort":result.schema_effort,"total_estimated":result.total_estimated,"usable_capacity":result.usable_capacity,"band":result.band.value,"recommendations":result.recommendations,"caveat":result.caveat},indent=2))
