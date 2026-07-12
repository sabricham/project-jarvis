# JARVIS — Assistente vocale modulare (Raspberry Pi 4)

Assistente vocale estensibile e SOLID-oriented. Resta in ascolto passivo, si attiva su
**wake word "JARVIS"** o **saluto della mano** (webcam), saluta in modo diverso ogni
volta, cattura l'audio (stop dopo 3 s di silenzio), lo trascrive, lo passa al **Brain**
(LLM esterno), sintetizza la risposta e la riproduce sul jack 3.5 mm.

Il principio centrale: **il Core (Orchestrator) dipende solo da interfacce astratte**.
Aggiungere una sorgente di attivazione, una skill o cambiare motore STT/TTS non richiede
di toccare il Core — basta implementare un'interfaccia e cablarla in `main.py`.

## Flusso

```
IDLE ─(wake word | hand wave)─► GREETING ─► CAPTURING ─► THINKING ─► RESPONDING ─► IDLE
```

## Avvio rapido

```bash
./setup.sh                                  # crea venv, installa deps, scarica modelli
source .venv/bin/activate

# Test della macchina a stati SENZA hardware (premi INVIO per attivare):
python -m jarvis.main --config config.stub.yaml

# Esecuzione reale (hardware collegato). Il Brain usa un provider LLM a scelta:
export GEMINI_API_KEY=...            # provider di default (config.yaml: provider: gemini)
python -m jarvis.main

# Cambiare motore LLM al volo, senza editare config.yaml:
python -m jarvis.main --provider anthropic     # richiede ANTHROPIC_API_KEY
python -m jarvis.main --provider gemini         # richiede GEMINI_API_KEY
python -m jarvis.main --provider local --model llama3.1   # agente locale (Ollama, ecc.)
```

### Brain modulare (provider LLM)

Il Brain è agnostico rispetto al motore: la generazione è delegata a un `LLMProvider`
intercambiabile. Si sceglie in `config.yaml` (`brain.provider`) **o** da CLI (`--provider`):

| Provider | `provider:` | Chiave (env) | Default model | Note |
|---|---|---|---|---|
| Google Gemini | `gemini` | `GEMINI_API_KEY` | `gemini-2.0-flash` | default attuale |
| Anthropic Claude | `anthropic` | `ANTHROPIC_API_KEY` | `claude-haiku-4-5-20251001` | |
| Locale (OpenAI-compat) | `local` | — | `llama3.1` | Ollama/llama.cpp/LM Studio via `brain.base_url` |

Aggiungere un provider = un file in [jarvis/brain/providers/](jarvis/brain/providers/) +
una riga in `main._PROVIDERS`. Il Core e il Brain non cambiano (DIP).

## Struttura

```
jarvis/          # sorgente (interfacce, core, servizi, implementazioni concrete)
config.yaml      # target reale (device audio/video, modello LLM, soglie, saluti)
config.stub.yaml # test headless senza hardware
docs/            # architettura, hardware, dipendenze  ← inizia da docs/ARCHITECTURE.md
.claude/skills/  # skill "jarvis-handoff" (workflow di lavoro sul progetto)
.claude/history/ # recap di sessione (handoff)
```

## Documentazione

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — mapping design→codice, macchina a stati, SOLID
- [docs/HARDWARE.md](docs/HARDWARE.md) — device ALSA/V4L2, come forzare l'uscita sul jack
- [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) — scelte librerie, fallback, note Python 3.13/aarch64

## Criteri di accettazione (§14 della specifica)

- [x] Wake word **e** hand wave attivano lo stesso flusso
- [x] Ogni attivazione produce un saluto diverso dal precedente
- [x] La cattura si arresta dopo 3 s di silenzio
- [x] Il prompt trascritto raggiunge il Brain e la risposta è riprodotta sul jack
- [x] Durante il parlato le sorgenti sono in pausa (nessun auto-trigger)
- [x] Aggiungere una `ButtonSource`/`Skill` non richiede modifiche a `core/orchestrator.py`
- [x] Cambiare TTS/STT si fa modificando solo `config.yaml`/`main.py`
