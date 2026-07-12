# 2026-07-12 — Brain modulare: provider LLM intercambiabili (Gemini / Anthropic / locale)

Sessione breve e mirata. L'utente non ha (ancora) una chiave Anthropic ma ha una chiave
**Gemini**, e in futuro vuole usare un **agente AI in locale**. Richiesta: rendere il
Brain modulare rispetto al motore LLM, con selezione anche da **argomento CLI**.

## Cosa fatto
- Introdotta l'astrazione **`LLMProvider`** (`jarvis/brain/providers/base.py`):
  `generate(system, prompt) -> str` + `ProviderInfo{name, default_model, env_key, needs_key}`.
- Tre provider concreti in `jarvis/brain/providers/`:
  - `anthropic_provider.py` — Messages API (`x-api-key`, `anthropic-version`). Default `claude-haiku-4-5-20251001`, env `ANTHROPIC_API_KEY`.
  - `gemini_provider.py` — `generateContent` (`x-goog-api-key`, `systemInstruction`+`contents`). Default `gemini-2.0-flash`, env `GEMINI_API_KEY`.
  - `local_provider.py` — endpoint **OpenAI-compatibile** (`/chat/completions`) per Ollama/llama.cpp/LM Studio/vLLM. Default model `llama3.1`, `base_url` default Ollama `http://localhost:11434/v1`, chiave opzionale (`needs_key=False`), timeout 120s (modelli locali lenti su Pi).
- **`RemoteApiBrain` refactorizzato**: ora è agnostico al motore. Mantiene lo skill-routing
  e delega la generazione al `provider` iniettato. Costruttore cambiato da
  `(api_key, model, ...)` a `(provider, system_prompt, registry)`.
- **`main.py`**: nuova factory `build_provider(cfg)` (dict `_PROVIDERS` nome→classe, import
  lazy via importlib; model = `brain.model` o default del provider; chiave = `brain.api_key`
  o env del provider). `build_brain` usa `build_provider`.
- **Override da CLI** (`apply_cli_overrides`): `--brain`, `--provider`, `--model`, `--base-url`.
  Regola utile: `--provider X` senza `--model` azzera `brain.model` → si usa il default di X
  (così cambiare provider da CLI "funziona e basta").
- **`Config.set(dotted_key, value)`** aggiunto per applicare gli override sopra lo YAML.
- **`config.yaml`**: sezione `brain` resa neutra. Default `provider: gemini`, `model: ""`
  (= default provider), `api_key: ""` (= env del provider), `base_url` per il locale.
- Docs: README (tabella provider + esempi CLI), DEPENDENCIES aggiornati.

## Scelte architetturali (e perché)
- **Strategia provider separata dal Brain**: il Brain fa conversazione/skill-routing; il
  provider fa solo la chiamata HTTP. Aggiungere un motore = 1 file + 1 riga in `_PROVIDERS`,
  Core e Brain invariati (DIP/OCP). Coerente con §13 della specifica.
- **Tutti i provider via REST con `httpx`** (già installato): nessun SDK aggiuntivo, nessun
  wheel nuovo da far girare su Pi/3.13. Il provider locale parla OpenAI-compat, che è lo
  standard de-facto degli agenti locali → copre il caso futuro senza altro codice.
- Il nome `RemoteApiBrain` e `brain.impl: remote_api` restano per compatibilità, anche se ora
  "remote" può essere pure `local`. Non rinominato per non toccare config/handoff esistenti.

## Cosa ha funzionato / cosa NO
- ✅ Smoke test: `build_provider` costruisce Anthropic/Gemini/Local con i default giusti;
  `--provider`/`--model`/`--brain` applicati correttamente; `build_brain` → `RemoteApiBrain`,
  `--brain echo` → `EchoBrain`.
- ⏳ **Nessuna chiave in ambiente** (`GEMINI_API_KEY`/`ANTHROPIC_API_KEY` assenti): il path
  `generate()` reale NON è stato testato end-to-end. Da provare quando l'utente esporta la
  chiave. Endpoint/campi Gemini scritti da spec REST v1beta — da confermare al primo giro.

## Aperto / prossimi passi
- [ ] `export GEMINI_API_KEY=...` e primo giro reale: `python -m jarvis.main` (provider gemini di default).
- [ ] (Futuro) agente locale: avviare Ollama, `python -m jarvis.main --provider local --model <nome>`.
- [ ] Restano i task del bootstrap: test hardware completo ("JARVIS"/wave), permessi device
      (`audio`/`video`), taratura soglie. Vedi `2026-07-11-bootstrap-scheletro-e-pipeline.md`.
