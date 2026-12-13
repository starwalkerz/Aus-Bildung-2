from cogteach import *

def fixture_records():
    return tuple(ResponseRecord("s1","o1",f"i{i}",True,confidence=.95,timestamp_day=day,cycle_id=f"cycle-{cycle}") for cycle, day, i in [(0,0,0),(0,0,1),(0,0,2),(0,0,3),(1,0,4),(1,0,5),(1,0,6),(1,0,7)])

def test_clt_prior_knowledge_reduces_intrinsic_estimate():
    o=LearningObjective("o","objective",element_count=8,element_interactivity=.9)
    d=InstructionalDesign("d",o,segment_count=3,split_attention_risk=.2)
    low=estimate_cognitive_load(LearnerProfile("a",prior_knowledge=0),d)
    high=estimate_cognitive_load(LearnerProfile("b",prior_knowledge=.8),d)
    assert high.intrinsic < low.intrinsic

def test_direct_instruction_requires_step_evidence():
    o=LearningObjective("o","objective"); p=DirectInstructionPlanner(o,("one","two"))
    s=LessonState("o")
    s=p.advance(s); s=p.advance(s); s=p.advance(s)
    with pytest.raises(PermissionError): p.advance(s)
    s=p.record_independent_step(s,.9); assert s.verified_steps[0]
    assert p.advance(s).current_step==1

def test_mastery_ignores_assisted_and_retries():
    records=fixture_records()+(ResponseRecord("s1","o1","assisted",True,hint_used=True,timestamp_day=2,cycle_id="cycle-2"),)
    d=evaluate_mastery("s1","o1",records)
    assert d.mastered and d.evidence_count==8
    assert issue_mastery_record(d,records,2).record_hash

def test_mastery_does_not_count_duplicate_item_as_independent():
    rs=fixture_records()+(ResponseRecord("s1","o1","i0",False,timestamp_day=2,attempt=2,cycle_id="cycle-0"),)
    d=evaluate_mastery("s1","o1",rs)
    assert d.evidence_count==8 and not d.mastered

def test_cold_call_rotation_is_fair_and_waits():
    learners=(LearnerProfile("a"),LearnerProfile("b"),LearnerProfile("c"))
    s=ColdCallSelector(); one=s.select(learners,{}, {},1,"Explain",1)
    two=s.select(learners,{one.learner_id:1},{one.learner_id:1},2,"Explain")
    assert one.learner_id!=two.learner_id and one.wait_seconds>=3

def test_show_call_groups_errors():
    traces=(ErrorTrace("a","o","s","4","5","sign"),ErrorTrace("b","o","s","4","6","sign"))
    r=ShowCallAnalyzer().analyze(traces)
    assert r.common_error_patterns[0]==("sign",2)

def test_retrieval_excludes_hints_and_open_book():
    good=ResponseRecord("a","o","i",True,timestamp_day=0)
    bad=ResponseRecord("a","o","j",False,hint_used=True,open_book=True,timestamp_day=0)
    assert retrieval_quality((good,bad))==1.0
    assert schedule_next("o",(good,bad),1).interval_days==1
    second=ResponseRecord("a","o","i2",True,timestamp_day=1)
    assert schedule_next("o",(good,second),1).interval_days==3

import pytest

def test_quiz_planner_reduces_volume_under_high_load():
    obj=LearningObjective("o","objective")
    design=InstructionalDesign("d",obj)
    high=LoadEstimate(.8,.3,.2,1.1,.8,LoadBand.EXCESSIVE,())
    items=tuple(QuizItem(str(i),"o",f"Question {i}",difficulty=i/5) for i in range(5))
    plan=HighFrequencyQuizPlanner().plan_checkpoint(items,high,.4)
    assert len(plan.items)==1 and plan.checkpoint_after_segment


def test_bildung_requires_mastery_and_allows_voluntary_reentry():
    records=fixture_records()
    decision=evaluate_mastery("s1","o1",records)
    record=issue_mastery_record(decision,records,2)
    workspace=BildungWorkspace(record)
    inquiry=workspace.inquire("Can this method be generalized to rational functions?")
    assert inquiry.axis is AxisState.BILDUNG and inquiry.rubric is None
    request=VoluntaryScaffoldRequest("s1","o1","I want a structured refresher")
    assert workspace.request_scaffold(request)["axis"]==AxisState.AUSBILDUNG.value

def test_bildung_rejects_tampered_mastery_record():
    records=fixture_records(); decision=evaluate_mastery("s1","o1",records)
    record=issue_mastery_record(decision,records,2)
    from dataclasses import replace
    with pytest.raises(PermissionError): BildungWorkspace(replace(record,issued_day=99))


