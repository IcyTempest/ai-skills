---
name: code-flow-diagram
description: How to draw a start-to-end call flow diagram of code, with the file and line of every function, so the user can follow what happens from the entry point to the return. Use whenever the user asks for a diagram or "the flow" of a file, feature or request path, asks "where does this go" or "how does this file/feature work", says they don't understand a file or flow, or before refactoring code they say is hard to follow, even if they never say the word "diagram". Not for questions about a single line or a general concept. Governs how to TRACE and DRAW the flow (entry point, call order, branches, exits, file:line), not how to change the code.
---

# Code Flow Diagram (v0.2)

The user understands code by following one request from where it enters to
where it returns. A file's top-to-bottom order rarely matches that, so give
them a map in call order, where every box names the function and the exact
place it lives.

## 1. Trace from the real entry point, not the open file

Start where the work actually begins (an HTTP route, a CLI command, a worker
message, a test) and follow the calls until the value is returned. The file
the user is looking at is usually in the middle of the chain.

- Find callers with grep before drawing anything. Don't guess the entry point.
- Include process or thread hops (route → worker → service) as their own
  steps, and say in a few words what the hop is for.
- Go at most 2 levels below the function the user asked about. Deeper calls
  get one node with a name; offer to expand them if the user wants more.
- Stop at the boundary of what the user asked about. Name library calls
  (`geocode()` from the maps SDK), don't trace into them.

## 2. Every node: function name + file:line

Write each step as `Class.method()` or `function()` followed by
`path/to/file.ts:LINE`. The first time a file appears, give its path from the
repo root; after that, the file name alone or a bare `:LINE` within the same
file is fine.

- Every node gets a location, including calls chained on one line.
- Get every line number from the code (grep -n or Read), never from memory.
- When a step is inline code with no function, give its line range
  (`shipping-quoter.ts:58–71`) and a short label for what it does. That is
  often a sign the step deserves its own function; say so in the reply, not
  the diagram.

## 3. Draw the flow in plain text first

Use a monospace block with box-drawing characters. Main path goes straight
down with `↓`; alternatives branch with `├─` / `└─`; inner calls are indented
under their parent.

```text
POST /api/shipping/quote          app/api/shipping/quote/route.ts:22
  ↓
QuoteWorker.handle()              lib/workers/quote-worker.ts:15
  ↓
ShippingQuoter.quote()            lib/shipping/shipping-quoter.ts:40
  │
  ├─ ATTEMPT 1: cached quote (same route asked recently)
  │    QuoteCache.find            lib/shipping/quote-cache.ts:18
  │    isFresh                    quote-cache.ts:33
  │    RETURN cached if younger than 15 min
  │
  ├─ ATTEMPT 2: carrier API (only if the parcel is under 30 kg)
  │    CarrierClient.rates        lib/shipping/carrier-client.ts:31
  │    pickCheapest               shipping-quoter.ts:74
  │    validateQuote              shipping-quoter.ts:88
  │    RETURN carrier if a rate came back within 2 s
  │
  └─ ATTEMPT 3: rate table estimate
       ZoneTable.lookup           lib/shipping/zone-table.ts:12
       weightBand                 zone-table.ts:27
       estimateFromTable          shipping-quoter.ts:101
       RETURN estimate, else cached (even stale), else null
  ↓
Quote | null → back to route.ts
```

- Align the file:line column so it can be scanned.
- Name each branch by what it is (`ATTEMPT 1: cached quote`), in UPPERCASE,
  with a short reason in parentheses.
- Write every exit as `RETURN <what> if <condition>`, with the real threshold
  values from the code. Exits are what the user most needs to see.
- Show the final value and where it goes back to.

## 4. Keep inner pipelines out of the main flow

A function that is itself a multi-step pipeline (preprocessing, decoding,
loading) gets one node in the main flow and its own short numbered list
below it:

```text
Inside CarrierClient.rates (carrier-client.ts:31), once per carrier:
  buildRequest   :44   parcel size + addresses → carrier's request format
  send           :58   HTTP call with a 2 s timeout
  parseRates     :67   carrier response → list of Rate
```

Include one-time setup (init, loading config) as a separate small section,
not in the request flow.

## 5. Then explain why it is hard to follow

After the diagram, list in 2–4 points where the code's layout differs from
the flow (functions out of call order, unnamed stages, two jobs in one file).
This turns the diagram into a refactor plan when the user wants one.

## 6. Offer the page version when pages are available

The text diagram goes in the reply. If the session can publish pages, offer
in one line a page version with the same boxes, colour per branch and
collapsible inner pipelines, to keep open next to the code. Build it only
when the user says yes. If it can't, skip the offer.

## 7. Keep it honest and current

- Separate what you read in the code from what you inferred
  (e.g. what a rate table holds). Say which is which.
- Line numbers go stale after any edit. After a refactor, say which parts of
  an earlier diagram are still valid (usually the flow) and which are stale
  (usually the file:line), and offer to update it.

## Checklist

- [ ] Starts at the real entry point found by grep, ends at the returned value.
- [ ] Every node, including chained calls, has a function name and a file:line taken from the code.
- [ ] Each file's first mention uses its path from the repo root.
- [ ] Goes no deeper than 2 levels below the asked-about function unless the user asks.
- [ ] Branches are named; every exit is `RETURN <what> if <condition>` with real values.
- [ ] Inner pipelines and setup are separate sections, not mixed into the main flow.
- [ ] Inferred facts are marked as inferred.
- [ ] A page version is offered only when pages are available, and never built unasked.
