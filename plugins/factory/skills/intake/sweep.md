# Sweep

A sweep goes through the open issues and pull requests of this repository, with their comments, and gives each one its next step. A script decides from labels, permissions, checks and dates, never from what someone wrote. An item by a bot or by an account without write access is only a number in the report. Do not fetch its text some other way.

## 1. Read the report

The command in [SKILL.md](SKILL.md) prints it, and the commands below use the same path. If the second line says that the AGENTS_ENABLED switch is off, give the user the report and stop.

Done when you know whether "Will do" names labels, issues to judge, or nothing. When it names nothing, as always while `sweep.writes` is at its default `none`, go to step 4.

## 2. Set labels

When "Will do" names labels, run `label --repo-dir . --all`. One run takes at most 50 items and can last a few minutes. Done when `left` is 0 or an item was refused. Until then, run it again.

## 3. Judge readiness

When "Will do" names issues to judge, run `plan --repo-dir . --action judge-readiness` and judge each item it prints. Ask one question: could an agent build this without asking anything more? That holds when the text says how to tell that it is done, names no open question or unfinished dependency, fits in one pull request, and touches no path in `risk_paths` of `.factory/config.json`.

| Verdict | When | Text |
|---|---|---|
| `ready` | all of that holds | none |
| `needs-info` | something is missing that the author can supply | what is missing, as questions, at most five |
| `handback` | it is a decision for a person, or it touches a risk path | one sentence that says which decision |

Run `judge --repo-dir . --item N --verdict <verdict>`, and add `--body-file FILE` when there is a text. Keep the file outside the repository. The script refuses text that mentions an account or is longer than 2,000 characters. Done when every item has its verdict or a refusal.

## 4. Report

If you wrote anything, print the report again. Give the user its text, then what you wrote and what was refused. The script checks each write against live data, so a refusal is an answer. Never make the same change with `gh`.

Build what is "Ready for the queue" through the Queue lane, and only when the user, or the scheduled prompt, asked for building too.

A pull request that is red, in conflict, or has review comments waiting is reported, not repaired. In the desktop app the owner can switch on Auto-fix for one, or type `/steward` in a session on its branch. When the user asks for the repair here, take the Bug lane on that branch. Never check out or run a pull request from a fork or from an account without write access.

Merging, approving, closing, `wontfix` and every answer to a stranger stay with the owner. Done when the user has the report.
