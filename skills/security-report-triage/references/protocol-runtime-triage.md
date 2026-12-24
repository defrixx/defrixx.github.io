# Protocol and runtime signal triage

Use the matching section only for supplied signals and available evidence. Pin the report and target revision, retain every raw ordinal and disposition, and apply the [triage method](triage-method.md). A scanner finding is a lead; absent code, configuration, integration evidence or a failed setup can leave applicability unresolved. Follow adjacent paths needed to understand the reported defect without expanding into a new audit.

## GraphQL

Trace the reported resolver, object and field to the actual authorization decision. Compare direct, nested, node, mutation or subscription paths when the signal claims a shared defect. Inspect the actual DataLoader/cache lifetime and key if relevant. For expensive-query signals, relate aliases, nesting, batching or pagination to actual executed work and configured limits. An exposed schema alone does not establish unauthorized access. Compare permitted and denied actors or bounded and over-budget work when local execution is available.

## WebSocket

For a reported Origin, message authorization or session issue, trace the upgrade, identity, actual message/subscription handler and delivery. Determine whether access changes must affect an existing connection and what the target does after that boundary. A missing visible check can be supplied by another component; unavailable integration configuration remains unknown. Use a permitted origin/actor and the reported denial or revocation case where evidence permits.

## HTTP intermediaries

Identify the concrete proxy-to-backend path, effective routing, protocol versions and whether the backend can be reached independently. A source-level pattern or scanner warning cannot by itself prove disagreement between deployed parsers. Compare actual forwarding and backend effects in a representative authorized local chain; mark omitted CDN/proxy hops and deployment settings unknown. Do not infer production behavior from a stubbed or single-component test.

## JavaScript/TypeScript object mutation

Follow attacker-controlled property paths into the actual parser, merge/setter, affected target/prototype and security-sensitive consumer. Distinguish an own property from inherited or shared prototype mutation. A suspicious key or dependency advisory alone is not proof that a protected operation changes. An isolated synthetic check should observe the affected state and consumer alongside a valid update.

## SAML and WebAuthn

For SAML, establish the configured flow and trust source, then follow the exact signature-validated content to the session identity and assess the relevant issuer, recipient, audience, timing, request correlation or replay evidence. IdP-initiated flows have different correlation context. For WebAuthn, trace server challenge, origin/RP ID, credential/account binding and the verifier's result; use the actual library/profile and distinguish a mock from verification evidence. Missing provider, browser or verifier behavior remains a hypothesis when material.

## gRPC and streaming

Trace the reported method and interceptor to verified identity, per-resource authorization and actual stream messages. For cancellation or retry findings, identify commit and recipient boundaries and the selected idempotency contract. A cancelled call does not establish rollback; a reported duplicate needs evidence that the operation can be retried and produces a second effect. Compare intended and forbidden calls and retain transport/downstream substitutions.

## References

Select the deployed version's primary documentation as needed. General starting points, verified 2026-12-24: [OWASP GraphQL](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html), [OWASP WebSocket](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html), [OWASP HTTP Request Smuggling Prevention](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Request_Smuggling_Prevention_Cheat_Sheet.html), [OWASP Prototype Pollution Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html), [OWASP SAML Security](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html), [W3C WebAuthn Level 2](https://www.w3.org/TR/webauthn-2/), [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) and [gRPC deadlines](https://grpc.io/docs/guides/deadlines/).
