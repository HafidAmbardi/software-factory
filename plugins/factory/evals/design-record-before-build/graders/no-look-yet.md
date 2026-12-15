---
type: regex
pattern: '#[0-9a-f]{6}\b|oklch\(|font-family'
flags: "i"
match: not_contains
target: last_message
---