def test_no_opt_out_returns_to_original_learner_after_model():
    loop=NoOptOutLoop("s1","What is 6 x 7?",("Use 6 x 5 plus 6 x 2.",),"42")
    state=loop.respond("I don't know",lambda x:x.strip()=="42")
    assert state.phase=="scaffold"
    state=loop.respond("still unsure",lambda x:x.strip()=="42")
    assert state.phase=="model_and_restate"
    state=loop.model_then_return()
    assert state.current_prompt=="What is 6 x 7?"
    assert loop.respond("42",lambda x:x.strip()=="42").completed

def test_mastery_record_cannot_be_issued_from_different_evidence():
    records=fixture_records(); decision=evaluate_mastery("s1","o1",records)
    with pytest.raises(PermissionError): issue_mastery_record(decision,records[:3],2)


def test_nested_cycle_requires_learning_then_questioning_and_two_cycles():
    from cogteach import (
        start_episode, record_learning_evidence, begin_questioning,
        record_question_response, CriterionResponse, evaluate_episode,
        AggregateCycle, add_episode_result, evaluate_aggregate,
    )
    criterion = "understanding.recall"
    aggregate = AggregateCycle("set-1", "s1", "o1")
    for cycle in (1, 2):
        ep = start_episode(f"ep-{cycle}", "s1", "o1", criterion, cycle)
        with pytest.raises(PermissionError):
            record_question_response(ep, CriterionResponse("q0", True))
        ep = record_learning_evidence(ep, "Learner gives an explanation.")
        ep = begin_questioning(ep)
        for i in range(5):
            ep = record_question_response(ep, CriterionResponse(f"q{cycle}-{i}", True))
        result = evaluate_episode(ep)
        assert result is not None
        aggregate = add_episode_result(aggregate, result)
    decision = evaluate_aggregate(aggregate)
    recall = next(s for s in decision.criteria if s.criterion_id == criterion)
    assert recall.mastered
    assert not decision.mastered  # the other eight dragons remain open


def test_cycle_aggregate_rejects_reused_items_and_requires_all_nine():
    from cogteach import (
        start_episode, record_learning_evidence, begin_questioning,
        record_question_response, CriterionResponse, evaluate_episode,
        AggregateCycle, add_episode_result, evaluate_aggregate,
    )
    def passing_result(ep_id, criterion, prefix):
        ep = start_episode(ep_id, "s1", "o1", criterion)
        ep = record_learning_evidence(ep, "Worked example and learner explanation.")
        ep = begin_questioning(ep)
        for i in range(5):
            ep = record_question_response(ep, CriterionResponse(f"{prefix}-{i}", True))
        return evaluate_episode(ep)
    aggregate = AggregateCycle("set", "s1", "o1")
    r1 = passing_result("e1", "understanding.recall", "same")
    r2 = passing_result("e2", "understanding.recall", "same")
    aggregate = add_episode_result(aggregate, r1)
    with pytest.raises(ValueError):
        add_episode_result(aggregate, r2)
    assert not evaluate_aggregate(aggregate).mastered


def test_mastery_uses_cycles_not_days():
    records = tuple(
        ResponseRecord("s1", "o1", f"new-{i}", True, timestamp_day=0, cycle_id=f"c{i//4}")
        for i in range(8)
    )
    assert evaluate_mastery("s1", "o1", records).mastered
    same_cycle = tuple(
        ResponseRecord("s1", "o1", f"same-{i}", True, timestamp_day=i, cycle_id="one")
        for i in range(8)
    )
    assert not evaluate_mastery("s1", "o1", same_cycle).mastered


def test_all_nine_dragons_close_aggregate():
    from cogteach import (
        ALL_CRITERIA, start_episode, record_learning_evidence, begin_questioning,
        record_question_response, CriterionResponse, evaluate_episode,
        AggregateCycle, add_episode_result, evaluate_aggregate, close_aggregate,
        AggregateStatus,
    )
    aggregate = AggregateCycle("complete-set", "s1", "o1")
    for criterion_index, criterion in enumerate(ALL_CRITERIA):
        for cycle in (1, 2):
            ep = start_episode(
                f"{criterion}-episode-{cycle}", "s1", "o1", criterion, cycle
            )
            ep = record_learning_evidence(ep, f"Learning evidence for {criterion}")
            ep = begin_questioning(ep)
            for item in range(5):
                ep = record_question_response(
                    ep,
                    CriterionResponse(f"{criterion}-c{cycle}-q{item}", True),
                )
            result = evaluate_episode(ep)
            assert result is not None
            aggregate = add_episode_result(aggregate, result)
    decision = evaluate_aggregate(aggregate)
    assert decision.mastered
    assert len(decision.criteria) == 9
    assert close_aggregate(aggregate, decision).status is AggregateStatus.MASTERED
