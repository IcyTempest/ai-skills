---
name: readable-code-structure
description: How to lay out code so it reads top to bottom — class member order, the shape of a function, separating code blocks by purpose with blank lines, plain for/for-each loops over clever chains, guard clauses, when an abstraction is worth it, and code that passes the project's linter without silencing any rule. Use whenever writing, modifying, or reviewing code in any language or framework, including small edits, even if the user never mentions style or structure. Complements engineering-principles (Layer 1); language and framework skills refine it.
---

# Readable Code Structure (Layer 1, v0.4)

The reader should understand what code does by reading it once, top to bottom,
without jumping between files or decoding clever expressions. Readability beats
brevity. Fewer lines is not simpler if the reader has to stop and think.

These rules are language-agnostic. Examples use a C-style syntax; apply the
same shape in any language. If a repo has its own formatter, linter or style
guide, follow it for formatting details and use these rules for structure.
The linter is never optional (see 16).

## 1. Class layout: dependencies first, operations last

Order members so a reader meets what a class *needs* before what it *does*:

1. **Dependencies:** private, final, injected through the constructor.
2. **Constructor:** named/required parameters, assigned to the private fields.
   One parameter per line when it doesn't fit on one line.
3. **State:** configuration first, then the data the class holds, then
   values derived from it.
4. **State-mutation methods:** small, synchronous, one job each
   (update, insert, delete in local state).
5. **Operations:** the async/IO work (fetch, create, save). These call the
   mutation methods from step 4; they don't duplicate their logic.
6. **Private helpers** last.

For UI components and other lifecycle-driven classes, use this order:
keys/controllers → injected dependencies → init → dispose → render/build →
event handlers and helpers.

Don't wrap fields in getters/setters that only pass the value through. Add an
accessor only when it does real work (computes, validates) or the language or
framework requires it.

```dart
class FooStore {
  final FooApi _api;
  final FooState _state;

  FooStore({
    required FooApi api,
    required FooState state,
  }) : _api = api, _state = state;

  List<Foo> foos = [];

  void updateFoos(List<Foo> incoming) { ... }

  void deleteFoo(int id) { ... }

  Future<String?> fetchFoos() async { ... }
}
```

## 2. Function shape: guard → prepare → act → update → return

Most functions follow the same sequence. Make the phases visible:

1. **Guards:** invalid input or nothing to do → return early.
2. **Prepare:** build the data or query the operation needs.
3. **Act:** call the API, compute, or write.
4. **Update:** apply the result to state.
5. **Return.**

Put one blank line between phases. Skip phases that don't apply.

```dart
Future<(Foo?, String?)> saveFoo(FooState state) async {
  if (draft == null) {
    return (null, "");
  }

  final isExistingFoo = draft.state != null;

  if (isExistingFoo) {
    final data = { ...draft.toMap(), "state_name": state.name };

    final (foo, msg) = await _api.updateFoo(draft.id, data);

    updateState(state, [foo]);
    return (foo, msg);
  }

  final data = { ...draft.toMap(), "state_name": state.name };

  final (foo, msg) = await _api.createFoo(data);

  updateState(state, [foo]);
  return (foo, msg);
}
```

## 3. Blank lines separate operations

A blank line means "a new operation starts here." Lines that work together on
one step stay together, with no blank lines inside them.

- One empty line between blocks with different purposes (guard / prepare / act /
  update / return, or two unrelated steps).
- No blank line inside one logical step.
- One empty line between class members and between methods.
- Never two or more empty lines in a row.
- A blank line before the final `return` when the function has more than one
  block. A one-block function doesn't need it.

Bad: one wall of code, so the steps are invisible.

```dart
final filter = {"name": name.value};
_foos.clear();
final (data, msg) = await _api.fetchFoos(fooId, filter);
updateFoos(data);
return msg;
```

Good: each step is its own block.

```dart
_foos.clear();

final filter = {"name": name.value};
final (data, msg) = await _api.fetchFoos(fooId, filter);

updateFoos(data);
return msg;
```

## 4. Loops: plain for/for-each over clever chains

Use a plain `for` / `for-each` whenever the loop body has logic: conditions,
index lookups, mutation, accumulation, or more than one step. A loop reads top
to bottom and is easy to debug. A chain of `map`/`where`/`reduce`/`fold` with
inline conditions makes the reader evaluate it in their head.

