# Keepcore Memory for SillyTavern

Long-term memory for your SillyTavern characters that does not drift,
mix up speakers, or confidently invent matches. Chat messages are
stored automatically, isolated per character (or per group), and the
memories relevant to your latest message are injected into the prompt
before generation — so a character can remember something from weeks
ago without you stuffing the whole history into context.

Free edition logic mirrors [Keepcore Memory Lite](https://github.com/yyc77974-ctrl/keepcore-memory-lite)
(MIT): bilingual (Chinese/English) lexical recall, no server, no API
key, everything stays in your browser's IndexedDB.

## Install

### Manual install

This extension lives in the `sillytavern-extension/` folder of the
[Keepcore Memory Lite repository](https://github.com/yyc77974-ctrl/keepcore-memory-lite).
Clone or download that repo, then:

1. Copy this whole folder (`sillytavern-extension`, containing
   `manifest.json`, `index.js`, `style.css`) into either:
   - `data/<your-user-handle>/extensions/` (current user only), or
   - `public/scripts/extensions/third-party/` (all users; handy for
     local development).
2. Restart / reload SillyTavern.
3. Open the extensions settings panel and check the **Keepcore
   Memory** drawer is present and enabled.

No build step, no dependencies, no Extras server needed.

## How it works

- **Capture**: listens to `MESSAGE_SENT` and `MESSAGE_RECEIVED`
  (normal generations only — swipes, regenerations, continues and
  quiet/background generations are ignored so they cannot duplicate
  or pollute the store). Each message is classified into a layer
  (`fact` / `preference` / `method` / `episode`), tagged with basic
  emotion labels, and stored in IndexedDB under the current
  character's key. Identical repeat messages are de-duplicated.
- **Recall**: a `generate_interceptor` runs before prompt building.
  It takes your latest user message, scores stored memories with
  bilingual lexical matching (CJK bigrams + latin words, IDF
  weighting, small synonym table), and injects the top matches via
  `setExtensionPrompt` at `IN_CHAT` depth 4 (configurable).
- **Evidence gate**: if nothing clearly matches, nothing is injected.
  One shared character inside a longer question is not evidence, and
  another person's fact ("my friend lives in Guangzhou") is blocked
  from answering a first-person question ("where do I live?").
  Newer statements outrank older ones on the same topic, and update
  markers ("搬到 / 现在 / 不再 / moved to …") boost further, so
  "I moved to Shenzhen" beats the old "I live in Beijing".
- **Isolation**: memories are keyed by character avatar (or group
  id). Switching characters switches memory scope; nothing leaks
  across characters.

## Settings

In the extensions panel → **Keepcore Memory**:

| Setting | Default | Meaning |
| --- | --- | --- |
| Enable | on | Master switch for capture + recall |
| Store user / character messages | on / on | Which sides get remembered |
| Recall count | 5 | Max memories injected per generation |
| Injection depth | 4 | `IN_CHAT` depth for the memory block |
| Backend URL / token | empty | Optional full-edition backend (below) |

Buttons: **Export JSON** (compatible with Keepcore Lite import),
**Import JSON**, **Clear this character**.

Slash commands (where supported by your ST version):
`/keepcore-recall <query>`, `/keepcore-stats`.

## Free vs full edition

This extension is the free edition: local IndexedDB storage and Lite
lexical recall, fully offline.

The paid **Keepcore Memory full edition** plugs in through the
optional backend seam — point *Backend URL* at a local service
running the full edition and the extension will:

- `POST /memories` — store each captured message server-side
  (a local IndexedDB copy is always kept as fallback), and
- `GET /recall?characterKey=..&q=..&limit=..` — recall through the
  full engine first, falling back to local Lite recall on any error.

Full edition adds what Lite deliberately leaves out: T0–T4 trust
grading, verbatim-original provenance (every memory traceable to who
said it and when), correction history, vector hybrid recall,
automatic state-slot tracking (home city, employer, …), forgetting
curves and a visual memory UI. See the Lite repository for the full
edition purchase link.

## Privacy

Free edition data never leaves your browser. Memories live in
IndexedDB (`keepcore-memory` database); clearing site data or using
**Clear this character** / the extension manager's *Clean extension
data* removes them. If you configure a backend URL, captured messages
are sent to that server — only point it at a server you trust
(typically `http://127.0.0.1:…` on your own machine).

## Limitations (honest list)

- Recall is lexical, not semantic: paraphrases with zero shared
  keywords (beyond the small synonym table) will not match. The
  full edition's vector hybrid recall addresses this.
- Every message is stored as-is (truncated at 4000 chars); there is
  no LLM summarization/extraction step in the free edition.
- Editing or deleting a chat message does not retroactively edit the
  stored memory; use Export → edit → Import, or Clear, if needed.
- Tested in a real SillyTavern 1.20.2 install with the built-in
  Seraphina character: 200 rounds of fictional chat, 19 of 20 memory
  questions answered correctly (95%), including changed facts
  (moved city, changed tea preference) and a friend's address not
  leaking into a first-person answer. One honest miss: a
  fear-of-thunder fact came back as fear of the dark. A separate
  3,000-round simulated run checked recall behaviour at scale.
  If injection does not appear, check the browser console for
  `[Keepcore]` warnings and your ST version.

## License

MIT, same as Keepcore Memory Lite. The full edition is sold under a
separate commercial license and is not included here.
