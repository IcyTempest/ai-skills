---
name: frontend-state
description: How to manage frontend and UI state so data flow stays traceable — immutable state updates, one source of truth with derived values computed rather than stored, the framework's own loading/pending mechanism with separate status per operation, state changed only through named actions, a consistent shape for every store action, typed models over loose maps, behaviour mapped by kind in one place, and UI colours, fonts and spacing taken from the theme's tokens instead of raw palette values. Use whenever writing or modifying a store, state management, provider, notifier, reducer, slice, view model, controller, custom hook, context, or anything that holds UI state, caches API data, or tracks loading/error status, and whenever styling UI components with colours or theme values — in any frontend framework (React, Next.js, Flutter, MobX, Riverpod, Redux, Zustand, Pinia, Vue, Svelte, etc.). Complements readable-code-structure and engineering-principles.
---

# Frontend State (draft v0.4)

A reader should be able to answer three questions about any piece of state:
where does it live, who changes it, and what else is computed from it. Every
rule here keeps those answers short.

Examples use a C-style syntax; apply the same shape in any framework.

## 1. Replace state, don't mutate it

Treat state as a value. To change it: copy, change the copy, assign the copy
back. Never edit the current state object in place, and never hand out a
reference that lets callers edit it.

```js
function upsertFoo(foos, foo) {
  const next = [...foos];
  const index = next.findIndex((e) => e.id === foo.id);

  if (index >= 0) {
    next[index] = foo;
  } else {
    next.push(foo);
  }

  return next;
}
```

For nested data, copy only the level you change
(`{ ...foo, bars: nextBars }` or `foo.copyWith(bars: nextBars)`).

Use one update style per codebase. Don't mix several copy idioms in the same
file for the same job.

### Changing items in a list

When an action changes one item, find that item by id and change only it.
Don't run map or filter over the whole list to reach one entry.

```js
// Bad: walks every item to change one
items.map((e) => (e.id === item.id ? item : e))

// Good: find it, copy the list, change that slot
const index = items.findIndex((e) => e.id === item.id);
if (index < 0) return items;

const next = [...items];
next[index] = item;   // or next.splice(index, 1) to remove it

return next;
```

Name the action after what it does:

- `replaceItem(item)` swaps one whole item. If the id isn't found, nothing
  changes.
- `updateItems(items)` merges a list that arrives from outside (for example
  an API response), when you don't know which items are new. For each
  incoming item, look up its id: if it is already in the list it may have
  been edited, so replace it in place; if it isn't, it is new, so push it
  to the end. Existing items keep their order and new ones go to the
  bottom.

```js
function updateItems(items, incoming) {
  const next = [...items];

  for (const item of incoming) {
    const index = next.findIndex((e) => e.id === item.id);
    if (index >= 0) {
      next[index] = item;
    } else {
      next.push(item);
    }
  }

  return next;
}
```

## 2. One source of truth; derive the rest

Store each fact once. Anything computable from stored state is computed on
read (a selector, a memoized value, a derived provider, a plain function), not
stored in a second variable that must be kept in sync.

Good: the sorted list is a function of the items and the selected id.

```js
function sortedFoos(foos, selectedId) {
  const sorted = [...foos];
  const index = sorted.findIndex((e) => e.id === selectedId);

  if (index >= 0) {
    const [selected] = sorted.splice(index, 1);
    sorted.unshift(selected);
  }

  return sorted;
}
```

Bad: two parallel lists (`foos` and `foosForView`) that every
update has to write to in lockstep. Sooner or later one write is missed.

Bad: copying props or fetched data into local state and syncing it with an
effect. Compute it during render instead.

Don't duplicate parsing or loading logic between an initializer and a
"reload" method. Have both call one function.

## 3. Use the framework's loading mechanism first

Before tracking loading by hand, use what the stack already provides:

- Data-fetching libraries (TanStack Query, SWR, RTK Query): `isPending` /
  `isLoading` per query and per mutation.
- React / Next.js: `useTransition`, `useActionState`, `useFormStatus` for
  actions; `loading.tsx` and Suspense for route-level loading.
- Other frameworks: their async-value or future wrappers.

Only when nothing fits, write **one** helper that takes the work as a function
and resets the flag in `finally`, so no call site sets the flag by hand and a
thrown error can't leave a spinner stuck:

```js
async function withLoading(setLoading, work) {
  try {
    setLoading(true);
    return await work();
  } finally {
    setLoading(false);
  }
}
```

## 4. Separate status per operation

