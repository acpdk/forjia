# Local AI feature sheet: <game name>

Copy to `docs/local-ai.md`. One block per request the game sends to the model.

## Model

- File: `<model>.gguf`, quantisation `Q4_K_M`, size `<MB>`
- Licence: `<licence>`, file shipped at `<path>`; notices: `<none or list>`
- Integration: `<NobodyWho | LLMUnity | llama.cpp>` `<version>`, licence `<licence>`
- Threads: 2. GPU layers: 0. Context: `<tokens>`. Timeout: 3 s.
- Minimum to enable: 16 GB RAM, 6 logical cores. Download: separate, hash `<sha256>`.

## Requests

### <request id, for example tavern.rumour>

- Who and when: `<speaker, trigger>`
- Prompt: `<system prompt and the facts the code passes in>`
- Grammar: `<GBNF or the list of choices>`
- Token cap: `<40 bark | 80 line>`
- Never decides: `<quest state, prices, rewards, anything saved>`
- Filter: `<word list file>`, length cap `<characters>`
- Fallback: `<line ids from the dialogue table>`
- Examples checked: `<5 prompts per language and the date they passed>`

## Disclosure

- Store text: `<what the model writes, where it shows>`
- Guardrails: grammar, token cap, word filter, written fallback, off switch.