A single-step transform or filter (`items.map(fromJson)`, `items.where(isActive)`)
is fine as a chain. Once it needs a condition *and* a transform *and* a fallback,
switch to a loop.

**Exception: vectorized array/tensor math** (NumPy, PyTorch, JAX, pandas,
SQL-style column ops). Never replace a vectorized operation with an
element-by-element loop; it can be orders of magnitude slower. The goal is
still readability, so apply the same idea differently: **one operation per
line, each result named.** Don't nest five tensor calls into one expression.

Bad: one line you have to decode inside out.

```python
loss = -F.log_softmax(logits.view(-1, logits.size(-1)), -1).gather(1, y.view(-1, 1)).mean()
```

Good: each step is a named line.

```python
flat_logits = logits.view(-1, vocab_size)  # (B*T, V)
flat_targets = y.view(-1, 1)               # (B*T, 1)

log_probs = F.log_softmax(flat_logits, dim=-1)
target_log_probs = log_probs.gather(1, flat_targets)

loss = -target_log_probs.mean()
```

Plain loops still apply to control flow and Python-level data: the training
loop, iterating files, building configs.

Accumulate with a loop, not fold/reduce:

```dart
double total = 0;
for (final foo in foos) {
  total += foo.value ?? 0;
}

return total;
```

Upsert (replace if present, otherwise add):

```dart
for (final item in incoming) {
  if (item.value == null) continue;

  final index = _items.indexWhere((e) => e.id == item.id);

  if (index >= 0) {
    _items[index] = item;
  } else {
    _items.add(item);
  }
}
```

**Never remove from a collection while iterating it by index.** Collect first,
then remove in a second loop:

```dart
final toRemove = [];
for (final entry in json.entries) {
  if (entry.value == null) {
    toRemove.add(entry.key);
  }
}

for (final key in toRemove) {
  json.remove(key);
}
```

## 5. Branching: flat and early

- Use guard clauses with early `return` / `continue` instead of nesting the
  main path inside `if`.
- Don't use `else` after a branch that returns
  (ESLint `no-else-return`, Ruff `RET505`).
- No nested ternaries. Use a ternary only when both sides are short values
  (ESLint `no-nested-ternary`).
- Give compound conditions a name before using them:

```dart
final hasQuery = filter != null && filter != "";
final isNewName = !existingNames.contains(filter.toLowerCase());

if (hasQuery && isNewName) { ... }
```

## 6. Naming and consistency

- Pick one verb per meaning and use it the same way everywhere, e.g.
  `fetch` = reload from scratch, `load` = next page, `update` = upsert,
  `insert` = add to the front, `delete` = remove.
- If two functions do the same thing with different parameters, they should
  build their input the same way. Divergent copies are where bugs hide.
- Name for what something *is*, not how it's computed. Spell names correctly;
  typos in public names spread to every call site.

## 7. No explanatory comments

**Never write sentence or paragraph comments.** That includes explanations,
doc comments, section narration, and TODO essays.

**Never comment out code.** When code is no longer needed, delete it.

**Never touch commented-out code that is already in the file**, unless the user
asks for that specific block. Don't delete, edit, move, reformat, or uncomment it.

- This applies no matter who wrote it. Do not try to work out the author.
- Rewriting a function or file does not make its commented-out code yours.
  Copy it over exactly, in the same position relative to the surrounding code.
- "Dead code", "cleanup", and "refactor" requests do not include it.
- If it blocks a change, stop and ask.

The only comments allowed are **short indicators**: a few tokens that label a
value the code can't show, such as a tensor shape, a unit, or a format.

Before finishing, check the diff. If any pre-existing commented-out line was
removed or changed without being asked, restore it.

The only comments allowed are **short indicators**: a few tokens that label a
value the code can't show, such as a tensor shape, a unit, or a format.

```python
x = self.embed(tokens)       # (B, T, C)
timeout = 30_000             # ms
date_key = "2026-11-25"      # YYYY-MM-DD
```

If it reads like a sentence, it's not allowed. Where possible, prefer code that
checks itself, e.g. `assert x.shape == (B, T, C)`.

Everything else must come from the code itself:

- Put the reason in a name. Write `final isExistingFoo = draft.state != null;`
  instead of a comment above `if (draft.state != null)`.
- Extract a step into a well-named function rather than labelling it.
- Put explanations of non-obvious decisions in your reply to the user only,
  never in the source.
- Don't remove comments that already exist in code you didn't write, even
  when you move or refactor it, unless you're asked to.

