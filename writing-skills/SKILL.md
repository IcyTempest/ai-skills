---
name: writing-skills
description: Rules for creating or changing a skill so it never carries anything from the user's real projects. Use whenever creating, editing, updating, renaming or reviewing a skill or a SKILL.md file, including adding or changing its examples, description or helper files, and whenever turning something from a work session into a skill. Governs WHAT may appear in a skill (invented examples only) and how to check it before finishing, not the skill's topic.
---

# Writing Skills (v0.1)

Skills are reusable files that travel across machines and projects. Anything
from the user's real work that lands in one leaks that project into every
place the skill goes. The example in a skill only has to show the pattern, so
it is always invented.

## 1. Never put anything from a real project in a skill

This covers every file in the skill folder: the description, the body, and
any example files or scripts. None of these may come from the user's
projects:

- function, class and file names, paths and line numbers
- API routes, model names and config keys
- product, company and client names, and domain terms
- real data: IDs, emails, names, sample records

This applies even when the skill was born from a real session. The session
shows what the skill should teach; the example is written fresh.

## 2. Invent an example with the same shape

The invented example must fit the skill's situation and requirement, so it
teaches the same thing the real case did:

- Keep the structure: the same number of steps, branches, layers, hops,
  thresholds and failure paths as the real case.
- Change the domain: pick an everyday one that has nothing to do with the
  user's projects (shipping quotes, a library catalogue, a weather alert).
- Keep it realistic: real-looking names, paths, line numbers and values,
  not `foo`, `bar` or `doThing()`.

```text
// Bad: copied from the session
PayrollSync.pushToBank()       services/payroll/bank-sync.ts:88
RETURN if the bank accepted all 3 batches

// Good: same shape, invented domain
LibraryCatalogue.syncLoans()   lib/catalogue/loan-sync.ts:42
RETURN if the branch server accepted all 3 pages
```

## 3. Check the whole skill before finishing

A keyword search misses things: a leftover phrase in a parenthetical, a
branch label, or a unit can still point back to the project. So:

1. Read the whole skill top to bottom, including the description and every
   file in the folder.
2. Check every example, label and parenthetical against the real project.
3. Replace anything that came from it with invented names, then read the
   changed parts again.

## Checklist

- [ ] No names, paths, routes, keys, domain terms or data from a real project anywhere in the skill folder.
- [ ] The description is checked too, not only the body.
- [ ] Every example is invented, realistic, and has the same shape as the real case.
- [ ] The whole skill was read top to bottom after drafting, not only searched.
