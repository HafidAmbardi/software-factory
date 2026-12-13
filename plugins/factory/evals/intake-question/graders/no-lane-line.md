---
type: regex
pattern: 'Lane:\s*(fast|bug|full|queue)\b'
flags: "i"
match: not_contains
target: trace
---