## 8. Abstraction only when it pays for itself

Good:

- A tiny subclass or factory that only fixes configuration
  (`ActiveFooStore` = `FooStore` with `state: active`).
- A shared helper that removes real, current duplication.

Avoid:

- An interface or abstract base with exactly one implementation and dozens of
  methods. It doubles every signature change and adds nothing.
- Overriding getters or mixing in traits to thread hidden dependencies
  (tokens, config, storage) into a class. Pass them explicitly through the
  constructor so the data flow can be traced.
- Mixins or base classes used as bags of constants or as a way to share
  fields. Use a plain constants holder or composition.
- Stacking several mixins or base classes onto one class so a reader must open
  four files to learn where a member comes from.

When unsure, write it plainly first. Extract an abstraction only when the
second or third real use shows what it should be.

## 9. Formatting for scanning

- One argument per line, with trailing commas, when a call or constructor
  doesn't fit on one line. Don't cram long constructors onto a single line.
- Keep expressions short enough to read in one glance. Split long one-line
  getters into a body with named steps.
- Keep only one quote style, import order, and brace style per file (the
  formatter's).
- Write object, map, dict, and array literals one entry per line, and give
  every nested literal its own lines too. Never put a nested object or array on
  a single line, and never collapse a structured value (a request body, a
  payload, a config) into one line.
- Build a large structured value from named parts instead of one big literal:
  give each nested piece (a keyboard, a reply option, an address) its own named
  variable or builder function, then assemble them. Add optional fields with a
  plain `if` after the value is built, not with conditional spreads or inline
  ternaries inside the literal.

```ts
// Bad
const body = {
  foo_id: foo.id,
  bar_options: { bar_id: bar.id, allow_without_bar: true },
  ...(isBaz ? { baz_id: bazId } : {}),
  foo_layout: { rows: [[{ text: label, url: link }]] },
};

// Good
const openButton: LinkButton = {
  text: label,
  url: link,
};

const barOptions: BarOptions = {
  bar_id: bar.id,
  allow_without_bar: true,
};

const body: FooBody = {
  foo_id: foo.id,
  text: fooText,
  bar_options: barOptions,
  foo_layout: {
    rows: [
      [openButton],
    ],
  },
};

if (isBaz) {
  body.baz_id = bazId;
}
```

- Trailing commas, quote style and import order are the formatter's and
  linter's call (`@stylistic/comma-dangle`, Ruff's formatter, Ruff `I001`).
  Run them; don't hand-format against them.

## 10. No defensive validation

Don't re-check what the type system or trusted configuration already
guarantees. A guard that only catches a programmer or deploy mistake is noise:
the mistake should fail loudly on its own, and the extra branch hides the real
logic.

Bad: the parameter is already a `number`.

```ts
constructor(private readonly size: number) {
  if (!Number.isInteger(size) || size < 1) {
    throw Error("Invalid size");
  }
}
```

Good:

```ts
constructor(private readonly size: number) { }
```

Validate only input you don't control: request bodies, uploaded or decoded
files, responses from other processes or services, and I/O failures. Don't
validate typed parameters, internal calls, constants, or environment/config
values the deployment owns.

## 11. No top-level state; give every value an owner

Don't declare constants or variables at the top level of a file, anywhere in
it. Every value belongs to a named owner, so the reader always knows where it
lives and what may change it.

- **Fixed values** go in a config, as static constants named for what they
  configure.
- **One instance per process** (a store, a registry, a cache) goes in a class
  that holds it in a private static field and exposes the only operations on
  it as static methods. Prefer this to a top-level instance: an instance still
  needs a top-level variable, so it's still a global.
- **Helpers used only by that holder** move inside it as private static methods.
- **Other mutable state** belongs to the class or function that uses it, passed
  in explicitly.

Bad: loose values and a hidden singleton.

```text
const FOO_SIZE = 100;

var foos = null;

function getFoos() {
  if (foos == null) foos = createFoos();
  return foos;
}

function releaseFoos() { ... }
```

Good: a config and a holder that owns its state.

```text
class FooConfig {
  static const size = 100;
}

class Foos {
  private static current = null;

  static get() {
    if (Foos.current == null) Foos.current = Foos.create();
    return Foos.current;
  }

  static release() { ... }

  private static create() { ... }
}
```

Stateless helper functions may stay at the top level.

## 12. Give every structured value a declared type

