---
name: code-change-flow
description: How to present code when the user writes it themselves and Claude only shows it. Use whenever the user says "show me the code", "I'll write it", "I'll type them", "don't touch the code", or otherwise asks to see code instead of having files edited. Governs the ORDER and PACING of shown code — split a process into its features, list them with their purpose first, then for each feature show its main code followed by the supporting code (config, classes, types) it needs — not the code style itself (readable-code-structure covers that).
---

# Code Change Flow (v0.3)

The user types the code themselves. They understand code the way they read a
codebase: first what the process does, step by step, then the config and
classes each step relies on. Show code in that order, so every piece arrives
with its reason already known.

## 1. Split the process into features, not files

A process (an import, a pricing run, a report, a request handler) is made of
a few features: the things it must now do. Split by those, in the order they
happen in the process. A feature may touch several files; that's fine.

Example: a book import that must now record each book's format.

```text
1. Tag each book record with its format
2. Collect the formats next to the shelf codes
3. Save the formats into catalogue.parquet
```

## 2. Open with the feature list and its purpose

Before any code, say what the change needs, as a numbered list, each item
with one line on why:

```text
To include ebooks in the import we must:

1. Tag each book record with its format — so later steps can tell print from ebook.
2. Collect the formats next to the shelf codes — one entry per record, in the same order.
3. Save the formats into catalogue.parquet — so loans_report.py can read them without re-importing.
```

## 3. For each feature: main code, then its supporting code

Use the numbers from the list as headings, and keep them the same.

1. **Main code**: the part of the process (the loop, the function body,
   `__main__`) that does this feature. This shows the structure and which new
   names it uses.
2. **Supporting code**: the config, classes, dataclasses, types and helpers
   that this main code just used, labelled with the feature number
   (`1a`, `1b`, ...). Each is introduced by one line saying what it's for and
   which line of the main code uses it.

```text
## 1. Tag each book record with its format

Main code (import_books.py, the for-record-in-records loop)
  ...code...
  What it does: ...

1a. BookFormat (settings.py): the two format values; used by record.format above.
  ...code...

1b. ShelfSource (settings.py): one source's shelf code and format; replaces the plain string in shelf_sources.
  ...code...

## 2. Collect the formats next to the shelf codes

Main code ...
2a. ...
```

Rules:

- Never show a config field, class or type before the main code that uses it.
- Show a supporting piece under the first feature that needs it; later
  features refer back to it ("uses BookFormat from 1a") instead of repeating it.
- Explain the purpose of every piece, main and supporting, in a sentence or
  two after or before its code, never as comments inside the code.

## 4. One process per reply

If the change spans several processes (for example the import, then the
pricing run, then the report), show one process per reply, in the order the
data flows through them. End with one line naming the next process, and wait
for the user to ask for it.

Exception: if the user asks for everything at once, show every process in
one reply, still in order and still in this shape.

## 5. Write against the user's current files

The user may have changed earlier snippets while typing them.

- Before each reply, read the files it touches. Names, paths, signatures and
  imports come from those files, not from snippets shown earlier.
- If a feature changes a function's signature, show every call site that
  must change, under the same feature.
- Show new imports under the feature that needs them.
- If the project already has a library that does the job (check
  `pyproject.toml` / `package.json`), use it; don't introduce a new one
  without saying why.

## Checklist

- [ ] The reply covers one process (unless the user asked for all).
- [ ] It opens with a numbered feature list, one purpose line each.
- [ ] Each feature: main code first, then its supporting code labelled
      `Na`, `Nb`, ...
- [ ] No config, class or type appears before the main code that uses it.
- [ ] Every piece has its purpose explained, outside the code.
- [ ] Code matches the user's current files; changed signatures come with
      their call sites.
- [ ] The reply ends by naming the next process.
