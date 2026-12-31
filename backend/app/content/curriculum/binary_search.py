"""
Unpublished candidate: Binary Search
==================================

Service-company DSA foundation. Formative candidate; independent and live-runtime gates remain open:

- Stable lesson ID, version, canonical skill ID
- Company relevance classification
- Learning objectives, prerequisites
- Concept explanation, worked example
- Interactive practice, misconception-specific feedback
- Assessment, transfer task, deterministic answer key
- Source/provenance metadata, review state, accessibility metadata
- Estimated time, spaced-repetition metadata

Provenance: Pattern-relevant for service-company technical aptitude (TCS, Infosys,
Wipro, Cognizant, Capgemini, Accenture). Not a claim about any private employer
question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "dsa_binary_search_01"
VERSION = "1.1.0"
SKILL_ID = "dsa.binary_search"
COMPANY_RELEVANCE = ["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"]
EST_MINUTES = 18
XP_REWARD = 0

BINARY_SEARCH_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "skill_id": SKILL_ID,
    "domain": "dsa",
    "language": "python",
    "teaching_mode": "interactive_lab",
    "trust_status": "UNVERIFIED",
    "publication_status": "UNPUBLISHED",
    "module_id": "data_structures:binary_search",
    "title": "Binary Search",
    "description": "Master binary search - the classic O(log n) search algorithm for sorted arrays.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["binary_search", "pattern_repetition", "array_traversal"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Explain how binary search works and why it's O(log n).",
        "Implement binary search iteratively.",
        "Identify when binary search can be applied (sorted data only).",
        "Trace binary search execution step by step.",
        "Distinguish closed exact search from half-open lower and upper bounds.",
    ],
    "prerequisites": ["coding.loops", "dsa.arrays"],
    "concept_explanation": {
        "title": "Binary Search",
        "text": (
            "Binary search finds a target value in a sorted array by repeatedly dividing "
            "the search interval in half. Start with the middle element: if it matches the "
            "target, return its index. If the target is present, at least one matching index is in the closed interval [low, high]. If the target is smaller, search the left half; "
            "if larger, search the right half. Exclude the checked midpoint to shrink the interval; an empty interval proves absence. Sorted nondecreasing data is required; duplicates are valid. For a one-off unsorted lookup, use a linear scan rather than discarding candidates on an invalid assumption."
        ),
        "key_formula": "Closed interval: mid = low + floor((high - low) / 2); if a[mid] < target, low = mid + 1; if a[mid] > target, high = mid - 1.",
    },
    "worked_example": {
        "title": "Binary search for 7 in [1, 3, 5, 7, 9, 11]",
        "problem": "Find index of 7 in [1, 3, 5, 7, 9, 11] using binary search.",
        "steps": [
            "low=0, high=5, mid=2. arr[2]=5. 5 < 7, so search right half: low=3.",
            "low=3, high=5, mid=4. arr[4]=9. 9 > 7, so search left half: high=3.",
            "low=3, high=3, mid=3. arr[3]=7. Found! Return index 3.",
        ],
        "expected_output": 3,
        "explanation": (
            "Closed-interval exact search: indices 0..5 contain [1, 3, 5, 7, 9, 11].\n"
            "low=0, high=5, mid=2, value=5: discard indices 0..2.\n"
            "low=3, high=5, mid=4, value=9: discard indices 4..5.\n"
            "low=3, high=3, mid=3, value=7: return 3.\n"
            "Model selection: on unsorted [1,9,3], searching for 3 compares 9 at index 1 and wrongly discards index 2. A linear scan finds index 2; sortedness, not uniqueness, justifies elimination. "
            "If the target is absent a closed interval terminates when low > high. On [5] with target 7, low=high=mid=0; setting low=mid never makes progress. Repair by setting low=mid+1; the interval is then empty.\n"
            "Boundary contrast: for first occurrence use lower bound with half-open [l,r), initially [0,n). "
            "Every index below l is smaller than the target; every index at or above r is at least the target. "
            "When a[m] < target move l=m+1; otherwise r=m (not m-1). At l==r, check l<n and equality before indexing. "
            "Upper bound instead moves past values <= target; upper-lower counts duplicates. "
            "Exact lookup may return any match; first occurrence needs the leftmost one. O(log n) time, O(1) extra space on random-access arrays. "
            "Compare the two public examples below, then trace the original first-occurrence transfer [1,2,2,2,3] for target 2 on paper. "
            "Return rule: select a valid invariant first and prove termination by strictly shrinking the candidate interval."
        ),
        # Public teaching examples reused from kinetic.dsa.pattern.binary-search.03.v3.
        'teaching_cases': [{'code': 'a=[1,2,2,2,6]\n'
                  'n=len(a)\n'
                  'l,r=0,n\n'
                  'while l<r:\n'
                  '    m=l+(r-l)//2\n'
                  '    if a[m]<2:l=m+1\n'
                  '    else:r=m\n'
                  'print(l if l<n and a[l]==2 else -1)\n',
          'illustrative_output': '1\n',
          'label': 'Repeated',
          'reasoning': 'First 2 is at index 1.'},
         {'code': 'a=[1,2,2,6]\n'
                  'n=len(a)\n'
                  'l,r=0,n\n'
                  'while l<r:\n'
                  '    m=l+(r-l)//2\n'
                  '    if a[m]<3:l=m+1\n'
                  '    else:r=m\n'
                  'print(l if l<n and a[l]==3 else -1)\n',
          'illustrative_output': '-1\n',
          'label': 'Missing',
          'reasoning': 'Lower bound is 6, not 3.'}],
        'language_lenses': {'c': {'compile_standard': 'c17',
               'complexity': 'O(log n) comparisons on valid sorted input, O(1) auxiliary scalar state.',
               'library': 'C17: explicit signed indices and midpoint l+(r-l)/2; bsearch for ordinary '
                          'exact-key lookup.',
               'overview': 'C17: explicit signed indices and midpoint l+(r-l)/2; bsearch for ordinary '
                           'exact-key lookup. The example uses the half-open lower-bound invariant, not '
                           'the closed exact-search invariant.',
               'pitfall': 'Never dereference n or an absent -1 index. Check equality only after narrowing; '
                          'a lower bound may be n.',
               'teaching_cases': [{'code': '#include <stdio.h>\n'
                                           '#include <stdlib.h>\n'
                                           '#include <string.h>\n'
                                           '#include <limits.h>\n'
                                           '\n'
                                           'int main(void){int a[5]={1,2,2,2,6};int n=5;\n'
                                           'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<2)l=m+1;else '
                                           'r=m;}printf("%lld\\n",(long long)(l<n&&a[l]==2?l:-1));\n'
                                           'return 0;}\n',
                                   'illustrative_output': '1\n',
                                   'label': 'Repeated',
                                   'reasoning': 'First 2 is at index 1.'},
                                  {'code': '#include <stdio.h>\n'
                                           '#include <stdlib.h>\n'
                                           '#include <string.h>\n'
                                           '#include <limits.h>\n'
                                           '\n'
                                           'int main(void){int a[4]={1,2,2,6};int n=4;\n'
                                           'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<3)l=m+1;else '
                                           'r=m;}printf("%lld\\n",(long long)(l<n&&a[l]==3?l:-1));\n'
                                           'return 0;}\n',
                                   'illustrative_output': '-1\n',
                                   'label': 'Missing',
                                   'reasoning': 'Lower bound is 6, not 3.'}]},
         'cpp': {'compile_standard': 'c++17',
                 'complexity': 'O(log n) comparisons on valid sorted input, O(1) auxiliary scalar state.',
                 'library': 'C++17: vector and lower_bound/upper_bound from algorithm; trace explicit '
                            'boundaries first.',
                 'overview': 'C++17: vector and lower_bound/upper_bound from algorithm; trace explicit '
                             'boundaries first. The example uses the half-open lower-bound invariant, not '
                             'the closed exact-search invariant.',
                 'pitfall': 'Check an iterator against end before dereference. Check equality only after '
                            'narrowing; a lower bound may be n.',
                 'teaching_cases': [{'code': '#include <iostream>\n'
                                             '#include <vector>\n'
                                             '#include <algorithm>\n'
                                             '#include <cstdlib>\n'
                                             '#include <climits>\n'
                                             '#include <queue>\n'
                                             '#include <stack>\n'
                                             '#include <deque>\n'
                                             '#include <unordered_map>\n'
                                             '#include <unordered_set>\n'
                                             '#include <map>\n'
                                             '#include <set>\n'
                                             '#include <functional>\n'
                                             '\n'
                                             'int main(){std::vector<int> a={1,2,2,2,6};int '
                                             'n=(int)a.size();\n'
                                             'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<2)l=m+1;else '
                                             'r=m;}std::cout<<(l<n&&a[l]==2?l:-1)<<"\\n";\n'
                                             '}\n',
                                     'illustrative_output': '1\n',
                                     'label': 'Repeated',
                                     'reasoning': 'First 2 is at index 1.'},
                                    {'code': '#include <iostream>\n'
                                             '#include <vector>\n'
                                             '#include <algorithm>\n'
                                             '#include <cstdlib>\n'
                                             '#include <climits>\n'
                                             '#include <queue>\n'
                                             '#include <stack>\n'
                                             '#include <deque>\n'
                                             '#include <unordered_map>\n'
                                             '#include <unordered_set>\n'
                                             '#include <map>\n'
                                             '#include <set>\n'
                                             '#include <functional>\n'
                                             '\n'
                                             'int main(){std::vector<int> a={1,2,2,6};int '
                                             'n=(int)a.size();\n'
                                             'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<3)l=m+1;else '
                                             'r=m;}std::cout<<(l<n&&a[l]==3?l:-1)<<"\\n";\n'
                                             '}\n',
                                     'illustrative_output': '-1\n',
                                     'label': 'Missing',
                                     'reasoning': 'Lower bound is 6, not 3.'}]},
         'java': {'compile_standard': 'java17',
                  'complexity': 'O(log n) comparisons on valid sorted input, O(1) auxiliary scalar state.',
                  'library': 'Java17: int[], Arrays.binarySearch for exact lookup; explicit bounds for '
                             'first/last position.',
                  'overview': 'Java17: int[], Arrays.binarySearch for exact lookup; explicit bounds for '
                              'first/last position. The example uses the half-open lower-bound invariant, '
                              'not the closed exact-search invariant.',
                  'pitfall': 'Arrays.binarySearch is not guaranteed to return first duplicate. Check '
                             'equality only after narrowing; a lower bound may be n.',
                  'teaching_cases': [{'code': 'import java.util.*;\n'
                                              'public class Main{\n'
                                              'public static void main(String[] args){int[] '
                                              'a={1,2,2,2,6};int n=a.length;\n'
                                              'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<2)l=m+1;else '
                                              'r=m;}System.out.println(l<n&&a[l]==2?l:-1);\n'
                                              '}}\n',
                                      'illustrative_output': '1\n',
                                      'label': 'Repeated',
                                      'reasoning': 'First 2 is at index 1.'},
                                     {'code': 'import java.util.*;\n'
                                              'public class Main{\n'
                                              'public static void main(String[] args){int[] '
                                              'a={1,2,2,6};int n=a.length;\n'
                                              'int l=0,r=n;while(l<r){int m=l+(r-l)/2;if(a[m]<3)l=m+1;else '
                                              'r=m;}System.out.println(l<n&&a[l]==3?l:-1);\n'
                                              '}}\n',
                                      'illustrative_output': '-1\n',
                                      'label': 'Missing',
                                      'reasoning': 'Lower bound is 6, not 3.'}]},
         'python': {'compile_standard': 'python3',
                    'complexity': 'O(log n) comparisons on valid sorted input, O(1) auxiliary scalar '
                                  'state.',
                    'library': 'Python: list and bisect_left/bisect_right; use // for integral midpoint.',
                    'overview': 'Python: list and bisect_left/bisect_right; use // for integral midpoint. '
                                'The example uses the half-open lower-bound invariant, not the closed '
                                'exact-search invariant.',
                    'pitfall': 'bisect returns insertion position, not proof of equality. Check equality '
                               'only after narrowing; a lower bound may be n.',
                    'teaching_cases': [{'code': 'a=[1,2,2,2,6]\n'
                                                'n=len(a)\n'
                                                'l,r=0,n\n'
                                                'while l<r:\n'
                                                '    m=l+(r-l)//2\n'
                                                '    if a[m]<2:l=m+1\n'
                                                '    else:r=m\n'
                                                'print(l if l<n and a[l]==2 else -1)\n',
                                        'illustrative_output': '1\n',
                                        'label': 'Repeated',
                                        'reasoning': 'First 2 is at index 1.'},
                                       {'code': 'a=[1,2,2,6]\n'
                                                'n=len(a)\n'
                                                'l,r=0,n\n'
                                                'while l<r:\n'
                                                '    m=l+(r-l)//2\n'
                                                '    if a[m]<3:l=m+1\n'
                                                '    else:r=m\n'
                                                'print(l if l<n and a[l]==3 else -1)\n',
                                        'illustrative_output': '-1\n',
                                        'label': 'Missing',
                                        'reasoning': 'Lower bound is 6, not 3.'}]}},
    },
    "interactive_practice": [
        {
            "id": "bs_practice_1",
            "type": "mcq",
            "question": "What is the time complexity of binary search?",
            "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
            "correct_index": 1,
            "explanation": "Binary search halves the search space each iteration, giving O(log n) time complexity.",
            "hints": ["Track how many candidates remain after each nonmatching comparison.", "Compare repeated halving to scanning every element."],
        },
        {
            "id": "bs_practice_2",
            "type": "mcq",
            "question": "Which condition must be true for binary search to work?",
            "options": ["Array must be sorted", "Array must be unsorted", "Array must contain unique elements", "Array must have even length"],
            "correct_index": 0,
            "explanation": "Binary search only works on sorted arrays because it relies on comparing values to eliminate half the search space.",
            "hints": ["Can one midpoint comparison rule out a whole side without ordering?", "Consider whether equal elements violate nondecreasing order."],
        },
    ],
    "misconception_feedback": {
        "unsorted_array": {
            "title": "Common mistake: Binary search on unsorted array",
            "text": "Binary search only works on sorted data. Applying it to unsorted arrays gives incorrect results because the comparison-based elimination logic no longer works.",
        },
        "off_by_one": {
            "title": "Common mistake: Off-by-one in binary search bounds",
            "text": "When target < arr[mid], set high = mid - 1. When target > arr[mid], set low = mid + 1. Off-by-one errors cause infinite loops.",
        },
    },
    "assessment": {
        "questions": [
            {
                "id": "bs_assess_1",
                "type": "mcq",
                "question": "In binary search for target 7 in [1, 3, 5, 7, 9], what is the first mid index?",
                "options": ["0", "1", "2", "3"],
                "correct_index": 2,
                "explanation": "mid = (0 + 4) / 2 = 2. arr[2] = 5.",
            },
            {
                "id": "bs_assess_2",
                "type": "mcq",
                "question": "If target < arr[mid], which half should be searched next?",
                "options": ["Right half", "Left half", "Both halves", "Neither half"],
                "correct_index": 1,
                "explanation": "If target < arr[mid], the target (if present) must be in the left half.",
            },
        ],
    },
    "transfer_task": {
        "title": "Real-world: Find first occurrence",
        "problem": (
            "Given a sorted array with duplicates, find the first occurrence of a target value. "
            "For example, in [1, 2, 2, 2, 3], find the first index of 2 (answer: 1)."
        ),
        "steps": [
            "Use binary search but don't stop when you find the target.",
            "When arr[mid] == target, record mid as candidate and search left (high = mid - 1) to find earlier occurrences.",
            "Return leftmost occurrence found.",
        ],
        "code": "int left = 0, right = n - 1, result = -1;\nwhile (left <= right) {\n  int mid = left + (right - left) / 2;\n  if (arr[mid] == target) { result = mid; right = mid - 1; }\n  else if (arr[mid] < target) left = mid + 1;\n  else right = mid - 1;\n}\nreturn result;",
    },
    "deterministic_answer_key": {
        "bs_practice_1": 1,
        "bs_practice_2": 0,
        "bs_assess_1": 2,
        "bs_assess_2": 1,
        "transfer_task": "int left = 0, right = n - 1, result = -1;\nwhile (left <= right) {\n  int mid = left + (right - left) / 2;\n  if (arr[mid] == target) { result = mid; right = mid - 1; }\n  else if (arr[mid] < target) left = mid + 1;\n  else right = mid - 1;\n}\nreturn result;",
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "teaching_case_source": "kinetic.dsa.pattern.binary-search.03.v3 at 42949716036075058cdd0f8dd462b92b86c61ba2 (unpublished; no official keys reused)",
        "source_urls": [
            "https://en.wikipedia.org/wiki/Binary_search_algorithm",
            "https://www.geeksforgeeks.org/binary-search/",
        ],
        "note": (
            "This preparation path targets commonly reported patterns and role expectations. "
            "It is not a claim about a private employer question bank."
        ),
    },
    "review_state": "unverified",
    "accessibility_metadata": {
        "color_blind_safe": True,
        "screen_reader_friendly": True,
        "font_scale_support": True,
    },
    "spaced_repetition_metadata": {
        "initial_interval_days": 1,
        "ease_factor": 2.5,
        "retention_target": 0.85,
    },
}