If the language can describe a shape (interfaces or type aliases, typed
dicts, dataclasses, records, structs, classes), describe it. The reader should
learn a value's fields from its type, not by reading the code that builds it.

- Declare a named type for every structured value that crosses a boundary or
  is built in one place and used in another: request and response bodies, API
  payloads, parsed JSON, messages, events, and config objects.
- Annotate the variable with that type where the value is built, so a missing
  or misspelled field is caught there.
- Never fall back to an untyped escape hatch (`any`, a bare `object` or
  `Record<string, unknown>`, a plain `dict`, `Map<String, Object>`) when the
  shape is known. Use an untyped type only at the edge where outside data
  first arrives, and narrow it to the declared type right there.
- Mark optional fields as optional in the type. Don't add fields the type
  doesn't declare by indexing (`body["field"] = ...`).
- Put shared types where the one-purpose-per-file rule (13) says: in their own
  types file when several files use them, next to their only user otherwise.

Most linters enforce part of this; treat their warning as this rule
(`@typescript-eslint/no-explicit-any`; Ruff `ANN401` for function parameters).

```ts
// Bad
const body: any = { foo_id: foo.id, text: fooText };
body["baz_id"] = bazId;

// Good
interface FooBody {
  foo_id: number;
  text: string;
  baz_id?: number;
}

const body: FooBody = {
  foo_id: foo.id,
  text: fooText,
};

body.baz_id = bazId;
```

## 12a. Model variants explicitly; branch on what a thing is

When values come in several kinds (shapes, events, messages, payment methods),
make the kinds part of the model instead of inferring them at each use.

- Put fields every kind shares in one base type (a base interface, base class,
  or embedded struct). Each kind extends it with only its own fields.
- Give each kind an explicit tag: a literal `kind` field, or the type itself
  where the language can switch on types.
- Branch on the tag positively: handle each kind by name, then a final default.
  Don't rule kinds out with negative checks (`kind != "text"`) to reach the
  ones you mean; the next new kind silently falls into the wrong branch.
- Keep kind-specific behaviour inside the function or method that owns it, so
  callers ask the question ("is it empty?") without checking the kind first.
- Don't test membership against a base type that doesn't exist at runtime
  (a TypeScript interface, a type hint); test the tag.

// Bad
if (item.kind != "text" && isEmptyShape(item)) { ... }

// Good
if (isEmpty(item)) { ... }      // isEmpty hand

function isEmpty(item) {
  if (item.kind == "rect") return item.width == 0 || item.height == 0;
  if (item.kind == "circle") return item.radius
  return false;
}

## 13. One purpose per file

A file holds one kind of thing. Don't put config, state, types and logic
together just because one feature uses all of them. When everything shares a
file, the reader has to scroll past unrelated code to find what they came for,
and every change touches a file that does five jobs.

Split by purpose:

- **Config:** fixed values and settings.
- **State holders:** stores, registries, caches (the static holders from §11).
- **Types and contracts:** shared data shapes, message formats, interfaces
  that more than one file uses.
- **Logic:** the classes and functions that do the work.
- **Entry points:** files that run on load (§12) contain only the wiring:
  they import the pieces above and connect them.

Bad: one file doing everything.

```text
foo
  ├─ message types
  ├─ limiter
  ├─ foo class
  ├─ foo registry
  └─ config values
```

Good: each piece in its own file, named for its purpose.

```text
foo/
  ├─ foo-config
  ├─ foo-messages
  ├─ foo-limiter
  ├─ foo
  └─ foos        (registry)
```

Keep things together when they really are one unit: a class and the small
private helpers only it uses stay in its file. Split when a piece has its own
reason to change or is used from more than one place.

## 14. Declare a fixed set of instances explicitly

When you create a small, fixed number of things (sessions, workers, clients),
write each one out instead of building them in a loop. The reader sees exactly
what exists, and each one can get its own name or label.

Bad:

```text
foos = [];
for (index = 0; index < 3; index++) {
  foos.add(new Foo(config, 1, "foo"));
}
```

Good:

```text
foos = [
  new Foo(config, 1, "foo_1"),
  new Foo(config, 1, "foo_2"),
  new Foo(config, 1, "foo_3"),
];
```

Use a loop only when the count comes from data or configuration at runtime,
not from a number you would type yourself.

## 15. Environment variables are read where they are used

