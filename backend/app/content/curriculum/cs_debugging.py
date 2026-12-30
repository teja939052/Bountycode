"""Unpublished debugging foundations candidate; original toy examples."""
from .nexus_lesson import lesson, explain, choice, order, check
LESSON_ID = "cs_debugging_01"
VERSION = "2.0.0"
SKILL_ID = "coding.debugging"
COMPANY_RELEVANCE = []
EST_MINUTES = 15
XP_REWARD = 0
DEBUGGING_LESSON = lesson("cs_debugging",LESSON_ID,SKILL_ID,
    "Debugging fundamentals: evidence before repair",EST_MINUTES,
    ["Distinguish symptom, hypothesis and cause; reproduce an edge case and verify a minimal repair."],
    [explain("feel","Feel · a crash is a symptom","A toy average routine divides sum(values) by len(values). An empty list causes ZeroDivisionError. The exception location identifies where it failed, not the correct product behavior."),
     explain("discover","Discover · agree on a specification","Toy contract: empty list returns None; nonempty list returns arithmetic mean. Trace the inputs before choosing a change.",request_preview="[] → expected None, observed ZeroDivisionError\n[4] → expected 4.0, observed 4.0\n[2,4] → expected 3.0, observed 3.0"),
     choice("predict","Predict · zero denominator","Which observation confirms the direct cause?",["The function name is short","len([]) is 0 when division executes","The editor opens the file","The input is a list"],1,"Division by zero matches the stack evidence."),
     order("build","Build · systematic loop","Order a minimal defect repair.",["Run failing and neighboring cases after fix","State the expected behavior","Reproduce observed failure","Localize cause and implement smallest repair"],[1,2,3,0]),
     choice("break","Break · masking an error","Which repair meets the stated contract?",["Catch every exception and return 0","Always return None","Return None when empty; otherwise compute mean","Return the list length"],2,"This changes only the specified empty case."),
     explain("contrast","Contrast · exceptions and wrong results","An exception is an observable failure; a wrong returned value can fail silently. Test the contract, inspect the call stack and avoid logging secrets. Do not catch unrelated exceptions to hide bugs."),
     choice("transfer","Transfer · preserve neighboring behavior","After the empty-case repair, what must mean([2,4]) return?",["None","6","2","3.0"],3,"The normal behavior must remain intact."),
     explain("return","Return · explain the proof","Record observed input, contract, cause, changed line, tests and remaining risk. Do not equate a successful repair with overall mastery.")],
    [check("sample","Which reproduces the reported failure?",["[]","[4]","[2,4]","[0]"],0,"Empty length gives denominator zero."),
     check("report","Where do you start interpreting a traceback?",["Its text color","The exception and relevant call frames","A random line","The directory name"],1,"Use exception and call frames."),
     check("contract","Who determines behavior for empty input?",["The exception alone","The stack depth","The agreed specification","The number of commits"],2,"The desired behavior is a requirement."),
     check("verify","Which test set is strongest for this narrow fix?",["Only empty","Only one normal case","Only no-input launch","Empty, singleton and multi-item cases"],3,"It checks changed boundary and preserved normal behavior.")],
    ["docs/BOUNTYCODE_FINAL_PRD.md","backend/app/content/curriculum/cs_debugging.py (pinned baseline)"],version=VERSION,module_id="computer_science:debugging")
