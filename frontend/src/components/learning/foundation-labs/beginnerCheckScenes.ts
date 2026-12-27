/** Input-only scenes. Never include the assessment answer or reveal a future state. */
export type CheckScene={label:string;code:string;cells:[string,string][];prompt:string;questionId:string};
export const beginnerCheckScenes:Readonly<Record<string,CheckScene>>={
  "kinetic.beginner.state.01.v1": {
    "label": "Read the code",
    "code": "points = 12\nbonus = 4\ntotal = points + bonus",
    "cells": [
      [
        "points",
        "12"
      ],
      [
        "bonus",
        "4"
      ],
      [
        "total",
        "?"
      ]
    ],
    "prompt": "points = 12; bonus = 4; total = points + bonus. Which token is a literal?",
    "questionId": "kinetic.beginner.state.01.v1.check"
  },
  "kinetic.beginner.state.02.v1": {
    "label": "Two integer counters",
    "code": "red = 6\nblue = 6\nred = red + 3",
    "cells": [
      [
        "red",
        "6"
      ],
      [
        "blue",
        "6"
      ]
    ],
    "prompt": "red = 6; blue = 6; red = red + 3. What is blue?",
    "questionId": "kinetic.beginner.state.02.v1.check"
  },
  "kinetic.beginner.state.03.v1": {
    "label": "Copy between two named slots",
    "code": "p ← 3\nq ← 11\nq ← p",
    "cells": [
      [
        "p",
        "3"
      ],
      [
        "q",
        "11"
      ]
    ],
    "prompt": "p ← 3; q ← 11; q ← p. What are p and q?",
    "questionId": "kinetic.beginner.state.03.v1.check"
  },
  "kinetic.beginner.state.04.v1": {
    "label": "Balance before two updates",
    "code": "balance = 10\nbalance = balance + 5\nbalance = balance - 4",
    "cells": [
      [
        "balance",
        "10"
      ],
      [
        "deposit",
        "+5"
      ],
      [
        "withdrawal",
        "−4"
      ]
    ],
    "prompt": "balance = 10; balance = balance + 5; balance = balance - 4. What is the final balance?",
    "questionId": "kinetic.beginner.state.04.v1.check"
  },
  "kinetic.beginner.state.05.v1": {
    "label": "Read the latest values",
    "code": "x=3\ny=x+4\nx=y-2\ny=x+y",
    "cells": [
      [
        "x",
        "3"
      ],
      [
        "y",
        "?"
      ]
    ],
    "prompt": "x=3; y=x+4; x=y-2; y=x+y. What is y?",
    "questionId": "kinetic.beginner.state.05.v1.check"
  },
  "kinetic.beginner.state.06.v1": {
    "label": "Two original values",
    "code": "a=12\nb=4\ntemp=b\nb=a\na=temp",
    "cells": [
      [
        "a",
        "12"
      ],
      [
        "b",
        "4"
      ],
      [
        "temp",
        "empty"
      ]
    ],
    "prompt": "a=12; b=4; temp=b; b=a; a=temp. What are a,b?",
    "questionId": "kinetic.beginner.state.06.v1.check"
  },
  "kinetic.beginner.branching.01.v1": {
    "label": "Withdrawal gate",
    "code": "if balance >= 60:\n    balance = balance - 60",
    "cells": [
      [
        "balance",
        "45"
      ],
      [
        "requested",
        "60"
      ],
      [
        "result",
        "?"
      ]
    ],
    "prompt": "balance=45; if balance>=60: balance=balance-60. What balance is reported?",
    "questionId": "kinetic.beginner.branching.01.v1.check"
  },
  "kinetic.beginner.branching.02.v1": {
    "label": "Two possible paths",
    "code": "if temperature >= 30:\n    fan = 'on'\nelse:\n    fan = 'off'",
    "cells": [
      [
        "temperature",
        "29"
      ],
      [
        "threshold",
        "30"
      ],
      [
        "fan",
        "?"
      ]
    ],
    "prompt": "If temperature >= 30 set fan=on, else set fan=off. Temperature is 29. What is fan?",
    "questionId": "kinetic.beginner.branching.02.v1.check"
  },
  "kinetic.beginner.loops.01.v1": {
    "label": "Orders waiting",
    "code": "for order in orders:\n    print_receipt(order)",
    "cells": [
      [
        "orders",
        "empty"
      ],
      [
        "receipts",
        "?"
      ]
    ],
    "prompt": "A receipt loop runs once per order. There are zero orders. How many receipts print?",
    "questionId": "kinetic.beginner.loops.01.v1.check"
  },
  "kinetic.beginner.loops.03.v1": {
    "label": "Index range",
    "code": "for i in range(3):\n    print(i)",
    "cells": [
      [
        "start",
        "0"
      ],
      [
        "exclusive end",
        "3"
      ],
      [
        "printed",
        "?"
      ]
    ],
    "prompt": "Python: for i in range(3): print(i). Which sequence prints?",
    "questionId": "kinetic.beginner.loops.03.v1.check"
  },
  "kinetic.beginner.loops.04.v1": {
    "label": "While condition",
    "code": "x=18\nwhile x>4:\n    x=x//2",
    "cells": [
      [
        "x",
        "18"
      ],
      [
        "limit",
        "4"
      ],
      [
        "final x",
        "?"
      ]
    ],
    "prompt": "x=18; while x>4: x=x//2. What is the final x?",
    "questionId": "kinetic.beginner.loops.04.v1.check"
  },
  "kinetic.beginner.loops.05.v1": {
    "label": "Check before entering",
    "code": "x=2\nwhile x>3:\n    x=x-1",
    "cells": [
      [
        "x",
        "2"
      ],
      [
        "threshold",
        "3"
      ],
      [
        "final x",
        "?"
      ]
    ],
    "prompt": "x=2; while x>3: x=x-1. What is x after the loop?",
    "questionId": "kinetic.beginner.loops.05.v1.check"
  },
  "kinetic.beginner.loops.12.v1": {
    "label": "Read in order",
    "code": "for x in [2,5,8]:\n    if x==5: break\n    print(x)",
    "cells": [
      [
        "[0]",
        "2"
      ],
      [
        "[1]",
        "5"
      ],
      [
        "[2]",
        "8"
      ]
    ],
    "prompt": "Read [2,5,8]. Stop before printing when x==5. What prints?",
    "questionId": "kinetic.beginner.loops.12.v1.check"
  },
  "kinetic.beginner.loops.13.v1": {
    "label": "Read in order",
    "code": "for x in [2,3,4,5]:\n    if x%2==0: continue\n    print(x)",
    "cells": [
      [
        "[0]",
        "2"
      ],
      [
        "[1]",
        "3"
      ],
      [
        "[2]",
        "4"
      ],
      [
        "[3]",
        "5"
      ]
    ],
    "prompt": "Read [2,3,4,5]. Skip even values with continue; print other values. What prints?",
    "questionId": "kinetic.beginner.loops.13.v1.check"
  },
  "kinetic.beginner.loops.14.v1": {
    "label": "Count matching values",
    "code": "count=0\nfor x in [4,6,1,8,9]:\n    if x>4: count+=1",
    "cells": [
      [
        "[0]",
        "4"
      ],
      [
        "[1]",
        "6"
      ],
      [
        "[2]",
        "1"
      ],
      [
        "[3]",
        "8"
      ],
      [
        "[4]",
        "9"
      ],
      [
        "count",
        "0"
      ]
    ],
    "prompt": "Count values above 4 in [4,6,1,8,9]. What is count?",
    "questionId": "kinetic.beginner.loops.14.v1.check"
  },
  "kinetic.beginner.loops.15.v1": {
    "label": "Start a running sum",
    "code": "total=0\nfor x in [5,-2,4]:\n    total+=x",
    "cells": [
      [
        "[0]",
        "5"
      ],
      [
        "[1]",
        "−2"
      ],
      [
        "[2]",
        "4"
      ],
      [
        "total",
        "0"
      ]
    ],
    "prompt": "total=0; add 5, then -2, then 4. What is total?",
    "questionId": "kinetic.beginner.loops.15.v1.check"
  },
  "kinetic.beginner.loops.16.v1": {
    "label": "Compare negative values",
    "code": "best=a[0]\nfor x in a[1:]:\n    if x>best: best=x",
    "cells": [
      [
        "[0]",
        "−7"
      ],
      [
        "[1]",
        "−4"
      ],
      [
        "[2]",
        "−9"
      ],
      [
        "best",
        "?"
      ]
    ],
    "prompt": "Find the maximum of [-7,-4,-9]. What is best?",
    "questionId": "kinetic.beginner.loops.16.v1.check"
  },
  "kinetic.beginner.loops.17.v1": {
    "label": "Read a stream",
    "code": "for x in readings:\n    if x==-1: break\n    total+=x",
    "cells": [
      [
        "[0]",
        "0"
      ],
      [
        "[1]",
        "4"
      ],
      [
        "[2]",
        "−1"
      ],
      [
        "[3]",
        "8"
      ]
    ],
    "prompt": "Read [0,4,-1,8], stop at -1, sum valid readings. What is the sum?",
    "questionId": "kinetic.beginner.loops.17.v1.check"
  },
  "kinetic.beginner.loops.21.v1": {
    "label": "Array and loop boundary",
    "code": "for i in range(4):\n    visit(a[i])",
    "cells": [
      [
        "length",
        "5"
      ],
      [
        "range end",
        "4"
      ],
      [
        "missed",
        "?"
      ]
    ],
    "prompt": "A list has 5 items. A loop uses range(4). How many items are missed?",
    "questionId": "kinetic.beginner.loops.21.v1.check"
  },
  "kinetic.beginner.loops.22.v1": {
    "label": "Initial trace row",
    "code": "total=0\nfor i from 2 through 4:\n    total=total+i",
    "cells": [
      [
        "i",
        "not started"
      ],
      [
        "total",
        "0"
      ],
      [
        "last index",
        "4"
      ]
    ],
    "prompt": "total=0; for i from 2 through 4 inclusive: total=total+i. What is total?",
    "questionId": "kinetic.beginner.loops.22.v1.check"
  }
};
export function checkSceneFor(slug:string,question:{step_id?:string;prompt?:string;question?:string;title?:string}){const scene=Object.prototype.hasOwnProperty.call(beginnerCheckScenes,slug)?beginnerCheckScenes[slug]:undefined;return scene&&question.step_id===scene.questionId&&(question.prompt??question.question??question.title)===scene.prompt?scene:undefined;}
