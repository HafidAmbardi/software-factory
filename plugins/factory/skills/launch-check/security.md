# Security checks

Read on every launch check. The facts below were read on 14 December 2026, in rule lists, source code and documentation. No scanner was run to produce them, so how many false alarms each gives on a real product is unknown.

## Who owns what

| Job | Owner | How the launch check uses it |
|---|---|---|
| Deep security audit | the pinned `security-audit` skill from this marketplace (Cloudflare) | Run it once per launch. At the pin it names or covers all 24 items below at class level. Its dependency check sends public package names and versions to OSV; it asks first |
| Security review of the branch's changes | the built-in `/security-review` | Run it when the release branch has changes not yet on the default branch. It reviews only what the change adds, and leaves out denial of service, rate limits, slow regular expressions and theoretical timing attacks |
| Deterministic checks | the product's verify command and the scanners below | Run only what the product repo already has configured |
| Settings outside the repository | the owner | The owner checklist below |

## The 24 attack items

Answer every question in the last column by reading the code, whether or not a tool is there. Yes is a `pass` and no is a `fail`, each with the file and line that shows it. The tools named beside a question only shorten the reading: each sees a part of its item, so a clean result is never a `pass` by itself. Where a test is named and a local copy runs, run the test too.

An item that the product has no code for passes, with the search that shows so. On managed hosting items 1 and 9 and the cache rules of item 10 belong to the host and are `not run`.

