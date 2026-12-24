# Protocol and runtime implementation guide

Use the matching section only when the requested change reaches that interface or operation. These are selection and implementation aids for existing conditions, not new condition IDs or a complete protocol standard. Select each listed condition only when its own applicability holds; trace other affected flows using the [requirements index](requirements-index.md). Use the actual framework and protocol documentation for version-dependent behavior. Report static evidence, executed positive/negative observations and remaining integration gaps independently.

## GraphQL

Select SD-AUTHZ-001.C01–C04 for operation, object, tenant or field policy as applicable; SD-API-001.C04 for resource work and C06 for response caching. Apply authorization at each actual resolver/data access boundary, including node, nested, mutation and subscription paths. Scope loader/cache state and keys to the authorized context. Bound applicable query work, nesting, aliases and batch operations according to the actual schema and workload.

Verify the permitted principal and a different principal through each distinct path, including mutation fields. Observe resolver/backend work for a representative accepted request and a rejected over-budget request. Inspect cache construction and actual reuse across principals; introspection or a request-count limit alone does not establish the other properties. See S1.

## WebSocket

Select SD-AUTHN-001.C01, SD-AUTHZ-001.C01–C02/C05, SD-SESSION-001.C04 and SD-API-001.C04 where applicable. For browser cookie sessions enforce the intended Origin boundary during upgrade. Authenticate before protected actions, authorize each message/subscription against its actor and resource, and define what expiry, logout or revocation does to existing connections. Bound messages, concurrent connections and work as required by the deployment; protect credentials in transport and logs.

Exercise permitted and denied origins/principals, permitted and forbidden messages, and an existing subscription across a policy transition. Inspect delivery and durable effects after the declared effective boundary. Keep native-client absent-Origin policy explicit and distinguish actual browser observations from forged-header tests. See S2.

## HTTP intermediaries

Select SD-STACK-001.C03, SD-API-001.C01/C03 and SD-INPUT-001.C05 as applicable. Map request framing, path/host normalization, forwarding and authorization through the real chain. Configure the actual components to reject ambiguous inputs and constrain backend reachability according to the deployment; match each setting to the installed version. Do not assume a handler-only fix establishes upstream parsing behavior.

In a disposable representative chain, send ordinary and ambiguous requests and observe forwarding, backend effects and subsequent requests on reused connections. Preserve legitimate requests. State which actual CDN/proxy components and protocol translations were unavailable; do not present the local chain as the deployed one. See S3.

## JavaScript/TypeScript object mutation

Select SD-INPUT-001.C01/C05, SD-AUTHZ-001.C04 and SD-STACK-001.C02 as their scope applies. Trace untrusted property paths into the actual parser, merge/setter and later consumer. Use a maintained supported mechanism that keeps attacker-supplied keys from changing unintended prototypes or inherited security decisions; validate the effective object shape and allowed fields. Consider the semantics of the actual library and object representation.

In an isolated process, exercise dangerous nested property paths and valid configuration input. Inspect both the intended object and any shared prototype, then observe the protected consumer; do not equate a filtered string or an isolated merge with whole-application proof. See S4.

## SAML and WebAuthn

Select SD-AUTHN-001.C01–C02 and SD-SESSION-001.C03/C04 when applicable. These profiles refine identity checks; existing OAuth-specific SD-PROTOCOL-001.C01–C03 do not become SAML or WebAuthn requirements. Record the actual SAML profile or WebAuthn specification/library and use its maintained verifier rather than implementing protocol or cryptographic verification from scratch.

For SAML, bind the authenticated identity to the exact validated signed content and enforce issuer, destination, audience, time, correlation and replay policy appropriate to the chosen flow. Distinguish SP-initiated from supported IdP-initiated flows. For WebAuthn, validate ceremony challenge, origin, RP ID, credential/account association, signature and presence/verification policy using the deployed library. Exercise an allowed flow plus distinct wrong binding, replay and signature/content cases as applicable. A fake verifier only proves wiring. See S5 and S6.

## gRPC and streaming

Select SD-AUTHZ-001.C01–C03, SD-API-001.C04, SD-BUSINESS-001.C03 and SD-INPUT-001.C01 where applicable. Enforce method and resource policy on unary and streaming operations using the verified caller context; do not trust identity asserted only by client metadata. Bound message and stream work. Define cancellation, retry and independently committed effects for the actual operation; use the recipient's supported deduplication/reconciliation mechanism when needed.

Test permitted and denied calls, a stream whose messages target different resources where supported, and a retry after an observed commit and interrupted response. Inspect the durable recipient effect as well as RPC status. Cancellation is not proof of rollback. Record whether evidence exercised actual transport, interceptors and downstream services or only mocks. See S7 and S8.

## Sources

Verified 2026-12-24; controls and case selection above apply the cited guidance to this baseline. Match version-specific claims to the deployed product.

- **S1:** [OWASP GraphQL Security](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html).
- **S2:** [OWASP WebSocket Security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html).
- **S3:** [OWASP HTTP Request Smuggling Prevention](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Request_Smuggling_Prevention_Cheat_Sheet.html).
- **S4:** [OWASP Prototype Pollution Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html).
- **S5:** [OWASP SAML Security](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html).
- **S6:** [W3C WebAuthn Level 2](https://www.w3.org/TR/webauthn-2/), relying-party registration and assertion verification; later features require the selected profile.
- **S7:** [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/), metadata, streams and cancellation.
- **S8:** [gRPC deadlines](https://grpc.io/docs/guides/deadlines/), deadline and work handling.
