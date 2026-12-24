# Protocol and runtime repair verification

Select only paths affected by the reported finding and its actual root cause. For each case use the [verification method](verification-method.md): record original and candidate/applied revision, guard, allowed and forbidden effect, expected and observed behavior, evidence kind and remaining gaps. Exercise real components in an authorized disposable environment where the claim depends on their behavior. Missing integration evidence does not itself demonstrate a failed fix.

## GraphQL

For an authorization repair, compare the originally affected resolver with alternate direct, nested, node, mutation or subscription paths actually present. Test a permitted actor and an unauthorized actor against the same object/field. When the defect concerns a shared DataLoader/cache, warm as one principal and observe another principal's result through the actual cache lifetime. For query-work defects, compare an allowed operation with a bounded over-budget operation and observe resolver/backend work; a rejected HTTP request is not evidence of per-resolver isolation.

## WebSocket

For upgrade or authorization repairs, test the applicable allowed and denied origins, identity, message operation and subscription resource independently. When the defect spans revocation, establish the connection and subscription first, then revoke or log out and observe messages/effects after the declared effective boundary. Check expiry and reconnect only if relevant to the defect. A forged Origin demonstrates server handling, not browser behavior; a closed socket alone does not establish absence of prior effects.

## HTTP intermediaries

Reconstruct the reported frontend-to-backend chain, protocol translation, normalization and connection reuse. For a framing or routing defect, send an ordinary control and the distinct ambiguous case through the repaired disposable chain; inspect forwarded request boundaries, backend operations and any subsequent request. Check direct backend reachability if it formed the bypass. Identify simulated or omitted CDN/proxy hops; handler-only observations cannot support a fixed verdict for the full chain.

## JavaScript/TypeScript object mutation

Exercise the original untrusted object/path through the repaired merge or setter in a fresh process. Inspect the actual target, any shared prototype and the security-sensitive consumer, then test a legitimate nested update. Include alternate setters or merge paths only where they can reach the same affected consumer. Merely rejecting one spelling or observing an exception before the sink does not close a different reachable path.

## SAML and WebAuthn

For SAML, pair an allowed flow with the original signature/content mismatch or applicable wrong issuer, audience, recipient, transaction and replay case. Observe that the identity used to create the session came from the exact validated assertion. Distinguish supported IdP-initiated flows from flows with a request to correlate.

For WebAuthn, run the legitimate ceremony and the reported wrong/replayed challenge, origin, RP ID, credential/account or user-verification case through the actual relying-party verifier where available. A stubbed verifier can show application wiring, not validate authenticator or library behavior. Preserve a bounded verdict if the required provider, browser or authenticator evidence is unavailable.

## gRPC and streaming

Test the affected unary/stream method using permitted and denied caller/resource pairs; where resource selection changes per message, check the relevant message paths. For cancellation/retry fixes, interrupt at the actual independently committed effect and inspect recipient state before and after retry, alongside an allowed new operation. Capture whether the interceptor, actual transport and downstream effect ran or were substituted. An RPC cancellation or successful response alone does not establish rollback or deduplication.

## References

Use the current target library/profile documentation alongside [OWASP GraphQL Security](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html), [OWASP WebSocket Security](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html), [OWASP HTTP Request Smuggling Prevention](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Request_Smuggling_Prevention_Cheat_Sheet.html), [OWASP Prototype Pollution Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html), [OWASP SAML Security](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html), [W3C WebAuthn Level 2](https://www.w3.org/TR/webauthn-2/), [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) and [gRPC deadlines](https://grpc.io/docs/guides/deadlines/). Reviewed 2026-12-24.