The ASVS column cites OWASP ASVS 5.0.0 (May 2025, [release tag](https://github.com/OWASP/ASVS/blob/v5.0.0_release/5.0/en/0x01-Frontispiece.md)), main requirement and level. Level 2 is the level to point at: Level 1 alone leaves out 17 of the 24. A CWE marked "(mapping)" was chosen by the research, not stated by the source.

| # | Item: the real weakness | CWE | ASVS 5.0.0 | The question to answer in the code |
|---|---|---|---|---|
| 1 | HTTP/2 Rapid Reset: streams opened and cancelled at once ([CVE-2023-44487](https://www.cve.org/CVERecord?id=CVE-2023-44487)), or the server made to cancel them ([CVE-2025-8671](https://www.cve.org/CVERecord?id=CVE-2025-8671)) | 400 | 15.2.1 (L1) | Is the product's own server or proxy patched against both? Dependency audit for library copies |
| 2 | "52-char username": bcrypt reads only 72 bytes, so a hash over joined fields ignores the password ([Okta](https://trust.okta.com/security-advisories/okta-ad-ldap-delegated-authentication-username/)) | 222 (mapping) | 6.2.8 (L1) | Does the hash see the whole password, with no other field joined to it? Test: two inputs that differ after byte 72 do not match |
| 3 | SAML bypass: the signature checked on one element, identity read from another ([CVE-2024-45409](https://www.cve.org/CVERecord?id=CVE-2024-45409)) | 347, 436 | 6.8.2 (L2) | Is identity read only from the verified element? Dependency audit for the library |
| 4 | nOAuth: accounts matched on a changeable, unverified email claim ([Descope](https://www.descope.com/blog/post/noauth)) | 290 (mapping) | 10.5.2 (L2) | Is an account matched by the provider's user id, not by email? Test: a new id with a known email does not open the existing account |
| 5 | GraphQL aliases: hundreds of copies of one operation in one request ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)) | 307, 799 | 4.3.1 (L2) | Are aliases, depth and cost limited, and attempts counted per operation? |
| 6 | 2FA code replay: a code accepted twice, not tied to the user, or with unlimited tries ([RFC 6238](https://www.rfc-editor.org/rfc/rfc6238)) | 294, 837 | 6.5.1 (L2) | Is a sign-in code used up by its first use, tied to its user and blocked after a few wrong tries? Test: also sent twice at the same moment, it works once |
| 7 | ReDoS: a regular expression with exponential backtracking | 1333 | 1.3.12 (L3) | Does every expression that reads outside input have a length limit or an engine that cannot backtrack? The lint eslint-plugin-regexp finds [only very simple cases](https://github.com/ota-meshi/eslint-plugin-regexp/blob/v3.3.3/docs/rules/no-super-linear-backtracking.md#limitations); Ruff has no such rule |
| 8 | JWT algorithm confusion: the token's header picks how it is checked ([RFC 8725](https://www.rfc-editor.org/rfc/rfc8725)) | 347, 327 | 9.1.2 (L1) | Are algorithm and key fixed on the server, not taken from the token? |
| 9 | Request smuggling: two hops disagree where a request ends ([PortSwigger](https://portswigger.net/research/http1-must-die)) | 444 | 4.2.1 (L2) | Does the product's own proxy speak HTTP/2 to the origin? |
| 10 | Cache poisoning: a shared cache stores a response shaped by an unkeyed input ([PortSwigger](https://portswigger.net/research/practical-web-cache-poisoning)) | 349 (mapping), 524 | None names it; nearest 4.1.3 (L2) | Is every header that shapes a response part of the cache key, or the response not cached? |
| 11 | Spoofed IP header: the client address taken from a header the client sets ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For)) | 348, 290 | 4.1.3 (L2) | Is the client address read only from a header that a known proxy sets? |
| 12 | A PostgreSQL view runs with its owner's rights and bypasses row level security ([Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)) | 863 | 8.2.2 (L1) | Does every view the browser can reach have `security_invoker`, and does every `security definer` function check the caller itself? Test as in B. The lint `0010_security_definer_view` sees views only |
| 13 | Tokens, codes or ids from a predictable generator such as `Math.random` | 338 | 11.5.1 (L2) | Does every token, code and id that guards something come from a cryptographic generator? `Math.random` to shuffle a list is fine. Ruff `S311` for Python; search for `Math.random` in JavaScript |
| 14 | Timing attack: a secret compared with an early-exit comparison | 208 | 11.2.4 (L3) | Is every secret, token, signature and hash compared in constant time? The lint eslint-plugin-security sees only [an `if` on a variable with one of eight names](https://github.com/eslint-community/eslint-plugin-security/blob/eslint-plugin-security-v4.2.1/rules/detect-possible-timing-attacks.js) |
| 15 | Padding oracle: CBC without an integrity check, and the server reveals padding errors | 649, 203 (mapping) | 11.3.2 (L1) | Is hand-made encryption authenticated, and does every failed decryption look the same from outside? Ruff `S305` flags [only ECB and recommends CBC](https://github.com/astral-sh/ruff/blob/0.17.7/crates/ruff_linter/src/rules/flake8_bandit/rules/suspicious_function_call.rs#L254) |
| 16 | Prototype pollution: `__proto__` keys written to the shared prototype (JavaScript only) | 1321 | 15.3.6 (L2) | Does the product's own code that merges objects or sets keys from input refuse `__proto__`, `constructor` and `prototype`? The dependency audit covers libraries only |
| 17 | Template injection: input becomes template source ([PortSwigger](https://portswigger.net/research/server-side-template-injection)) | 1336 | 1.3.7 (L2) | Does input reach a template only as a value, never as its source? Ruff `S701` and `S702` check escaping, not this |
| 18 | XXE: an XML parser resolves external entities | 611 | 1.5.1 (L1) | Are external entities off in every parser that reads outside XML? Ruff `S313` to `S319` know only Python's own `xml` modules |
| 19 | WebSocket hijack: the handshake trusts cookies and does not check the origin ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)) | 1385 | 4.4.2 (L2) | Does the handshake check the origin? Test: one from a foreign origin is refused |
| 20 | Unicode identifiers: names compared in different forms at sign-up, sign-in and reset ([Spotify, 2013](https://engineering.atspotify.com/2013/06/creative-usernames)) | 289, 180 (mapping) | None direct; nearest 1.1.1 (L2) | Does one function bring a name to one form everywhere? Test: a second sign-up whose name becomes an existing one is refused, and a reset for one never reaches the other |
| A | API key in the front end, in source or through a public environment prefix ([Vite](https://vite.dev/guide/env-and-mode)) | 798 | 13.3.1 (L2) | Are the source, every public prefix such as `VITE_` and the files of the production build free of secret keys? A publishable key may be there. A secret scanner helps |
| B | No row level security on a table the browser can reach | 862 | 8.2.2 (L1), 8.3.1 (L1) | Does every such table have row level security, with policies on personal rows that name the user? Test: a signed-out caller and a second user get none of the first user's rows or files, through tables, views, functions or storage. The lint `0013_rls_disabled_in_public` helps, but [a policy that lets everyone read](https://github.com/supabase/cli/blob/v3.6.0/apps/cli/src/command-internal/advisors/advisors.lints-sql.ts) passes it |
| C | No rate limit on an SMS endpoint: SMS pumping ([Twilio](https://www.twilio.com/docs/verify/preventing-toll-fraud)) | 799 | 2.4.1 (L2) | Is a limit per number, per user and per address checked before each text is sent? Test: the burst below |
| D | No spending limit on cloud or LLM APIs: denial of wallet ([OWASP LLM10:2025](https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/)) | 770 | 2.4.1 (L2) | Does every route that calls a paid service require sign-in and stop each user at a quota? The provider's own limit: owner checklist |

A penetration test for items 1, 9 and 10 is warranted only when the owner runs their own proxy chain or cache. Items 3 and 15 matter only when the product does its own SAML or its own encryption.

A burst to a code-sending or AI endpoint that returns 429 is a passing test. Run it only on the owner's local or staging copy, with the provider replaced by a stub or in its test mode. With live keys, a missing limit sends real texts and spends real money.

## Owner checklist

No tool that reads a repository can see these. Each unconfirmed line goes under "for the owner to decide".

1. Every metered API has a hard monthly limit set at the provider. For the Claude API that is the [organization and workspace spend limit](https://platform.claude.com/docs/en/api/rate-limits) in the Console. A cloud budget that only sends alerts is not a cap.
2. The SMS provider has geographic permissions, its fraud guard and a service rate limit switched on.
3. The database lint has been run against the production database, not only the local database.
4. A CDN or managed edge sits in front, and no private response is cacheable.
5. Every key that ships to the browser is restricted where the provider allows it.

## Scanners

The setup skill's playbooks name one scanner for each job, with its version, its command and its limits: [Security checks](../setup/playbooks/git-github.md#security-checks) for secrets, dependencies and workflow files, [database.md](../setup/playbooks/database.md) for the database lint, and the lint rules in the stack playbooks. Run one only when the product repo already has it configured. The missing ones go under "for the owner to decide" in one line, with the command each playbook gives.

Two things belong to a launch and not to every change: scan the folder the production build writes, made with the real values, because a key from an untracked `.env` reaches only the bundle; and have the owner run the database lint against the production database.

Not for private repositories: CodeQL, whose [CLI terms](https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md) exclude code that is not open source without a paid GitHub Advanced Security licence, and GitHub's own [secret scanning](https://docs.github.com/en/code-security/getting-started/github-security-features), which needs the paid Secret Protection product on a Team or Enterprise plan. Semgrep's community rules may be run for internal use but [not redistributed](https://semgrep.dev/legal/rules-license/), and pulling them [sends metrics](https://semgrep.dev/docs/metrics) unless `--metrics off` is set.
