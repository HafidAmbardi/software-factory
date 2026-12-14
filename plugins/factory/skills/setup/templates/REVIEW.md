<!-- Read by /code-review from the default branch of origin, Claude Code 2.1.333 or later: https://code.claude.com/docs/en/code-review-customize -->
# Review instructions

When a change touches sign-in, sessions, tokens, access rules, encryption, a template or regular expression that meets user input, a database policy, view or function, a WebSocket or GraphQL endpoint, or a call that costs money, check it against OWASP ASVS 5.0 Level 2 and name the chapter. Ask for a test where one can prove the point.

- A user who signs in through a provider is identified by the provider's fixed subject, never by an email claim (V10).
- A password reaches the hash whole and unchanged. A one-time code works once, for one user, with a limit on tries (V6).
- The client address and host come from a configured proxy, never from a header the client can set (V4).
- A WebSocket handshake checks the origin. A GraphQL endpoint limits aliases, depth and cost per operation (V4).
- Names and emails are compared in one canonical form at sign-up, sign-in and reset (V1).
- A linter finds only the simple cases of these: a secret or signature compared with `==` instead of in constant time, encryption that does not notice a changed message (CBC without a MAC), a regular expression that crafted input can make very slow, and user input used as the template itself (V1, V11).
- Anything that sends a paid message or calls a paid API has a cap per user and in total (V2).
- A request that charges money, sends a message or creates a record takes effect once when it arrives twice, through an idempotency key that the server stores.
- Every table the client can reach has row level security. A view or function it can reach runs with the caller's rights or checks the caller itself. A test proves that neither a signed-out caller nor another user reads a user's rows (V8).
