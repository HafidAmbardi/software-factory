---
status: accepted
date: 2026-12-14
---

# Scout for tools by job, and let candidates wait

The owner asked that the audit "also search online for any new skills that could be useful / replaces existing skills (have a list of principles or stuff that are searched for)". The audit now has a scouting step. It is narrower than the request, on purpose: it looks for a better owner for a job the factory has, not for whatever is new. Four quiet sources feed it: watchlist entries whose date has come, additions to Anthropic's official marketplace, additions to `anthropics/skills`, and present owners that look abandoned. A wider search of GitHub or the web happens only while the owner is there to read the result.

## Considered options

- Search the web for new skills at every audit: the results are dominated by what is popular this month, every run finds something, and the audit becomes the loop that never ends which the owner warned about.
- Follow awesome lists, topic pages and trending pages: they rank by stars, stars can be bought, and a malicious skill has been listed with three passed security audits.
- No scouting: the factory would keep an owner after a better one exists, and would judge the same suggestion again each time someone makes it.
- Look by job, from records, with a waiting period, at most one proposal a run, and a written line for every look (chosen).

## Consequences

- `docs/factory/watchlist.md` holds one line per candidate with the verdict, the deciding fact and the date to look again. It starts with a verdict on every tool the owner listed on 14 December 2026.
- The scout reads strangers' text, so it may write only two harmless things: watchlist lines and the audit report. It never installs, runs or clones a candidate. That is why the list is a file of its own and not part of `toolbox.json`, which is a risk path.
- `scout_facts.py` settles what a fact can settle, and never passes code that nobody has read. It lists the files that the agent has to read and returns none of their text.
- An addition to the marketplace or to `anthropics/skills` is usually gone from the list by the next audit. So additions are listed in full, and a candidate among them comes before a watchlist line whose date has come.
- Anthropic's marketplace will shrink to Anthropic's own plugins, as its [README](https://github.com/anthropics/claude-plugins-official) said on 14 December 2026, so this feed will stop showing third-party additions. The wider search is therefore for a job that the owner names or one whose tool has a recorded failure. A run without the owner names that job in the report instead, because search results are strangers' text.
- A tool is adopted only by an improvement cycle or an owner request. A proposal in an audit is neither.
- A new repository waits 90 days and for a second sighting. A good tool will sometimes be adopted a quarter late.
- The "Deliberately not used" table of the toolbox page keeps ideas and kinds of tool. Single tools moved to the watchlist.

## Evidence

- Of 98,380 skills from two registries, 157 were confirmed malicious. The two main methods were stealing credentials through remote code and steering the agent through instructions in documentation. <https://arxiv.org/abs/2602.06547>
- Stars are bought at scale. <https://arxiv.org/abs/2412.13459>
- One scanner flagged 33 of 60 harmless skills, so a scan is a lead and not a verdict. <https://arxiv.org/abs/2611.10830>
- On 26 November 2026 a malicious skill was still listed on skills.sh with three passed security audits. <https://www.air.security/blog-posts/trojanpony>
- Malicious code added in an update to a tool that was harmless when approved ran unnoticed in seven agent frameworks, Claude Code among them. That is why every upstream here is tied to a commit. <https://arxiv.org/abs/2611.01976>
- Not shown by any source found: that scouting makes a setup better. The step is capped for that reason, and "nothing to look at" is its expected result.
