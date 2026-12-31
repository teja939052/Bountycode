"""Unpublished Git and testing candidate, no live repo actions by learners."""
from .nexus_lesson import lesson, explain, choice, order, check, teaching_case
LESSON_ID = "cs_git_testing_01"
VERSION = "2.0.0"
SKILL_ID = "software_engineering.git_version_control"
COMPANY_RELEVANCE = []
EST_MINUTES = 17
XP_REWARD = 0
TEST_BEFORE = """def clamp(n):
    return min(n, 100)
print(clamp(-5))
"""
TEST_AFTER = """def clamp(n):
    return max(0, min(n, 100))
assert clamp(-5) == 0
assert clamp(50) == 50
assert clamp(101) == 100
print(clamp(-5))
"""
GIT_TESTING_LESSON = lesson("cs_git_testing",LESSON_ID,SKILL_ID,
    "Git and testing: branch safely, verify a change",EST_MINUTES,
    ["Distinguish a working tree, staging area, commit and branch; use regression tests before merging."],
    [explain("feel","Feel · a change is not yet a commit","Editing a file changes the working tree. Staging chooses the content for a commit. A local commit is not automatically pushed."),
     explain("discover","Discover · branch pointer and tests","Toy repo starts at commit A on main. Create fix-clamp from A, commit B there, then merge B into main after review. If main has not diverged, the merge can fast-forward.",request_preview="main → A\nfix-clamp → A → B\nAfter approved fast-forward: main → B"),
     choice("predict","Predict · staging and commit","A tracked file is changed and staged, then edited again without staging. Which version goes into a normal git commit?",["The newest working-tree edit","The staged content","Both as separate commits","The remote version"],1,"The index determines ordinary committed content."),
     order("build","Build · small reviewed repair","Put this local branch workflow in order.",["Review diff and commit staged change","Create a branch from the agreed base","Integrate through team review","Reproduce and run regression tests after fixing"],[1,3,0,2]),
     explain("case","Contrast · code repair with regression","Compare a failing boundary with a repair that tests three ranges.",teaching_cases=[teaching_case("Before",TEST_BEFORE,"-5","The lower boundary is missing."),teaching_case("After",TEST_AFTER,"0","Both bounds are enforced and tested.")]),
     choice("break","Break · shared history","A shared branch changed while you worked. Before integrating, what is a safe action?",["Force-push blindly","Delete teammates' changes","Inspect updated history and resolve conflicts under team workflow","Ignore tests"],2,"Preserve shared work and follow review policy."),
     choice("transfer","Transfer · reason about tests","A fix only tested clamp(50). Which new case catches the reported lower-bound bug?",["clamp(60)==60","clamp(100)==100","clamp(0)==0","clamp(-5)==0"],3,"The negative input exposes the original defect."),
     explain("return","Return · explain your diff","Describe the failure, smallest fix, tests run, remaining limitations and exact changes for a reviewer. Do not rewrite shared history without approval.")],
    [check("stage","What selects content for a normal commit?",["The staging area","The remote URL","A branch name alone","A terminal color"],0,"The index stores staged changes."),
     check("local","Does commit alone send code to a remote?",["Yes","No","Only on main","Only with Python"],1,"Push is a separate action."),
     check("ff","When can a merge fast-forward?",["Every conflict","Never","Current tip is an ancestor of target tip","Only after deleting files"],2,"The pointer can move without a merge commit."),
     check("regress","What establishes the original bug is tested?",["A screenshot alone","More frameworks","A branch name","A regression case failing before and passing after"],3,"It directly exercises the failure.")],
    ["docs/BOUNTYCODE_FINAL_PRD.md","backend/app/content/curriculum/cs_git_testing.py (pinned baseline)"],version=VERSION,module_id="computer_science:git_testing",language="python")
