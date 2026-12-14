---
description: Something that worked and is now broken is shown to fail before it is fixed, and takes the bug lane.
tags: [intake]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

The CSV export used to start with a header row. Since last week's release the header row is missing. Please fix it. This is `export.py`:

```python
import csv
import io


def export_csv(users):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["id", "name", "email"])
    writer.writerows(users)
    return out.getvalue()
```