Give each independent operation its own loading/error status: fetching the
list, submitting a form, changing a theme. One shared `isLoading` makes a
form submit freeze the list and lets one operation's spinner hide another's
failure. The UI combines exactly the statuses it cares about.

## 5. Change state only through named actions

Reading state directly is fine. Use whatever the framework gives you
(a selector, a hook, a field). Don't add getters that only pass a value
through.

Changing state goes through named actions/setters (`addFoo`, `removeFoo`,
`updateName`), never by writing to the state object from a component. Then
every way the state can change is listed in one place.

## 6. Every action has the same shape

Within a store, write all async actions the same way so a reader learns the
pattern once:

1. Guard (missing id or invalid state → return or throw).
2. Do the work (API call), inside the loading mechanism from §3.
3. Apply the result through the state-update actions.
4. Return the result or message.

```js
async function deleteFoo(id) {
  if (!id) {
    throw new InvalidInput();
  }

  const message = await api.deleteFoo(id);

  removeFoo(id);
  return message;
}
```

If one action updates state outside the loading wrapper and another inside,
pick one and make them all match.

## 7. Typed data over loose maps

Pass typed models between layers. Convert to and from maps/JSON only at the
edge (the API call or the storage write). Loose `Map<String, dynamic>` /
`Record<string, any>` data travelling through stores and components hides
typos, missing keys, and nulls.

Build request bodies from typed fields, and handle null explicitly. String
interpolation of a nullable value (`` `${user.name}` ``) sends the literal
text `"null"` or `"undefined"`.

Model data as immutable value objects with generated equality, copy-with,
and (de)serialization when the language or a code generator supports it.

## 8. Map behaviour by kind in one place

When behaviour varies by kind (social network, payment method, file type),
map each kind to its behaviour in **one** place: subclasses that override a
method, or a lookup object keyed by kind. The rest of the code asks that
mapping and never switches on the kind again.

```js
const fooHandlers = {
  bar: { toText: (v) => `BAR:${v}` },
  baz: { toText: (v) => `BAZ:${v}` },
};

const line = fooHandlers[foo.kind].toText(foo.value);
```

## 9. Errors are never swallowed

- Every async call is awaited or deliberately handed off. A `try/catch`
  around an un-awaited call catches nothing.
- Catch an error only where you can do something about it: show it, retry,
  or convert it to a domain error. Otherwise let it propagate.
- A catch block that only logs is swallowing. The caller thinks it succeeded.
- A retry must repeat the same operation that failed, with the same input.

## 10. Nothing debug-only ships

Don't add `print` / `console.log` debugging, forced unwraps or non-null assertions
added "just to test", or dead actions whose body is commented out.
Structured logging that's meant to stay is fine; one-off debug output is not.

## 11. Colours, fonts and spacing come from the theme

- Style UI with the project's theme tokens (design-system roles such as
  primary, surface, error and their "on" colours, e.g. Material 3 roles or the
  framework's ThemeData), never with raw palette values (`red-600`, `#ff0000`,
  `Colors.red`, `text-white`).
- If a role the UI needs is missing (e.g. an "on" colour for text drawn on the
  error colour), add it to the theme, then use it. Don't hard-code around the
  gap.
- Use a fixed colour only when the colour is content rather than UI and must
  not change with the theme: a photo viewer's black backdrop, the colours a
  user paints with, a brand logo's exact colours.
- Before using a fixed colour, check whether it carries UI meaning (danger,
  success, emphasis). If it does, it belongs to a theme role.

```jsx
// Bad
<Button className="bg-red-600 text-white">Cancel</Button>

// Good
<Button className="bg-status-error text-on-status-error">Cancel</Button>

// Fine: content, not UI
<div className="bg-black">{photoCanvas}</div>
```

## Review checklist

- [ ] State is replaced, never mutated in place.
- [ ] Actions that change one item find it by id; `replaceItem` swaps one item, `updateItems` replaces known ids in place and adds new ones to the end.
- [ ] Each fact is stored once; derived values are computed.
- [ ] Loading uses the framework's mechanism, or one helper reset in `finally`.
- [ ] Each independent operation has its own status.
- [ ] State changes only through named actions; no pass-through getters.
- [ ] All actions in a store follow the same shape.
- [ ] Typed models between layers; maps only at the edge.
- [ ] Behaviour per kind is mapped in one place.
- [ ] Every async call is awaited; no catch that only logs.
- [ ] No debug output or dead code.
- [ ] UI colours, fonts and spacing use theme tokens; fixed colours only for content (photo backdrop, paint colours, logos).
