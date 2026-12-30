"""NEXUS Wave 01 candidate: HTTP request lifecycle and fault isolation.

Existing registry slug; native LessonPlayer steps; formative only.
All request previews are authored, deterministic teaching scenarios. They are
not network captures, live API calls, diagnostic evidence, or official exams.
No new canonical bank items, grades, or releases are created by this module.
"""
from typing import Any, Dict

LESSON_ID = "cs_http_api_01"
VERSION = "2.0.0"
SKILL_ID = "networking.http_https"
COMPANY_RELEVANCE: list[str] = []  # No new verified company-specific claims.
EST_MINUTES = 18
XP_REWARD = 0

HTTP_API_LESSON: Dict[str, Any] = {
    "id": LESSON_ID,
    "lesson_id": LESSON_ID,
    "slug": "cs_http_api",
    "version": VERSION,
    "module_id": "computer_science:http_api_reasoning",
    "skill_id": SKILL_ID,
    "srs_concept_tag": SKILL_ID,
    "domain": "Computer Science Fundamentals",
    "title": "HTTP and APIs: find the failing layer",
    "description": (
        "Follow an HTTPS request from name resolution to application response. "
        "Use observed facts to distinguish transport, authentication, "
        "authorization and resource errors."
    ),
    "difficulty": "beginner",
    "duration_min": EST_MINUTES,
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "mode": "formative",
    "teaching_mode": "interactive_lab",
    "trust_status": "UNVERIFIED",
    "publication_status": "UNPUBLISHED",
    "review_state": "candidate_unpublished",
    "company_relevance": COMPANY_RELEVANCE,
    "prerequisites": [],
    "concepts": ["DNS", "TCP", "TLS", "HTTP", "authentication", "authorization", "resource lookup"],
    "learning_objectives": [
        "Order a fresh HTTPS connection over TCP with no cached connection or address.",
        "Identify the earliest failed phase using stated observations.",
        "Distinguish no HTTP response from a received HTTP error response.",
        "Choose a safe next debugging action without inventing a root cause.",
    ],
    "steps": [
        {
            "step_id": "cs_http_api_01:v2:feel",
            "step_number": 1,
            "step_type": "explain",
            "title": "Feel · the same error screen, different causes",
            "content": (
                "A placement portal says that it cannot load your application. "
                "Was the address unresolved, the connection broken, the certificate "
                "untrusted, or the application unable to serve your request? "
                "Changing the URL, retrying or signing in are not interchangeable fixes. "
                "In a technical interview or real debugging task, explain what was "
                "actually observed before naming a cause. Every trace in this lesson "
                "is an authored teaching scenario, not a live network capture."
            ),
            "tip": "A missing response is not an HTTP status code. A received status is not a complete diagnosis.",
        },
        {
            "step_id": "cs_http_api_01:v2:discover",
            "step_number": 2,
            "step_type": "explain",
            "title": "Discover · follow one request",
            "content": (
                "For this model, assume a fresh direct HTTPS connection using HTTP/1.1 "
                "over TCP, with no cached DNS result, existing connection, proxy or redirect. "
                "DNS resolves a hostname to an address; TCP establishes a reliable byte "
                "stream; TLS authenticates the server and protects the exchange; HTTP "
                "carries an application request and response. HTTP/3 instead uses QUIC "
                "and connection reuse or caching can change the real sequence."
            ),
            "request_preview": (
                "1  DNS       portal.example → address resolved\n"
                "2  TCP       connection established\n"
                "3  TLS       certificate validated, secure channel ready\n"
                "4  HTTP      GET /applications/42\n"
                "5  HTTP      200 OK\n"
                "6  UI        parse response and present application"
            ),
            "tip": "Read the numbered phases as text; no color or animation is needed.",
        },
        {
            "step_id": "cs_http_api_01:v2:predict_dns",
            "step_number": 3,
            "step_type": "api_scenario",
            "title": "Predict · what can you actually conclude?",
            "request_preview": (
                "Scenario: fresh direct HTTPS, no cached DNS result\n"
                "DNS       name lookup failed\n"
                "TCP       not attempted\n"
                "TLS       not attempted\n"
                "HTTP      no request sent; no response"
            ),
            "prompt": "Which observation is justified by this trace?",
            "options": [
                "The application returned 404.",
                "Name resolution failed before an HTTP request was sent.",
                "The server rejected the login.",
                "The server returned a malformed JSON response.",
            ],
            "correct_index": 1,
            "explanation": (
                "No HTTP request occurred. Investigate name resolution first; "
                "the trace does not establish whether the application itself is healthy."
            ),
            "hints": [
                "Find the first phase that did not complete.",
                "An HTTP status requires an HTTP response.",
                "The trace explicitly says no request was sent.",
            ],
        },
        {
            "step_id": "cs_http_api_01:v2:build_order",
            "step_number": 4,
            "step_type": "order_steps",
            "title": "Build · reconstruct a fresh connection",
            "content": "Use the up/down controls to reorder these phases; keyboard users can tab to each move control.",
            "prompt": (
                "For the stated fresh HTTPS-over-TCP model, arrange the phases "
                "from resolving the name to receiving the HTTP response."
            ),
            "options": [
                "Receive the HTTP response",
                "Establish the TCP connection",
                "Resolve the hostname",
                "Send the HTTP request",
                "Validate TLS and establish the secure channel",
            ],
            "correct_order": [2, 1, 4, 3, 0],
            "explanation": "DNS → TCP → TLS → HTTP request → HTTP response.",
            "hints": [
                "You need a destination address before connecting in this model.",
                "A TCP connection comes before TLS for this HTTPS-over-TCP example.",
                "A response follows a request.",
            ],
        },
        {
            "step_id": "cs_http_api_01:v2:break_tls",
            "step_number": 5,
            "step_type": "api_scenario",
            "title": "Break · a connection exists but it is not trusted",
            "request_preview": (
                "DNS       resolved\n"
                "TCP       connected\n"
                "TLS       certificate hostname mismatch; client aborts\n"
                "HTTP      not sent"
            ),
            "prompt": "What should a developer investigate first?",
            "options": [
                "Change the HTTP method to POST.",
                "Treat the error as a 500 response.",
                "Check the URL hostname and certificate configuration without bypassing validation.",
                "Assume the user does not have permission.",
            ],
            "correct_index": 2,
            "explanation": (
                "TCP succeeded but TLS identity validation failed. The safe next "
                "investigation is the hostname and certificate settings, not disabling "
                "certificate verification. No HTTP status is available."
            ),
            "hints": [
                "A transport connection does not establish server identity.",
                "Locate the phase explicitly reported as aborted.",
            ],
        },
        {
            "step_id": "cs_http_api_01:v2:repair_contrast",
            "step_number": 6,
            "step_type": "explain",
            "title": "Repair model · split the evidence",
            "content": (
                "Competing explanations for a failed page load: (A) no HTTP response "
                "was received, versus (B) the application received a request and "
                "returned an error. A timeout alone does not distinguish them or "
                "prove the server did not process a request. Inspect the recorded "
                "phase and whether a response was received. If no trace is available, "
                "mark the cause unknown rather than asserting a DNS or server fault. "
                "Within an HTTP response, 401 means valid authentication credentials "
                "are missing; 403 means the server understood the request but refuses "
                "it; 404 means the origin did not find a current representation or "
                "is unwilling to disclose one. These are response semantics, not "
                "proof of an internal implementation."
            ),
            "request_preview": (
                "Trace A: TLS validation failed; HTTP not sent.\n"
                "Trace B: TLS succeeded; HTTP response 401 received.\n"
                "Trace C: TLS succeeded; client saw a timeout; server processing unknown."
            ),
            "tip": (
                "For a known application contract, distinguish credential rejection "
                "from permission rejection using verified application observations."
            ),
        },
        {
            "step_id": "cs_http_api_01:v2:probe_auth",
            "step_number": 7,
            "step_type": "api_scenario",
            "title": "Probe · authentication or resource lookup?",
            "content": (
                "This is a formative contrast, not an automatic misconception diagnosis. "
                "The toy API explicitly distinguishes credential rejection, permission "
                "refusal and missing resources."
            ),
            "request_preview": (
                "GET /api/applications/42\n"
                "DNS/TCP/TLS       succeeded\n"
                "Authentication    valid\n"
                "Authorization     allowed\n"
                "Resource lookup   not found"
            ),
            "prompt": "Under this toy API's explicit contract, what response is appropriate?",
            "options": ["401 Unauthorized", "403 Forbidden", "201 Created", "404 Not Found"],
            "correct_index": 3,
            "explanation": (
                "Authentication and authorization succeeded. A missing specific "
                "resource maps to 404 under the stated contract."
            ),
            "hints": [
                "Which checks have already succeeded?",
                "A request for a specific resource is different from an empty collection.",
            ],
        },
        {
            "step_id": "cs_http_api_01:v2:transfer",
            "step_number": 8,
            "step_type": "api_scenario",
            "title": "Transfer · don't duplicate a submission",
            "request_preview": (
                "POST /api/applications\n"
                "TLS        established\n"
                "HTTP       request sent\n"
                "Client     timeout before receiving response\n"
                "Server     processing outcome unavailable\n"
                "API contract: no documented idempotency guarantee"
            ),
            "prompt": "What is the safest next debugging action under these assumptions?",
            "options": [
                "Retry repeatedly because a timeout proves nothing was saved.",
                "Check application status or a correlation record before retrying a potentially duplicating operation.",
                "Treat the timeout as a 404 and change the resource URL.",
                "Disable TLS certificate checks.",
            ],
            "correct_index": 1,
            "explanation": (
                "The server might have completed the action before the response was "
                "lost. Check the outcome first. If the application documents an "
                "idempotency mechanism, follow that contract for retries."
            ),
            "hints": [
                "No response is not proof that no state change took place.",
                "A repeated POST may create duplicate effects under this contract.",
            ],
        },
        {
            "step_id": "cs_http_api_01:v2:return",
            "step_number": 9,
            "step_type": "explain",
            "title": "Return · a practical fault-isolation checklist",
            "content": (
                "From memory, list the phases of a fresh HTTPS-over-TCP connection. "
                "For a failing request, identify the last confirmed successful phase, "
                "the first observed failure, whether an HTTP response was received, "
                "and the next safe observation. Say what remains unknown. "
                "GET is intended for safe retrieval; PUT requests creation or replacement "
                "of the target resource representation and has idempotent semantics; "
                "POST requests resource-specific processing and is not inherently "
                "idempotent. JSON is one possible representation, not required by HTTP. "
                "Use the lesson check to practice recall. Its result is formative; "
                "a separate reviewed, reserved independent question must be available "
                "before the system can record independent evidence."
            ),
        },
    ],
    # Existing LessonPlayer's formative-check endpoint grades these separately
    # from independent assessment. None is an official bank entry.
    "assessment": {
        "mastery_threshold": 0.75,  # Legacy field name; formative pass threshold only.
        "duration_sec": 0,
        "questions": [
            {
                "step_id": "cs_http_api_01:v2:check_response",
                "prompt": (
                    "A fresh HTTPS request completes TLS and receives a 503 response. "
                    "Which conclusion follows from the observations?"
                ),
                "options": [
                    "The client received an HTTP response reporting service unavailability.",
                    "DNS necessarily failed.",
                    "TLS necessarily failed.",
                    "The root cause is definitely a wrong password.",
                ],
                "correct_index": 0,
                "explanation": "503 is an HTTP service-unavailability response; the underlying cause still needs evidence.",
            },
            {
                "step_id": "cs_http_api_01:v2:check_unknown",
                "prompt": (
                    "A dashboard reports only 'network error', with no phase trace "
                    "or response details. What is established?"
                ),
                "options": [
                    "The server certainly returned 500.",
                    "The cause is not established; gather phase and response observations.",
                    "The server necessarily rejected credentials.",
                    "DNS is definitely the failing phase.",
                ],
                "correct_index": 1,
                "explanation": "The summary alone does not distinguish possible causes.",
            },
            {
                "step_id": "cs_http_api_01:v2:check_methods",
                "prompt": "Which statement about HTTP method semantics is correct?",
                "options": [
                    "Every POST creates a new resource.",
                    "Every HTTP request and response must use JSON.",
                    "GET is intended for safe retrieval; POST is not inherently idempotent.",
                    "A timeout proves that a POST had no effect.",
                ],
                "correct_index": 2,
                "explanation": "Method semantics matter; do not infer a write's outcome from a missing response.",
            },
            {
                "step_id": "cs_http_api_01:v2:check_auth",
                "prompt": (
                    "A toy API logs valid credentials and an explicit permission "
                    "refusal. Its contract uses 401 for invalid credentials and "
                    "403 for authorization refusal. Which status matches?"
                ),
                "options": ["201", "401", "404", "403"],
                "correct_index": 3,
                "explanation": "The known contract maps the explicit permission refusal to 403.",
            },
        ],
    },
    "practice_questions": [],
    "srs_cards": [],
    "source_provenance": {
        "source": "original formative teaching scenarios; reconciled baseline lesson",
        "source_urls": [
            "https://developer.mozilla.org/en-US/docs/Web/HTTP",
            "https://www.rfc-editor.org/rfc/rfc9110",
            "https://www.rfc-editor.org/rfc/rfc8446",
        ],
        "note": (
            "General protocol semantics and pattern-relevant engineering skills; "
            "no employer question-bank or release claim. Human/source review pending."
        ),
    },
}
