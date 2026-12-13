# Security checks

Read on every launch check. The facts below were read on 14 December 2026. No scanner, reviewer or skill was run to produce them: every coverage verdict comes from reading prompts, rule lists and documentation, and noise levels on a real product are unknown.

## Who owns what

| Job | Owner | How the launch check uses it |
|---|---|---|
| Deep security audit | the pinned `security-audit` skill from this marketplace (Cloudflare) | Run it once per release. At the pin it names or covers all 24 items below at class level. Its dependency check sends public package names and versions to OSV; it asks first |
| Security review of the branch's changes | the built-in `/security-review` | Run it when the release branch has changes not yet on the default branch. It reviews only what the change adds |
| Deterministic checks | the product's verify command and the scanners below | Run only what the product repo already has configured. A scanner that is missing is a line for the owner |
| Settings outside the repository | the owner | The owner checklist below |

The ASVS column cites OWASP ASVS 5.0.0 (May 2025, [release tag](https://github.com/OWASP/ASVS/blob/v5.0.0_release/5.0/en/0x01-Frontispiece.md)), main requirement and level. Level 2 is the level to point at: Level 1 alone leaves out 17 of the 24. A CWE marked "(mapping)" was chosen by the research, not stated by the source.

The "Today" column is whether today's factory catches the item. **Now**: `/security-review` names the class, but it runs in the full lane only when a risk path changed. **Weakly**: only under its general headings for authentication or authorization bypass. **Audit only**: `/security-review` excludes or down-ranks the class, and the `security-audit` skill names it. **Not covered**: the deciding control sits outside the repository.

## The 24 attack items

| # | Item: the real weakness | CWE | ASVS 5.0.0 | How it is caught | Today |
|---|---|---|---|---|---|
| 1 | HTTP/2 Rapid Reset: streams opened and cancelled at once ([CVE-2023-44487](https://www.cve.org/CVERecord?id=CVE-2023-44487)) | 400 | 15.2.1 (L1) | The platform and patching; dependency audit for library copies | Audit only; the edge's patch level not covered |
| 2 | "52-char username": bcrypt reads only 72 bytes, so a hash over joined fields ignores the password ([Okta](https://trust.okta.com/security-advisories/okta-ad-ldap-delegated-authentication-username/)) | 222 (mapping) | 6.2.8 (L1) | Reviewer question, and a test: two inputs that differ after byte 72 must not match | Weakly |
| 3 | SAML bypass: the signature checked on one element, identity read from another ([CVE-2024-45409](https://www.cve.org/CVERecord?id=CVE-2024-45409)) | 347, 436 | 6.8.2 (L2) | Dependency audit; reviewer question: is identity read from the verified element | Weakly |
| 4 | nOAuth: accounts matched on a changeable, unverified email claim ([Descope](https://www.descope.com/blog/post/noauth)) | 290 (mapping) | 10.5.2 (L2) | Reviewer question, and a test: a new subject with a known email must not open the existing account | Weakly |
| 5 | GraphQL aliases: hundreds of copies of one operation in one request ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)) | 307, 799 | 4.3.1 (L2) | Framework setting: limits on aliases, depth and cost, attempt counters per operation. Reviewer question | Audit only |
| 6 | 2FA code replay: a code accepted twice, not tied to the user, or with unlimited tries ([RFC 6238](https://www.rfc-editor.org/rfc/rfc6238)) | 294, 837 | 6.5.1 (L2) | A test: the same code fails the second time, fails for another user, and wrong tries lock | Weakly |
| 7 | ReDoS: a regular expression with exponential backtracking | 1333 | 1.3.12 (L3) | Lint: eslint-plugin-regexp `no-super-linear-backtracking`, `no-super-linear-move`; eslint-plugin-security `detect-unsafe-regex` | Audit only |
| 8 | JWT algorithm confusion: the token's header picks how it is checked ([RFC 8725](https://www.rfc-editor.org/rfc/rfc8725)) | 347, 327 | 9.1.2 (L1) | Reviewer question: algorithms fixed on the server, key source configured. Dependency audit | Now |
| 9 | Request smuggling: two hops disagree where a request ends ([PortSwigger](https://portswigger.net/research/http1-must-die)) | 444 | 4.2.1 (L2) | Platform setting (HTTP/2 to the origin) and a penetration test | Not covered |
| 10 | Cache poisoning: a shared cache stores a response shaped by an unkeyed input ([PortSwigger](https://portswigger.net/research/practical-web-cache-poisoning)) | 349 (mapping), 524 | None names it; nearest 4.1.3 (L2) | Framework patching, platform cache rules, reviewer question on headers used in responses | Audit only; platform cache rules not covered |
| 11 | Spoofed IP header: the client address taken from a header the client sets ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For)) | 348, 290 | 4.1.3 (L2) | Framework setting naming the trusted hops. Reviewer question | Weakly |
| 12 | A PostgreSQL view runs with its owner's rights and bypasses row level security ([Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)) | 863 | 8.2.2 (L1) | Supabase lint `0010_security_definer_view` | Weakly |
| 13 | Tokens, codes or ids from a predictable generator such as `Math.random` | 338 | 11.5.1 (L2) | Ruff `S311` (Python). No JavaScript rule found in the free rule sets. Reviewer question | Now |
| 14 | Timing attack: a secret compared with an early-exit comparison | 208 | 11.2.4 (L3) | Lint: eslint-plugin-security `detect-possible-timing-attacks` | Audit only |
| 15 | Padding oracle: CBC without an integrity check, and the server reveals padding errors | 649, 203 (mapping) | 11.3.2 (L1) | Ruff `S304`, `S305`. Reviewer question: is any hand-made encryption authenticated | Now, in part |
| 16 | Prototype pollution: `__proto__` keys written to the shared prototype (JavaScript only) | 1321 | 15.3.6 (L2) | Dependency audit, since the cited cases are library flaws | Audit only |
| 17 | Template injection: input becomes template source ([PortSwigger](https://portswigger.net/research/server-side-template-injection)) | 1336 | 1.3.7 (L2) | Ruff `S701`, `S702`. Reviewer question | Now |
| 18 | XXE: an XML parser resolves external entities | 611 | 1.5.1 (L1) | Ruff `S313` to `S319`; restrictive parser settings | Now |
| 19 | WebSocket hijack: the handshake trusts cookies and does not check the origin ([OWASP](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)) | 1385 | 4.4.2 (L2) | Reviewer question, and a test: a handshake from a foreign origin is refused | Weakly |
| 20 | Unicode identifiers: names compared in different forms at sign-up, sign-in and reset ([Spotify, 2013](https://engineering.atspotify.com/2013/06/creative-usernames)) | 289, 180 (mapping) | None direct; nearest 1.1.1 (L2) | Reviewer question, and a property test: the canonical form is stable when applied twice | Weakly |
| A | API key in the front end, in source or through a public environment prefix ([Vite](https://vite.dev/guide/env-and-mode)) | 798 | 13.3.1 (L2) | Secret scanner on the repository and on the build output. Reviewer question on public prefixes | Now for a key in the diff; through a prefix, audit only |
| B | No row level security on a table the browser can reach | 862 | 8.2.2 (L1), 8.3.1 (L1) | Supabase lint `0013_rls_disabled_in_public` | Weakly |
| C | No rate limit on an SMS endpoint: SMS pumping ([Twilio](https://www.twilio.com/docs/verify/preventing-toll-fraud)) | 799 | 2.4.1 (L2) | Provider settings and app limits per number, user and address. Reviewer question | Audit only; provider settings not covered |
| D | No spending limit on cloud or LLM APIs: denial of wallet ([OWASP LLM10:2025](https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/)) | 770 | 2.4.1 (L2) | Provider setting (a hard monthly limit) and a per-user quota in code. Owner checklist | Audit only; provider settings not covered |

Items 1, 9 and 10 belong to the platform on managed hosting. A penetration test is warranted for them only when the owner runs their own proxy chain or cache. Items 3 and 15 matter only when the product does its own SAML or its own encryption.

## Owner checklist

No tool that reads a repository can see these. Each unconfirmed line goes under "for the owner to decide".

1. Every metered API has a hard monthly limit set at the provider. For the Claude API that is the organization and workspace spend limit in the Console. A cloud budget that only sends alerts is not a cap.
2. The SMS provider has geographic permissions, its fraud guard and a service rate limit switched on.
3. The database lint has been run against the production database, not only the local database.
4. A CDN or managed edge sits in front, and no private response is cacheable.
5. Every key that ships to the browser is a publishable key, restricted where the provider allows it.

A paid route reachable without sign-in is the strongest single signal for item D. A burst to a code-sending or AI endpoint that returns 429 is a passing test, run only against the owner's own local or staging copy.

## Scanners for a solo developer with private repositories

Release and licence facts were read on 14 December 2026. The launch check runs one only when the product repo already has it configured, and names the missing ones for the owner.

| Job | Tool | Licence and limits |
|---|---|---|
| Secrets | [Betterleaks](https://github.com/betterleaks/betterleaks), v1.10.1; [gitleaks](https://github.com/gitleaks/gitleaks) v8.30.1 as fallback | MIT, free. gitleaks now gets security patches only. gitleaks-action needs a licence key for organizations. Scan the build output too: a key from an untracked `.env` reaches only the bundle. The folder-scan command is not verified |
| Dependencies | [osv-scanner](https://github.com/google/osv-scanner) v2.7.1, `osv-scanner scan -r .`; Dependabot alerts and security updates | Apache-2.0, free. Exit codes and what is sent to OSV.dev are not documented on the usage page |
| Workflows | [zizmor](https://github.com/zizmorcore/zizmor) v1.33.1 | MIT, free, runs offline without a token |
| Code rules | Ruff `S` family; [eslint-plugin-regexp](https://github.com/ota-meshi/eslint-plugin-regexp) v3.3.3; [eslint-plugin-security](https://github.com/eslint-community/eslint-plugin-security) v4.2.1 | Free, inside linters the product already runs. Leave `detect-object-injection` off until its noise is known |
| Database | Supabase CLI v3.6.0: `supabase issues` with `--fail-on warning`, or `supabase db advisors --type security --fail-on error` on an older CLI | MIT. `supabase db advisors` is planned for deprecation. The type filter for `supabase issues` is not verified |

Not for private repositories: CodeQL, whose CLI terms exclude code that is not open source without a paid GitHub Advanced Security licence, and GitHub's own secret scanning, which needs the paid Secret Protection product on a Team or Enterprise plan. Semgrep's community rules may be run for internal use but not redistributed, and pulling them sends metrics unless `--metrics off` is set.

## What stays out, and why

- The 24 items as a checklist in an instruction file, the intake skill or any prompt loaded on every turn. ASVS already holds the list, with numbers, and this file loads only when the launch check runs.
- A custom security reviewer agent. The toolbox's bar for one is a defect class that all three reviewers miss, recorded twice.
- An edited copy of the `/security-review` prompt. Its exclusions (denial of service, rate limits, ReDoS, theoretical timing attacks) are deliberate, so the missing limits are caught by lint, settings and the owner checklist instead.
- Vendored Semgrep rules, which the rules licence forbids, and a second secret scanner beside the first.
- Checks aimed at Rapid Reset or request smuggling in app code, and dynamic scanning in CI.
