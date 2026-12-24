# Protocol and runtime review

Load only sections matching an observed interface, dependency or deployment path. These prompts refine the existing review conditions; they are not a complete protocol conformance audit. Pin the actual runtime, libraries, protocol profile and configuration. Trace attacker control through the actual guard to the data or effect; a framework name or untested payload alone is not a finding. Use synthetic fixtures and an authorized isolated environment for execution.

## GraphQL

Inventory schema, resolvers, mutations, subscriptions and data-loading/cache lifetimes. Follow the same protected object through direct, nested and node-style access paths where present; inspect field-level access and mutation inputs separately. A request-scoped DataLoader is different from a shared cache: trace its construction, effective key and recipient context. For resource use, inspect the actual limits and work across nested selections, aliases, pagination and any supported operation batching. HTTP request count alone may not bound resolver work.

Compare owner and unauthorized actor against the same object through each distinct resolver; test permitted mutations and forbidden fields. Count executed resolver/backend work for an allowed request and an over-budget request. Introspection availability alone is not proof of unauthorized object access; missing resolver or deployment configuration leaves the relevant path unresolved. See S1.

## WebSocket

Trace upgrade, browser Origin handling, authentication, message dispatch, subscription authorization and data delivery. Examine native clients separately from browser-origin assumptions. For long-lived connections, determine the specified effect of logout, expiry, role changes and resource revocation, including any permitted in-flight work. Inspect limits for messages, connections and application work, and whether credentials reach logs.

Use a real or representative local client/server pair: a permitted browser origin and user can perform an allowed action; an unauthorized origin or actor cannot obtain data or effect under the selected policy. Establish a subscription, change its authorization state, then observe delivery after the declared effective boundary. A forged Origin proves server behavior, not that a real browser sent that header. See S2.

## HTTP intermediaries

Map the effective CDN, load balancer, proxy and backend chain, protocol versions and translations, routing, normalization and connection reuse. Look for different interpretations of request framing, message headers, path or host; inspect whether backend access bypasses a boundary enforced only upstream. Record the actual reachability and configuration of each hop.

Use a disposable representative chain to compare ordinary requests and ambiguous framing or normalization cases; observe what each hop forwards and what the backend processes, including a subsequent request where relevant. Avoid probing shared or production infrastructure. A configuration review or isolated application test cannot establish behavior of an unavailable CDN or proxy; retain that gap. See S3.

## JavaScript/TypeScript object mutation

Trace untrusted property names through parsing, recursive merge, path setters and shared state to actual authorization, configuration or other effect. Distinguish own properties from inherited properties and target-specific prototype mutation from changes to shared prototypes. Examine the real merge library and runtime behavior rather than treating a suspicious key as a demonstrated exploit.

Use a fresh isolated process and synthetic objects. Check representative dangerous property paths and benign nested keys, then inspect the relevant target/prototype and the actual consuming decision. Record whether pollution is local or shared and whether a sensitive consumer is reachable. Do not claim code execution without a demonstrated execution path. See S4.

## SAML and WebAuthn

For SAML, identify the deployed profile and trust anchors; follow response parsing, signature validation and the exact assertion consumed for identity. Inspect issuer, audience, recipient, timing, request correlation and replay controls as applicable to that profile, including explicitly supported IdP-initiated flows. Do not assume every flow has an initiating request.

For WebAuthn, identify the relying party, supported specification/library version and ceremony. Trace server-generated challenge, origin and RP ID validation, credential-to-account binding, authenticator data, signature and required user-presence/user-verification policy. Test a legitimate ceremony and independent wrong or replayed challenge, wrong origin/RP ID and incorrect credential/account bindings where relevant. For SAML test signed-content substitution and applicable transaction/replay checks using a local test identity provider. Mocks can establish application plumbing but not real verifier correctness. See S5 and S6.

## gRPC and streaming

Inventory unary and streaming methods, interceptors, direct backend reachability, authenticated principal propagation and authorization at each method/resource. Treat client-supplied metadata as untrusted unless a verified boundary supplies it. Inspect stream messages when resource or authority can change, and the actual size/work budgets.

For cancellation, deadline and retry, record the allowed effect, independent commits and deduplication contract. Test permitted and denied calls, then interrupt after a synthetic durable effect and observe recipient state before retry. A cancelled RPC does not by itself establish rollback. Separate actual gRPC transport observations from stubbed handler tests. See S7 and S8.

## Sources

Verified 2026-12-24. Apply the relevant product/library documentation for the deployed version.

- **S1:** [OWASP GraphQL Security](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html), access control, batching and resource limits.
- **S2:** [OWASP WebSocket Security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html), Origin, session and message authorization.
- **S3:** [OWASP HTTP Request Smuggling Prevention](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Request_Smuggling_Prevention_Cheat_Sheet.html), intermediary parsing and deployment-chain testing.
- **S4:** [OWASP Prototype Pollution Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html), JavaScript object and prototype boundaries.
- **S5:** [OWASP SAML Security](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html), signature, message and profile validation.
- **S6:** [W3C WebAuthn Level 2](https://www.w3.org/TR/webauthn-2/), registration and assertion verification; check the actual deployed profile for later features.
- **S7:** [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/), methods, streams, metadata and cancellation.
- **S8:** [gRPC deadlines](https://grpc.io/docs/guides/deadlines/), client/server deadline behavior and work cancellation.
