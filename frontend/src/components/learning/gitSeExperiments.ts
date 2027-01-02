export const gitSeExperiments={
  "kinetic.git_se.009.v2":{"engine":"gitSe009","title":"Review a pull request","predictionLabel":"Predict next review step","resultLabel":"Next step","fields":[{"key":"checks","label":"Automated checks","initial":"fail","help":"Choose pass or fail."},{"key":"review","label":"Review state","initial":"pending","help":"Choose approved or pending in this fixture."}]},
  "kinetic.git_se.011.v2":{"engine":"gitSe011","title":"Compare Git reset modes","predictionLabel":"Predict HEAD, index and working tree","resultLabel":"Final snapshots","fields":[{"key":"mode","label":"Reset mode","initial":"soft","help":"Choose soft, mixed or hard. The fixture only models tracked files."}]},
  "kinetic.git_se.010.v2":{"engine":"gitSe010","title":"Revert a published change","predictionLabel":"Predict new commit or conflict","resultLabel":"Revert outcome","fields":[{"key":"outcome","label":"Applying the inverse","initial":"clean","help":"Choose clean or conflict. Later changes can interfere with the inverse."}]},
  "kinetic.git_se.008.v2":{"engine":"gitSe008","title":"Refresh a remote-tracking branch","predictionLabel":"Predict origin/main after the action","resultLabel":"origin/main","fields":[{"key":"action","label":"Remote action","initial":"fetch","help":"Choose inspect or fetch; local main stays at A."}]},
  "kinetic.git_se.007.v2": {"engine":"gitSe007","title":"Resolve a conflicting change","predictionLabel":"Predict conflict state","resultLabel":"Conflict state","fields":[{"key":"stage","label":"Resolution step","initial":"edit","help":"Choose inspect, edit, stage or complete. Complete assumes checks passed and all conflicts are resolved."}]},
  "kinetic.git_se.006.v2": {"engine":"gitSe006","title":"Replay a local commit onto updated main","predictionLabel":"Predict replacement commit or conflict","resultLabel":"Rebase outcome","fields":[{"key":"outcome","label":"Replay outcome","initial":"clean","help":"Choose clean or conflict. The fixture models one local feature commit."}]},
  "kinetic.git_se.005.v2": {"engine":"gitSe005","title":"Compare merge histories","predictionLabel":"Predict merge commit or fast-forward","resultLabel":"Merge outcome","fields":[{"key":"history","label":"Branch history","initial":"diverged","help":"Choose diverged or linear. Assume the merge succeeds and fast-forward is allowed."}]},
  "kinetic.git_se.004.v2": {"engine":"gitSe004","title":"Follow a branch pointer","predictionLabel":"Predict feature branch commit","resultLabel":"Feature points to","fields":[{"key":"action","label":"Branch action","initial":"create","help":"Choose create or commit; feature is checked out for the commit."}]},
  "kinetic.git_se.003.v2": {"engine":"gitSe003","title":"Follow two local commits","predictionLabel":"Predict the second commit's parent","resultLabel":"Parent commit","fields":[{"key":"first","label":"First commit snapshot","initial":"v1","help":"Enter a nonempty single-line snapshot."},{"key":"second","label":"Second commit snapshot","initial":"v2","help":"Enter a different snapshot."}]},
  "kinetic.git_se.001.v2": {
    "engine": "gitSe001",
    "title": "Move a file through Git's three local states",
    "predictionLabel": "Predict repository status",
    "resultLabel": "Observed state",
    "fields": [
      {"key":"operation","label":"Git operation","initial":"edit","help":"Choose edit, stage or commit."},
      {"key":"base","label":"Committed file snapshot","initial":"v1","help":"The file content currently recorded by HEAD."},
      {"key":"edited","label":"Edited file snapshot","initial":"v2","help":"A distinct file content after the edit."}
    ]
  },
  "kinetic.git_se.extension.013.v3": {
    "engine": "gitSe013",
    "title": "Inspect uncommitted changes",
    "predictionLabel": "Predict clean or changed",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "head,index,work",
        "initial": "old,staged,edited",
        "help": "Enter three comma-separated single-line file contents: HEAD, index, working tree."
      }
    ]
  },
  "kinetic.git_se.extension.014.v3": {
    "engine": "gitSe014",
    "title": "Inspect staged changes",
    "predictionLabel": "Predict clean or changed",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "head,index,work",
        "initial": "old,staged,edited",
        "help": "Enter HEAD, index, working contents separated by commas."
      }
    ]
  },
  "kinetic.git_se.extension.015.v3": {
    "engine": "gitSe015",
    "title": "Inspect history of commits",
    "predictionLabel": "Predict comma-separated history IDs",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "start revision",
        "initial": "c",
        "help": "Choose a, b or c in linear history a:init → b:validate → c:tests."
      }
    ]
  },
  "kinetic.git_se.extension.016.v3": {
    "engine": "gitSe016",
    "title": "Inspect one historical object",
    "predictionLabel": "Predict commit subject (init, validate or tests)",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "object id",
        "initial": "b",
        "help": "Choose a, b or c in the example history."
      }
    ]
  },
  "kinetic.git_se.extension.017.v3": {
    "engine": "gitSe017",
    "title": "Find changes by commit attribution",
    "predictionLabel": "Predict commit ID (a, b or c)",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "line",
        "initial": "2",
        "help": "Enter line 1–3 in the example current file: header, validate(), test()."
      }
    ]
  },
  "kinetic.git_se.extension.018.v3": {
    "engine": "gitSe018",
    "title": "Locate regression via binary search",
    "predictionLabel": "Predict first bad revision",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "first bad revision",
        "initial": "6",
        "help": "Choose first bad revision 1–15; revision 0 is good, 15 is bad, monotone fixture."
      }
    ]
  },
  "kinetic.git_se.extension.019.v3": {
    "engine": "gitSe019",
    "title": "Save uncommitted changes temporarily",
    "predictionLabel": "Predict number of stashed files",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "stash mode",
        "initial": "tracked",
        "help": "Choose tracked or include-untracked. Fixture: one modified tracked file and one new untracked file."
      }
    ]
  },
  "kinetic.git_se.extension.020.v3": {
    "engine": "gitSe020",
    "title": "Label a release commit",
    "predictionLabel": "Predict tag target ID",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "tag target",
        "initial": "b",
        "help": "Choose tested commit a, b or c. Branch subsequently advances to c."
      }
    ]
  },
  "kinetic.git_se.extension.021.v3": {
    "engine": "gitSe021",
    "title": "Short-lived feature branches",
    "predictionLabel": "Predict merged or pending",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "review",
        "initial": "approved",
        "help": "Choose approved or pending for a focused feature at b, based on main a."
      }
    ]
  },
  "kinetic.git_se.extension.022.v3": {
    "engine": "gitSe022",
    "title": "Maintenance branch for releases",
    "predictionLabel": "Predict release revision (a or a-fix)",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "fix reviewed",
        "initial": "yes",
        "help": "Choose yes or no for a reviewed maintenance fix; main has new feature c."
      }
    ]
  },
  "kinetic.git_se.extension.023.v3": {
    "engine": "gitSe023",
    "title": "Trunk-based integration",
    "predictionLabel": "Predict integrated or blocked",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "checks",
        "initial": "pass",
        "help": "Choose pass or fail; a small reviewed change targets trunk."
      }
    ]
  },
  "kinetic.git_se.extension.024.v3": {
    "engine": "gitSe024",
    "title": "Decouple rollout from deployment",
    "predictionLabel": "Predict visible or hidden",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "flag/cohort",
        "initial": "on,selected",
        "help": "Enter on or off, selected or other, separated by comma. Code already deployed."
      }
    ]
  },
  "kinetic.git_se.extension.025.v3": {
    "engine": "gitSe025",
    "title": "Fast-forward integration",
    "predictionLabel": "Predict fast-forward or not possible",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "ancestry",
        "initial": "ancestor",
        "help": "Choose ancestor or diverged."
      }
    ]
  },
  "kinetic.git_se.extension.026.v3": {
    "engine": "gitSe026",
    "title": "Explicit merge commit history",
    "predictionLabel": "Predict number of merge parents (0 if pending)",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "merge conflict",
        "initial": "clean",
        "help": "Choose clean or conflict for two diverged branch tips b and c."
      }
    ]
  },
  "kinetic.git_se.extension.027.v3": {
    "engine": "gitSe027",
    "title": "Apply selected commit changes",
    "predictionLabel": "Predict new commit or conflict",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "patch outcome",
        "initial": "clean",
        "help": "Choose clean or conflict for cherry-picking hotfix h onto release r."
      }
    ]
  },
  "kinetic.git_se.extension.028.v3": {
    "engine": "gitSe028",
    "title": "Abort an in-progress merge",
    "predictionLabel": "Predict restored or inspect manually",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "pre-merge state",
        "initial": "clean",
        "help": "Choose clean or local-edits before a conflicting merge."
      }
    ]
  },
  "kinetic.git_se.extension.029.v3": {
    "engine": "gitSe029",
    "title": "Boundary-value unit tests",
    "predictionLabel": "Predict eligible or ineligible",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "age",
        "initial": "17",
        "help": "Enter age 0–120; minimum eligible age is 18."
      }
    ]
  },
  "kinetic.git_se.extension.030.v3": {
    "engine": "gitSe030",
    "title": "Partition input cases",
    "predictionLabel": "Predict empty, short or valid length",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "password length",
        "initial": "7",
        "help": "Enter length 0–100; empty, short (1–7), valid length (8+); no other password policy modeled."
      }
    ]
  },
  "kinetic.git_se.extension.031.v3": {
    "engine": "gitSe031",
    "title": "Test doubles supplying known responses",
    "predictionLabel": "Predict greet Ada or not found",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "stub response",
        "initial": "found",
        "help": "Choose found or missing; collaborator supplies predetermined customer result."
      }
    ]
  },
  "kinetic.git_se.extension.032.v3": {
    "engine": "gitSe032",
    "title": "Stateful lightweight dependency replacement",
    "predictionLabel": "Predict Ada or missing",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "save then lookup",
        "initial": "save",
        "help": "Choose save or skip for customer Ada in an initially empty in-memory fake."
      }
    ]
  },
  "kinetic.git_se.extension.033.v3": {
    "engine": "gitSe033",
    "title": "Real component interaction check",
    "predictionLabel": "Predict requires execution or unit only",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "evidence",
        "initial": "real",
        "help": "Choose real or mocked for an HTTP write/read fixture. No actual PostgreSQL is started here."
      }
    ]
  },
  "kinetic.git_se.extension.034.v3": {
    "engine": "gitSe034",
    "title": "Consumer provider interface agreement",
    "predictionLabel": "Predict passes or fails",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "response fields",
        "initial": "id,name",
        "help": "Enter comma-separated response fields; consumer requires id and name."
      }
    ]
  },
  "kinetic.git_se.extension.035.v3": {
    "engine": "gitSe035",
    "title": "Backward-compatible database change",
    "predictionLabel": "Predict preserved or blocked",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "migration",
        "initial": "nullable",
        "help": "Choose nullable or required for a new column with no default on old rows."
      }
    ]
  },
  "kinetic.git_se.extension.036.v3": {
    "engine": "gitSe036",
    "title": "Transaction rollback verification",
    "predictionLabel": "Predict comma-separated final balances",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "second write",
        "initial": "fail",
        "help": "Choose success or fail; initial balances 100 and 40, transfer 20 atomically."
      }
    ]
  },
  "kinetic.git_se.extension.037.v3": {
    "engine": "gitSe037",
    "title": "Full user journey check",
    "predictionLabel": "Predict passes or fails",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "progress after reload",
        "initial": "persisted",
        "help": "Choose persisted or lost; modeled journey sign-in, finish lesson, reload."
      }
    ]
  },
  "kinetic.git_se.extension.038.v3": {
    "engine": "gitSe038",
    "title": "Minimal critical-path verification",
    "predictionLabel": "Predict number of failed checks",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "health,login,route",
        "initial": "pass,pass,fail",
        "help": "Enter pass/fail for three essential post-deploy checks."
      }
    ]
  },
  "kinetic.git_se.extension.039.v3": {
    "engine": "gitSe039",
    "title": "Previously fixed bug guard",
    "predictionLabel": "Predict passes or fails",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "duplicate handling",
        "initial": "idempotent",
        "help": "Choose idempotent or duplicate; same payment request sent twice."
      }
    ]
  },
  "kinetic.git_se.extension.040.v3": {
    "engine": "gitSe040",
    "title": "Unreliable test diagnosis",
    "predictionLabel": "Predict passes or fails",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "completion duration",
        "initial": "120",
        "help": "Enter simulated completion milliseconds 0–1000; fixed wait 100 ms."
      }
    ]
  },
  "kinetic.git_se.extension.041.v3": {
    "engine": "gitSe041",
    "title": "Red phase",
    "predictionLabel": "Predict fails or passes",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "validation",
        "initial": "missing",
        "help": "Choose missing or present for rejection of age 17."
      }
    ]
  },
  "kinetic.git_se.extension.042.v3": {
    "engine": "gitSe042",
    "title": "Green phase",
    "predictionLabel": "Predict number of failing cases",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "minimum age",
        "initial": "18",
        "help": "Enter implementation threshold 0–120; contract minimum 18, test 17/18/19."
      }
    ]
  },
  "kinetic.git_se.extension.043.v3": {
    "engine": "gitSe043",
    "title": "Refactor phase",
    "predictionLabel": "Predict number of observable differences",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "refactor",
        "initial": "same",
        "help": "Choose same or changed; compare extracted validation at 17,18,19."
      }
    ]
  },
  "kinetic.git_se.extension.044.v3": {
    "engine": "gitSe044",
    "title": "Arrange act assert structure",
    "predictionLabel": "Predict passes or fails",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "balance,deposit,expected",
        "initial": "20,5,25",
        "help": "Enter whole nonnegative opening balance, deposit and expected total separated by commas."
      }
    ]
  },
  "kinetic.git_se.extension.045.v3": {
    "engine": "gitSe045",
    "title": "Automated build checks on integration",
    "predictionLabel": "Predict open or blocked",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "build,tests",
        "initial": "pass,fail",
        "help": "Enter pass or fail for build and tests on PR."
      }
    ]
  },
  "kinetic.git_se.extension.046.v3": {
    "engine": "gitSe046",
    "title": "Deployable state with approval",
    "predictionLabel": "Predict eligible, blocked or awaits approval",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "checks,approval",
        "initial": "pass,pending",
        "help": "Enter pass/fail and approved/pending."
      }
    ]
  },
  "kinetic.git_se.extension.047.v3": {
    "engine": "gitSe047",
    "title": "Automatic production rollout",
    "predictionLabel": "Predict eligible or blocked",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "production gates",
        "initial": "pass",
        "help": "Choose pass or fail for all configured production gates under automatic deployment policy."
      }
    ]
  },
  "kinetic.git_se.extension.048.v3": {
    "engine": "gitSe048",
    "title": "Build output reuse",
    "predictionLabel": "Predict matches or mismatch",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "tested,deployed digest",
        "initial": "sha-X,sha-Y",
        "help": "Enter two case-sensitive artifact identifiers separated by comma."
      }
    ]
  },
  "kinetic.git_se.extension.049.v3": {
    "engine": "gitSe049",
    "title": "Container image versus instance",
    "predictionLabel": "Predict number of containers",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "instances",
        "initial": "2",
        "help": "Enter 0–20 containers derived from one image."
      }
    ]
  },
  "kinetic.git_se.extension.050.v3": {
    "engine": "gitSe050",
    "title": "Preserve data beyond container lifetime",
    "predictionLabel": "Predict retained or lost",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "storage",
        "initial": "volume",
        "help": "Choose volume or writable-layer; container writes a record then is removed."
      }
    ]
  },
  "kinetic.git_se.extension.051.v3": {
    "engine": "gitSe051",
    "title": "Container build stages",
    "predictionLabel": "Predict illustrative final image size in MB",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "build strategy",
        "initial": "multi",
        "help": "Choose multi or single; fixture SDK 200 MB, artifact 20 MB, runtime 50 MB."
      }
    ]
  },
  "kinetic.git_se.extension.052.v3": {
    "engine": "gitSe052",
    "title": "Runtime configuration injection",
    "predictionLabel": "Predict not baked or exposed in image",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "configuration source",
        "initial": "runtime",
        "help": "Choose runtime or baked for a deployment-specific secret."
      }
    ]
  },
  "kinetic.git_se.extension.053.v3": {
    "engine": "gitSe053",
    "title": "Two parallel environments switch",
    "predictionLabel": "Predict blue or green",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "new environment check",
        "initial": "pass",
        "help": "Choose pass or fail; blue active, green candidate, compatible shared data assumed."
      }
    ]
  },
  "kinetic.git_se.extension.054.v3": {
    "engine": "gitSe054",
    "title": "Gradual traffic exposure",
    "predictionLabel": "Predict new-version request count",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "traffic percentage",
        "initial": "5",
        "help": "Enter initial traffic percent 0–100 against 1000 requests (modeled exact allocation)."
      }
    ]
  },
  "kinetic.git_se.extension.055.v3": {
    "engine": "gitSe055",
    "title": "Replace instances progressively",
    "predictionLabel": "Predict minimum healthy instances",
    "resultLabel": "Observed model result",
    "fields": [
      {
        "key": "state",
        "label": "batch size",
        "initial": "2",
        "help": "Enter batch size 1–10 among 10 healthy instances; assume no surge and batch offline."
      }
    ]
  }
};
