# Legal checks

This is not legal advice. Each row says what a source requires and of whom, as read on 14 December 2026. Where an official page refused automated reading, the row names the reproduction or summary that was read. "Not verified" marks a fact seen only in a secondary source.

The last column says where a failure goes: **machine** (checked by machine, pass or fail with evidence), **owner** (for the owner to decide), **lawyer** (needs a lawyer). Check codes such as S1 refer to the running-site checks at the end of this file.

## Does a rule apply

| Rule | Applies to | Source |
|---|---|---|
| GDPR | Any controller in the EU, and one outside it that offers goods or services to, or monitors, people in the EU. No size threshold: it starts with the first EU user | [GDPR Art. 3(2)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679) |
| GDPR records exemption | Fewer than 250 employees, unless processing is not occasional or includes special categories | GDPR Art. 30(5), same link |
| CalOPPA | Any commercial site or online service that collects personal information from California residents. No size threshold. A violation only 30 days after a notice | [§ 22575, FindLaw reproduction](https://codes.findlaw.com/ca/business-and-professions-code/bpc-sect-22575/) (official page blocked) |
| CCPA/CPRA | For-profit businesses in California with one of: gross annual revenue of $26.625 million or more (from 1 January 2025); personal information of 100,000 or more residents or households bought, sold or shared; 50% or more of revenue from selling or sharing. The California AG page (updated 28 August 2026) still says "over $25 million"; the agency's figure is the later one. Generally not nonprofits. A busy site with ad pixels can reach 100,000 through sharing: lawyer | [CPPA FAQ](https://cppa.ca.gov/faq.html), [California AG](https://oag.ca.gov/privacy/ccpa) |
| EU cookie rule | Any site or app used from the EU, personal data or not | [Directive 2002/58/EC Art. 5(3)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02002L0058-20091219) |
| European Accessibility Act | Services such as e-commerce provided to EU consumers after 28 June 2025. Microenterprises providing services (fewer than 10 people and at most EUR 2 million turnover or balance sheet) are exempt | [Directive (EU) 2019/882](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L0882) |
| US ADA | Businesses open to the public. No size exemption and no fixed technical standard | [DOJ guidance, 18 March 2022](https://www.ada.gov/resources/web-guidance/) |
| Digital Services Act, hosting | Every hosting service offered in the EU, micro firms included. Micro and small firms are spared only the platform section and transparency reports | [Regulation (EU) 2022/2065](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2065) |

## Stop signs

Each goes under "needs a lawyer" when found or unknown. The launch check reports the signal and does not settle it.

| Stop sign | Repository signal | Why it stops | Source |
|---|---|---|---|
| Aimed at or likely used by children | Age fields, "kids" wording in store metadata, ad or analytics SDKs in a children's build | US: verifiable parental consent under 13, up to $53,088 per violation, rule amended 2025 (in-force and compliance dates derived from the press release, not read). EU: consent age 16, member states may set 13 to 16. UK: a design code of 15 standards (seen in a search summary only). Both stores have kids rules | [FTC COPPA FAQ](https://www.ftc.gov/business-guidance/resources/complying-coppa-frequently-asked-questions), [GDPR Art. 8](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679) |
| Biometric data | Face or voice libraries, cloud recognition calls, camera or microphone capture that is uploaded | Illinois: written policy, notice and release; $1,000 or $5,000 per violation (reproduction current as of 1 January 2025). EU: prohibited unless an exception such as explicit consent applies | [740 ILCS 14/15, FindLaw](https://codes.findlaw.com/il/chapter-740-civil-liabilities/il-st-sect-740-14-15/), [GDPR Art. 9](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679) |
| Health data | Health data permissions or health fields | Sector rules for health were not researched. Google Play lists health data as a restricted permission group | [Play permissions](https://support.google.com/googleplay/android-developer/answer/9888170) |
| Marketing texts or calls | An offers or marketing checkbox for texts, an SMS provider used for anything but codes and receipts | US: prior express written consent for autodialed marketing; $500 per violation, more if wilful; private lawsuits. The revocation rule is changing: part was delayed to 31 January 2027 by an FCC order of 6 January 2026, and a replacement order effective 25 November 2026 is reported by law firms only (not verified) | [47 U.S.C. § 227](https://www.law.cornell.edu/uscode/text/47/227), [47 CFR 64.1200](https://www.law.cornell.edu/cfr/text/47/64.1200), [FCC DA 26-12](https://docs.fcc.gov/public/attachments/DA-26-12A1.txt) |
| Payments in a regulated field | Lending, banking, insurance or gambling code or wording | Sector rules for finance and gambling were not researched. Apple caps loan apps at 36% a year | [Apple, 13 November 2025](https://developer.apple.com/news/?id=ey6d8onl) |

## Privacy information

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| EU: identity, purposes, legal basis, recipients, transfers, retention, rights and complaint right, given when data is obtained. A direct link visible on each page; for apps, before download and never more than two taps away | [GDPR Art. 12 to 14](https://gdpr-info.eu/art-13-gdpr/) (unofficial reproduction); [WP260](https://ec.europa.eu/newsroom/article29/items/622227/en) | Site: a privacy route answers 200 and is linked from every page and beside every form. Repo: a footer component links it | machine |
| The policy names the same third parties the product uses | Same | Repo: list analytics, ads, error tracking, chat, maps, AI and SMS SDKs from the manifests; site: request log (S1). Compare with the policy | owner |
| Legal bases and transfers abroad; whether US analytics may rely on the EU-US Data Privacy Framework (appeal C-703/25 P pending, per a law-firm report) | Same | None | lawyer |
| California (CalOPPA): policy conspicuously posted, with categories, effective date and the Do Not Track response | [§ 22575, FindLaw](https://codes.findlaw.com/ca/business-and-professions-code/bpc-sect-22575/) | Site: linked from the home page. Repo: the policy has an effective date and a "Do Not Track" line | machine |
| CCPA, if in scope: notice at collection, a "Do Not Sell or Share My Personal Information" link where data is sold or shared, opt-out signals honoured | [CPPA FAQ](https://cppa.ca.gov/faq.html) | Owner: the threshold test. If in scope, site: the link is present and the `Sec-GPC` signal is honoured | owner, then lawyer |
| Requests from people. EU: answer within one month, free. California: confirm in 10 business days, answer in 45 calendar days; an online-only business needs only an email address | [GDPR Art. 12](https://gdpr-info.eu/art-12-gdpr/), [EDPB SME guide](https://www.edpb.europa.eu/sme-data-protection-guide/respect-individuals-rights_en), [CPPA FAQ](https://cppa.ca.gov/faq.html) | Repo: an export path and a delete path exist, or a written procedure does. Owner: a dry run with a test account | machine, owner |
| Collect only what each purpose needs | [GDPR Art. 5(1)(c)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679) | Repo: list every form field and every column that holds personal data. Owner: why each exists | owner |
| AI chat: tell people they talk to an AI, at the first interaction. Applies from 2 August 2026 per law-firm reports (not verified). A company was held liable for its chatbot's wrong answer (Moffatt v. Air Canada, 2024 BCCRT 149, read in secondary summaries only) | [AI Act Art. 50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50) | Site: an AI notice before the first reply. Repo: policy answers come from one canonical policy file; eval cases ask policy questions. Whether wrapping a third-party model makes the owner a "provider": lawyer | machine, lawyer |

## Terms and consumer rules

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| Terms of use: no general law found that requires them. Required by Google Play for user content, Apple for subscriptions, the DSA for hosting, Stripe for promotions | [DSA Art. 14](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2065), [Stripe](https://support.stripe.com/questions/business-website-for-account-activation-faq) | Site: a terms route answers 200 and is linked. Content: lawyer | machine, lawyer |
| EU distance selling: pre-contract information; order button "order with obligation to pay" or equivalent; 14-day withdrawal; for digital content, a consent that ends withdrawal, not pre-ticked, stored with a timestamp; from 19 June 2026 a "withdraw from contract here" function | [Directive 2011/83/EU](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02011L0083-20220528), [Directive (EU) 2023/2673](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023L2673) | Site: button label, withdrawal function, no pre-ticked boxes. Repo: consent stored with a timestamp. Wording: lawyer | machine, lawyer |
| Germany, paid continuing contracts: a "Verträge hier kündigen" button, always available, leading to "jetzt kündigen" | [§ 312k BGB](https://www.gesetze-im-internet.de/bgb/__312k.html) | Site: the button text on every page | machine |
| US recurring charges: clear terms, consent before charging, a simple way to stop. The FTC's 2024 click-to-cancel rule is vacated (court decision seen in law-firm summaries only); the FTC reopened the rulemaking on 11 March 2026 | [15 U.S.C. § 8403](https://www.law.cornell.edu/uscode/text/15/8403), [FTC](https://www.ftc.gov/news-events/news/press-releases/2026/03/ftc-seeks-public-comment-response-advance-notice-proposed-rulemaking-regarding-negative-option) | Owner: cancelling takes no more steps than signing up | owner |
| Stripe account holders (contract, not law): contact details, refund and dispute policy, cancellation policy, return policy for goods, promotion terms, by the time selling starts | [Stripe](https://support.stripe.com/questions/business-website-for-account-activation-faq) | Site: the routes or sections exist | machine |
| Imprint, EU and Germany: name, geographic address, email, register and number, VAT number, easy to find and always available | [§ 5 DDG](https://www.gesetze-im-internet.de/ddg/__5.html), [Directive 2000/31/EC Art. 5](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32000L0031) | Site: an imprint route linked from every page with those fields. A sole trader's address, a provider outside the EU: lawyer | machine, lawyer |
| The EU online dispute platform closed and the duty to link it was repealed from 20 July 2025 (search summary only, not verified) | [Regulation (EU) 2024/3228](https://eur-lex.europa.eu/eli/reg/2024/3228/oj/eng) | Repo: no old links to it | machine |
| Hosting user content, EU: contact points, moderation rules in the terms, an electronic notice mechanism, a statement of reasons | [DSA Art. 11, 12, 14, 16, 17](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2065) | Site: a report control on user content and a contact point. Repo: a statement-of-reasons template. Hosting or platform: lawyer | machine, lawyer |
| No fake reviews, paid sentiment, undisclosed insider reviews or fake follower counts. US from 21 October 2024; EU from 28 May 2022, plus saying whether and how reviews are verified | [FTC rule Q&A](https://www.ftc.gov/business-guidance/resources/consumer-reviews-testimonials-rule-questions-answers), [Directive (EU) 2019/2161](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L2161) | Repo: hard-coded testimonials, star ratings, review markup, follower counts; seed reviews reachable in production. Owner: who, when, permission and any incentive for each | machine, owner |
| Claims and prices. US: proof before the ad runs. EU: a reduced price compares with the lowest price of the last 30 days; generic green claims banned from 27 September 2026 | [FTC advertising FAQ](https://www.ftc.gov/business-guidance/resources/advertising-faqs-guide-small-business), [Directive (EU) 2024/825](https://eur-lex.europa.eu/eli/dir/2024/825/oj/eng) | Repo: search copy for "compliant", "certified", "secure", "guaranteed", "number one", "clinically", "eco-friendly", "carbon neutral". Owner: an evidence note per hit; a price history for each struck-through price | owner |

## Cookies, trackers and remote fonts

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| EU: consent before storing or reading anything non-essential on the device; pre-ticked boxes are not consent; reject on the first layer; withdrawing as easy as giving | [Planet49](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62017CJ0673), [EDPB taskforce report, January 2023](https://www.edpb.europa.eu/system/files/2023-01/edpb_20230118_report_cookie_banner_taskforce_en.pdf) | S1, S2, S3 | machine |
| Germany: only two exceptions, transmission and what is strictly necessary for a service the user asked for. No analytics exception | [§ 25 TDDDG](https://www.gesetze-im-internet.de/ttdsg/__25.html) | S1, S2 | machine |
| France: analytics exempt only under strict conditions (inform, allow objection, one site, truncated address, 13 months); most large offerings do not qualify. UK: statistics and appearance exceptions with notice and objection, from 5 February 2026 per law-firm reports (not verified) | [CNIL sheet 16](https://www.cnil.fr/en/sheet-ndeg16-use-analytics-your-websites-and-applications), [UK Act 2025, Sch. 12](https://www.legislation.gov.uk/ukpga/2025/18/schedule/12) | Owner: which analytics, which countries | lawyer |
| Google ads and measurement, EEA, UK, Switzerland (contract): consent default "denied" before any Google tag. Basic consent mode sends nothing before a choice; advanced mode calls Google before consent by design and so fails S1. AdSense, Ad Manager and AdMob need a Google-certified consent platform (EEA and UK since 16 January 2024, Switzerland since 31 July 2024) | [Consent mode](https://developers.google.com/tag-platform/security/concepts/consent-mode), [AdSense](https://support.google.com/adsense/answer/13554116) | S4. Repo: a certified platform where ad products are used. Whether advanced mode is lawful: lawyer | machine, lawyer |
| Embeds: the site operator is responsible for the transfer its embed causes | [Fashion ID](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62017CJ0040) | Repo: list iframes and third-party scripts. S1: no embed host before a click | machine |
| Remote fonts: a Munich court (20 January 2022, 3 O 17493/20) awarded EUR 100 for passing an IP address to Google Fonts without consent. Persuasive for German visitors, binding on no one else | [LG München I](https://www.gesetze-bayern.de/Content/Document/Y-300-Z-GRURRS-B-2022-N-612) | Repo: search for `fonts.googleapis.com`, `fonts.gstatic.com` and other font or script CDNs. S1 | machine |

Rules in motion: the EU "Digital Omnibus" would move the cookie rule into the GDPR; member states agreed a position on 21 October 2026 (per IAPP), and no final law was found. Recheck the date before relying on this section.

## Accessibility law

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| US: the ADA covers what public businesses offer on the web; WCAG is "helpful guidance". Whether online-only businesses are covered differs between courts (not researched) | [DOJ](https://www.ada.gov/resources/web-guidance/), [Robles v. Domino's](https://cdn.ca9.uscourts.gov/datastore/opinions/2019/01/15/17-55504.pdf) (staff summary) | S5 and a scripted keyboard pass through sign-up, sign-in and checkout. A demand letter: lawyer | machine, lawyer |
| EU: in-scope sites and apps perceivable, operable, understandable and robust; accessibility information published in the terms or an equivalent document | [Directive (EU) 2019/882](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L0882) | Owner: microenterprise status; the information is published. National law: lawyer. EN 301 549 v4.1.1 with WCAG 2.2 reportedly published 2 September 2026 (not verified) | owner, lawyer |
| WCAG 2.2 level AA (edition of 12 December 2024) is the practical reference. New at A or AA: focus not obscured, dragging, target size of 24 by 24 CSS pixels, consistent help, redundant entry, sign-in without a memory test or puzzle | [W3C](https://www.w3.org/TR/WCAG22/) | Owner, after the scan: meaningful alt text, error messages, captions, paste allowed in password fields | owner |

The scan is owned by one tool the product already has: axe-core, pa11y-ci or Lighthouse CI (all active on 14 December 2026). axe-core's own figure is that it finds about 57% of WCAG issues, so the manual pass stays.

## Intellectual property and names

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| Bundled fonts carry the copyright statement, licence notice and licence text. Photo licences have limits: Unsplash images may not be sold without significant modification, and its page says nothing about trademarks, recognisable people or AI training | [OFL FAQ](https://openfontlicense.org/ofl-faq/), [Unsplash licence](https://unsplash.com/license) | Repo: every font and image file has a licence file beside it or an asset-record line (source, licence, date); AI-generated images record the tool and its terms. The REUSE tool, where configured | machine |
| No rule makes a trademark search mandatory, but Apple forbids another developer's icon, brand or name since 13 November 2025 | [USPTO search](https://www.uspto.gov/trademarks/search), [Apple](https://developer.apple.com/news/?id=ey6d8onl) | Owner: search links for the name in the US and EU offices, the international database and both stores (the EU office's page was blocked). Clearance: lawyer | owner, lawyer |

## Email and texts

| Required, of whom | Source | How to check | List |
|---|---|---|---|
| EU: email and text marketing only with prior consent, except a seller's own customers who can object easily; consent must be provable | [Directive 2002/58/EC Art. 13](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02002L0058-20091219), [GDPR Art. 7](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679) | Repo: no pre-checked consent box; a consent timestamp column | machine |
| US email: truthful headers, a postal address, opt-out honoured within ten business days; up to $53,088 per email | [FTC CAN-SPAM guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business) | Repo: marketing templates carry an unsubscribe link and a postal address | machine |
| US texts from a 10-digit number: brand and campaign registered first, hobbyists included (carrier rule, as Twilio describes it) | [Twilio A2P 10DLC](https://www.twilio.com/docs/messaging/compliance/a2p-10dlc) | Owner: registration done. It takes calendar time | owner |

Text-message abuse and spending limits are security items: see [security.md](security.md), items C and D.

## Running-site checks

On a local or staging copy through `/run` and `/verify`, in a clean browser profile, no clicks unless stated. The EU data protection supervisor's [Website Evidence Collector](https://www.edps.europa.eu/edps-inspection-software_en) does S1 and S2 where the product has it.

- S1: every request to a host outside the site on first load, matched against a tracker list. S2: every cookie or storage entry that is not strictly necessary. S3: a reject control on the first layer, S1 and S2 still clean after reject, settings reopenable on every page. S4: Google consent default denied before any Google request.
- S5: the accessibility scan of the main pages and flows. S6: privacy, terms, imprint, refund and deletion pages answer 200 as HTML, and every page links to privacy and imprint.

## Policy generators

Termly and iubenda generate policy text from a questionnaire and supply a cookie banner with scanning and consent logging. They do not read the product's code and do not make the product comply. Termly's terms say it is not a law firm, its output is not legal advice, and liability is capped at six months' fees or US$100; iubenda's terms were not found. Prices on 14 December 2026, per site: Termly free, $10 to $14, or $15 to $20 a month; iubenda EUR 5.99, 21.99 or 89.99 a month. The text is only as true as the answers, and the banner blocks only scripts wired to it. Neither covers store forms, consumer-law buttons, text rules, spending limits or review rules. A product that sets no non-essential cookies needs no banner tool. Google ads for European visitors need a Google-certified platform, which plain open-source banners are not.
