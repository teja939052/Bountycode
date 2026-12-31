"""Career formative rehearsals, not employment scoring or interview predictions."""
from .nexus_lesson import lesson, explain, choice, order, check, teaching_case

PROJECT_CROSS_QUESTION = lesson(
    "nexus_interview_project_defense","nexus_interview_project_defense","technical_interview.system_design_interview",
    "Project interview: defend a real design decision",20,
    ["Use evidence from your own project to answer a cross-question and distinguish observation from a claim."],
    [
        explain("feel","Feel · an interviewer probes your project","Choose a project you actually worked on. Keep a real commit, test, measurement or architecture sketch nearby. Do not fabricate a metric or claim someone else's contribution."),
        explain("discover","Discover · practice with a synthetic example","Example: a student club site uses a relational database to prevent duplicate registrations. An actual unique constraint and a concurrency test would support that choice; the toy example is not a claim about your project."),
        choice("predict","Predict · meaningful evidence","Asked how you prevented duplicates, which response is strongest?",["It is very scalable","Describe the constraint, test and known limitations","List unrelated frameworks","Claim no bugs ever"],1,"A mechanism plus verifiable evidence and scope is more credible."),
        order("build","Build · structure your answer","Arrange a concise answer about a real design decision.",["State limitation and next experiment","Explain decision and trade-off","Set context and requirement","Give concrete evidence/result"],[2,1,3,0]),
        choice("break","Break · challenge an unsupported metric","You never measured throughput. What should you say?",["Invent a large number","Copy a benchmark from another system","Say it is unmeasured and propose a test","Guarantee production performance"],2,"Unmeasured evidence must remain unmeasured."),
        explain("contrast","Contrast · three follow-up questions","Rehearse aloud: show the feature request-to-schema path, constraints, authorization boundary, and one actual test. Why not the alternative? What fails under concurrent use? New requirement: prevent duplicates across multiple clubs without blocking valid registration to other clubs. Explain the changed key, migration and regression case. How would you measure the limitation? Point to your actual evidence. The platform does not judge speech or verify personal project claims."),
        choice("transfer","Transfer · scope of personal work","A teammate built deployment. How should you describe it?",["Say you alone built it","Avoid any team credit","Claim ownership if asked twice","Identify their ownership and explain your actual integration contribution"],3,"Accurate attribution is essential."),
        explain("return","Return · record your practice externally if desired","Use a checklist: real project, specific decision, alternative, verified result, limitation and next experiment. No automated narrative score or hiring prediction is provided.")
    ],
    [check("claim","What supports a specific performance claim?",["A measured test with context","A logo","A guessed number","An unrelated metric"],0,"Evidence must match the claim."),
     check("unknown","How should an unknown result be labeled?",["Certain success","Not measured","Verified","Guaranteed"],1,"Keep uncertainty explicit."),
     check("tradeoff","What should a design answer include?",["Only buzzwords","Only a title","An alternative and its trade-off","No constraints"],2,"Alternatives give the decision context."),
     check("contribution","Who should be credited for a teammate's work?",["The interviewer","The model","Nobody","The teammate"],3,"Describe ownership truthfully.")],
    ["docs/BOUNTYCODE_FINAL_PRD.md#j1"])

BUG_BEFORE = """def total(items):
    result = 0
    for i in range(len(items)-1):
        result += items[i]
    return result
print(total([4, 7, 9]))
"""
BUG_AFTER = """def total(items):
    result = 0
    for item in items:
        result += item
    return result
assert total([]) == 0
assert total([4]) == 4
assert total([4, 7, 9]) == 20
print(total([4, 7, 9]))
"""
LIVE_DEBUG = lesson(
    "nexus_interview_live_debug","nexus_interview_live_debug","technical_interview.debugging_interview",
    "Live debugging interview: reproduce, isolate and verify",19,
    ["Trace a failing example aloud, isolate the actual defect and verify the smallest repair."],
    [
        explain("feel","Feel · the result is wrong","A toy sum returns 11 instead of 20 for [4,7,9]. Preserve the input before touching the code."),
        explain("discover","Discover · trace the observed defect","Inspect the loop boundary and compare expected with actual indices.",teaching_cases=[teaching_case("Failing implementation",BUG_BEFORE,"11","range(2) visits indices 0 and 1."),teaching_case("Repair and tests",BUG_AFTER,"20","Iterate values and check empty, singleton and multiple elements.")]),
        choice("predict","Predict · smallest counterexample","Which nonempty input produces a wrong output immediately?",["[]","[4]","[0,0]","[0]"],1,"The loop runs zero times for [4], producing 0 rather than 4."),
        order("build","Build · narrate the work","Order the debugging approach.",["Repair loop and run regression tests","Reproduce failure","State expected behavior","Inspect boundary and confirm hypothesis"],[2,1,3,0]),
        choice("break","Break · plausible wrong hypothesis","A teammate says integer overflow caused this toy failure. Which evidence refutes that?",["The editor theme","The candidate's confidence","The trace skips index 2","The function name"],2,"The actual trace directly explains the missing 9."),
        explain("contrast","Contrast · communicate under uncertainty","Contrast two hypotheses: wrong loop boundary versus corrupted input. Print the input and visited indices to discriminate. Say what you observe, what you suspect and what would disprove it. Avoid broad rewrites until localized evidence supports them. If stuck, ask for input constraints."),
        choice("transfer","Transfer · edge case","A new input [8] should produce?",["0","1","7","8"],3,"A singleton regression guards the original boundary issue."),
        explain("return","Return · self-rehearsal","Explain the counterexample, trace, minimal fix, and regression tests. This is practice, not a timed proctored interview or employer assessment.")
    ],
    [check("reproduce","First preserve which artifact?",["A failing input and observed output","A new random implementation","A hiring prediction","A password"],0,"Reproduction precedes repair."),
     check("hypothesis","Which confirms the suspected boundary?",["A larger font","The visited indices","A guess","The file extension"],1,"Trace the loop."),
     check("verify","Which test catches a skipped last item?",["Only empty input","Only [0]","[4] expecting 4","Only type name"],2,"Nonzero singleton exposes the bug."),
     check("scope","Can passing these tests establish all correctness?",["Yes","Always","Only for Java","No; the tested cases are limited"],3,"Tests are evidence within their scope.")],
    ["docs/BOUNTYCODE_FINAL_PRD.md#j1"],language="python")
