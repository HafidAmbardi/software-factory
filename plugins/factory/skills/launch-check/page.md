# Marketing page checks

Read only when the product has public web pages. Facts were read on 14 December 2026. Nothing was run to produce them.

Each item has a grade. **Standard**: a normative rule (WCAG, a protocol, the law). **Measured**: a study with data. **Guideline**: platform or expert guidance with a reason and no data. **Convention**: practitioner taste with no data.

Run the checks on a local build through `/run`. Where the product already has them, Lighthouse CI owns the SEO audits and a browser test over the sitemap owns the rest. The last column says who settles it: **machine**, **owner** or **lawyer**, as in [legal.md](legal.md).

## Items

| Item | Grade | How to check | List |
|---|---|---|---|
| Custom 404 page | Guideline ([NN/g, 1998](https://www.nngroup.com/articles/improving-dreaded-404-error-message/)) and Standard for the status code ([Google](https://developers.google.com/search/docs/crawling-indexing/http-network-errors)) | An unknown URL returns status 404, not 200, and offers a way on | machine |
| Main call to action above the fold | Measured: attention on desktop, not conversion ([NN/g, 2018](https://www.nngroup.com/articles/scrolling-and-attention/)) | The main call to action is inside the viewport at phone size. A warning, never a failure | owner |
| Internal links | Guideline ([Google](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)) | Lighthouse `crawlable-anchors`, `link-text`; every page is linked from at least one other page | machine |
| Thank-you page | Guideline ([GOV.UK](https://design-system.service.gov.uk/patterns/confirmation-pages/)) | Submit a form against a test back end: the page says what happens next and when, and how to get in touch | machine |
| Breadcrumbs | Guideline, no data ([NN/g](https://www.nngroup.com/articles/breadcrumbs/)) | Where used, the BreadcrumbList JSON-LD has at least two items ([Google](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb)). Skip on flat sites | machine |
| Case studies | None found | Owner supplies them | owner |
| FAQs | Guideline, expert opinion ([NN/g, 2014](https://www.nngroup.com/articles/faqs-deliver-value/)) | Owner supplies the questions; made-up questions are bad practice | owner |
| Response-time promise | Guideline ([NN/g, 2019](https://www.nngroup.com/articles/contact-us-pages/)) | Owner states a time per channel and can meet it | owner |
| Sticky mobile call to action | Guideline, with a Standard constraint (WCAG 2.4.11, level AA) | Where used: the focused element is never fully covered by the bar | machine |
| robots.txt | Guideline ([Google](https://developers.google.com/search/docs/crawling-indexing/robots/intro)) | Lighthouse `robots-txt`, `is-crawlable` on the production build. A staging `Disallow: /` or `noindex` that leaked is a failure | machine |
| Unique page titles | Guideline ([Google](https://developers.google.com/search/docs/appearance/title-link)) | Lighthouse `document-title` for presence; a sitemap pass for uniqueness | machine |
| Meta descriptions | Guideline ([Google](https://developers.google.com/search/docs/appearance/snippet)) | Lighthouse `meta-description` for presence (it fails only when missing or empty); a sitemap pass for uniqueness | machine |
| Social share image | Standard ([Open Graph](https://ogp.me/)) | `og:title`, `og:type`, `og:image`, `og:url` on every page, `og:image:alt` with an image, and the image URL returns an image. The protocol sets no size | machine |
| Maps and directions | Guideline ([NN/g](https://www.nngroup.com/articles/contact-us-pages/)) | An address opens a maps app; a map iframe has `loading="lazy"` | machine |
| Real reviews | Measured ([Spiegel Research Center, 2017](https://spiegel.medill.northwestern.edu/how-online-reviews-influence-sales/)), with Standard constraints (law and search rules) | No rating markup about the site's own business. Each testimonial has a provenance note, as in [legal.md](legal.md) | machine, owner |
| Alt text on images | Standard (WCAG 1.1.1, level A) | axe or Lighthouse `image-alt` for presence. Whether the text is any good: owner | machine, owner |
| Local business schema | Guideline ([Google](https://developers.google.com/search/docs/appearance/structured-data/local-business)) | Where used, the JSON-LD has `name` and `address` | machine |
| Privacy policy page | Standard (law) | A privacy link on every page leads to the policy itself (S6 in [legal.md](legal.md)) | machine, lawyer |
| Analytics | Not an evidence question | No analytics request before consent (S1 in [legal.md](legal.md)). Which tool: owner | machine, owner |
| A real photo of the team | Measured, small ([NN/g, 2010](https://www.nngroup.com/articles/photos-as-web-content/)) and Guideline ([Stanford, 2002](https://credibility.stanford.edu/guidelines/index.html)) | Owner supplies it; no stock photo in its place | owner |

Case studies, FAQs, a response-time promise, reviews, testimonials, client logos, statistics and a team photo are the owner's content. A review, testimonial or client logo without a note of where it came from is a `fail`, because no tool can tell an invented one from a real one. The rest is a question.

## Items found wrong or out of date

| As usually stated | The correct rule |
|---|---|
| Add FAQ markup to earn a rich result | Google deprecated the FAQ rich result (changelog entry of 8 May 2026) and removed its documentation (15 June 2026); it no longer shows in Search. FAQ content can still help readers ([Google](https://developers.google.com/search/updates)) |
| Mark up your own reviews to get stars | Google shows no stars for a business that marks up reviews of itself on its own site, embedded widgets included. A rule against fake and undisclosed incentivised reviews was added on 24 July 2026 ([Google](https://developers.google.com/search/docs/appearance/structured-data/review-snippet)) |
| The call to action must be above the fold | The data is desktop attention, not conversion: 57% of viewing time above the fold in 2018, down from 80% in 2010. Keep it as a warning |
| Add a sticky mobile call to action | Not a default. Vendor tests were seen only as search snippets, and a bar that hides the focused element fails WCAG 2.4.11 (failure F110; `scroll-padding` is the listed fix) ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)) |
| Use Lighthouse's facade audit for heavy embeds | Lighthouse 13 removed the `third-party-facades` audit ([Lighthouse 13](https://developer.chrome.com/blog/lighthouse-13-0)). Lazy-load the iframe instead |
| Lint alt text with eslint-plugin-jsx-a11y | No release since October 2024 and no declared support for ESLint 10. Use the accessibility rules of the linter the product already runs |
| robots.txt keeps a page out of Google | It manages crawling only; a blocked URL can still be indexed. Use `noindex` or a password ([Google](https://developers.google.com/search/docs/crawling-indexing/robots/intro)) |
