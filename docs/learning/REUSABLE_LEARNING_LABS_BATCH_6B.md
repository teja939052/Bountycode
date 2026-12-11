# Reusable learning labs — Batch 6B

24 new exact locked lesson bindings: OS 12 (allocation/fragmentation 6, replacement policies 3, scheduling metrics 3); networking 12 (TCP 5, IPv4/CIDR 4, forwarding 3). The existing FoundationDemo renderer, preview-only policy and formative-only behavior remain unchanged. Batch 6 cumulative: 48 of 350 planned new bindings. Models are scoped illustrations, not full OS or TCP implementations. The routing model fixes the 192.0.2.0/24 domain and encodes prefix lengths relative to that domain, with an explicit default sentinel.

Verified slug and planning identities against the locked curriculum and intake; checked existing registry binding collisions. Added Vitest tests for bounded inputs, exact bindings, replacement policies, route selection, TCP sequence/window math, subnet boundaries and fragmentation. Tests, TypeScript checks and browser verification not executed in this connector session. No release or mastery changes.