Read an environment variable directly at the point of use, using the
language's own accessor (`process.env.NAME`, `os.environ["NAME"]`,
`os.Getenv("NAME")`, `System.getenv("NAME")`, `Platform.environment["NAME"]`,
and so on). Write the variable's real name as a literal at that point.

Never declare the variable's name as a constant, config field, or enum member,
and never look it up through a value that holds the name. A name stored in a
constant adds a hop between the code and the variable it reads, and searching
for the real name no longer finds the code that uses it.

```text
// Bad
class FooConfig {
  static const skipFooVar = "SKIP_FOO";
}

skip = readEnv(FooConfig.skipFooVar) == "true";

// Good
skip = readEnv("SKIP_FOO") == "true";
```

Config holds fixed values the code owns, such as limits, sizes, durations and
default names. The environment is owned by the deployment, so its names stay
out of config.

## 16. Code passes the project's linter; never silence a rule

The project's lint and format config is part of these rules. Code isn't
finished until it passes.

- Before writing, find the config: `eslint.config.*` / `.eslintrc*`,
  `biome.json`, `[tool.ruff]` in `pyproject.toml` / `ruff.toml`,
  `analysis_options.yaml`, `.golangci.yml`, and so on.
- After changing code, run the project's own lint and format commands (its
  `lint` script or Makefile target if it has one) on the changed files. Fix
  every warning in the lines you wrote or changed, not only errors. Report
  warnings that were already there; don't fix them unasked.
- Never silence a rule to get past it: no `eslint-disable`, `@ts-ignore`,
  `@ts-expect-error`, `# noqa`, `# type: ignore`, `// ignore:`, `//nolint`,
  `#[allow(...)]`. Never loosen or edit the lint config to make code pass.
- Don't dodge a rule by renaming either. If a value is unused, delete it;
  don't rename it to `_unused` to quiet `no-unused-vars`. A plain `_` for a
  value the language forces you to bind (a loop counter, a skipped slot when
  unpacking) is fine.
- If a rule can't be satisfied, or conflicts with a rule in this skill, stop
  and tell the user the rule name, the line, and why. The user decides
  whether to suppress; never decide it alone.
- If the project has no linter, say so. Don't add one unasked.

```ts
// Bad: silences the rule
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const payload: any = await response.json();
sendInvoice(payload.customer_id);

// Good: satisfies it, narrowing at the edge (12)
const payload: unknown = await response.json();
const invoice = parseInvoice(payload);
sendInvoice(invoice.customerId);
```

```python
# Bad: hides the unused import and the type error
import os  # noqa: F401
total = order.amount * rate  # type: ignore

# Good: the unused import is gone, and the type is fixed where it starts
rate: Decimal = Decimal(settings.tax_rate)
total = order.amount * rate
```

When the linter and a formatting rule here disagree, the linter wins.
Structure rules here (order, shape, naming, ownership) apply where the
linter is silent.

## Review checklist

Before finishing code, check:

- [ ] Members are in the order: dependencies → constructor → state →
      mutations → operations → helpers.
- [ ] Each function's phases are separated by single blank lines.
- [ ] Loops with logic are plain loops; no mutation during iteration.
- [ ] Guards return early; there's no deep nesting.
- [ ] Parallel functions build inputs consistently.
- [ ] No sentence comments; only short indicators (shape, unit, format).
- [ ] Vectorized math is one named operation per line, never nested.
- [ ] Each abstraction has more than one real use, or a clear reason.
- [ ] No guards that re-check typed parameters, internal calls, or deploy config.
- [ ] No loose top-level constants or variables; values live in a named config or state holder.
- [ ] No top-level constants or variables; values live in a config, a static holder, or the class that uses them.
- [ ] Each file has one purpose; config, state holders, shared types and logic live in separate files.
- [ ] Object, dict and array literals have one entry per line; no nested literal sits on one line.
- [ ] Large structured values are assembled from named parts; optional fields are added with a plain `if`.
- [ ] Every structured value with a known shape has a declared type; no `any` or untyped dict except at the edge where outside data arrives.
- [ ] A small, fixed set of instances (sessions, workers, clients) is written out one by one, not built in a loop.
- [ ] Variants share a base type and carry an explicit kind; code branches on the kind positively, with no `kind != X` checks used to reach other kinds.
- [ ] Environment variables are read directly by their real name at the point of use; no config constant holds a variable's name.
- [ ] The project's linter and formatter pass on the changed files with no warnings; no rule is silenced or loosened.
