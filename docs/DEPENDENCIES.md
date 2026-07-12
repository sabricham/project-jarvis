# Dipendenze — scelte, fallback, esiti reali

Ambiente: **Raspberry Pi 4 (aarch64) · Python 3.13.5 · venv con `--system-site-packages`**.
Ogni componente rischioso vive dietro un'interfaccia con fallback/stub, così la macchina
a stati è testabile end-to-end anche se una libreria non installa.

## Esiti installazione (verificati con `./setup.sh` — 2026-07-11)

| Pacchetto | Esito | Note |
|---|---|---|
| `pyyaml` | ✅ OK | config |
| `numpy` | ✅ OK | audio/vision |
| `httpx` | ✅ OK | Brain → provider LLM (Gemini/Anthropic/locale, tutti via REST) |
| `vosk` | ✅ OK | STT reale disponibile |
| `opencv-python-headless` | ✅ OK | wave detector reale disponibile |
| `openwakeword` | ✅ OK | **v0.4.0**; onnxruntime CPU funziona; modelli pre-addestrati inclusi (incl. `hey_jarvis`) |
| `webrtcvad` (puro) | ❌ FALLITO | nessun wheel aarch64/3.13 → prova a compilare, ma manca toolchain/header |
| `webrtcvad-wheels` | ✅ OK | **wheel precompilato**, fornisce lo stesso modulo `webrtcvad` → VAD reale attivo |
| Piper (binario) | ⛔ assente | non è un pacchetto pip standard qui; TTS reale richiede installazione (sotto) |
| `mediapipe` | — non tentato | usiamo OpenCV per il wave (evita il rischio wheel su aarch64/3.13) |

Binari ALSA `arecord`/`aplay`: **presenti**.

## Note per componente

### VAD — usare `webrtcvad-wheels`
Il pacchetto `webrtcvad` "puro" non ha wheel per aarch64/3.13 e prova a compilarsi →
fallisce (manca la toolchain). **Soluzione**: `pip install webrtcvad-wheels` (wheel
precompilato che espone lo stesso modulo `webrtcvad`) — già incluso in `setup.sh`/
`requirements.txt`. `VadAudioCapture` lo usa senza modifiche. Se anche quello mancasse,
scatta comunque il **fallback a energia (RMS)**.

### openWakeWord — API 0.4.0
La 0.4.0 usa `Model(wakeword_model_paths=[...])` (percorsi file), **non** `wakeword_models`
(nomi). `WakeWordSource` gestisce entrambi: se `wakeword.model` in config è un percorso
`.onnx/.tflite` lo carica; altrimenti carica i modelli pre-addestrati inclusi e **filtra
lo score sul nome** (`hey_jarvis`) per non attivarsi su altri wake word (alexa, ecc.).
I modelli sono già inclusi nel pacchetto: **nessun download necessario**. I warning
onnxruntime su CUDA/GPU sono innocui (gira su CPU).

### TTS — Piper (binario esterno)
Piper non è installato. Finché manca, usare `tts.impl: stub` (JARVIS stampa la risposta).
Per il TTS reale, una delle due:
```bash
pip install piper-tts        # espone la CLI `piper` (verifica su aarch64/3.13)
# oppure binario statico:
#   https://github.com/rhasspy/piper/releases  (arm64) → mettilo nel PATH
```
Poi scaricare una voce IT (`.onnx` + `.onnx.json`) in `models/`, es.
`it_IT-paola-medium`, da https://huggingface.co/rhasspy/piper-voices/tree/main/it/it_IT
e impostare `tts.voice` in `config.yaml`.

### Modelli (non nel repo)
- **Vosk IT**: `./setup.sh --models` scarica `vosk-model-small-it-0.22` in `models/vosk-it`.
- **Voce Piper IT**: download manuale (vedi sopistra).

## Matrice funzionale attuale (senza modelli scaricati)

| Funzione | Stato oggi | Per attivarla |
|---|---|---|
| Macchina a stati / EventBus | ✅ funziona | — |
| Wake word "JARVIS" | ✅ deps pronte | serve solo il mic (già collegato) |
| Hand wave (OpenCV) | ✅ funziona | serve solo la webcam (già collegata) |
| Cattura + VAD | ✅ (VAD a energia) | — |
| STT | ⏳ deps OK | `./setup.sh --models` (modello Vosk IT) |
| Brain (LLM, provider a scelta) | ✅ deps OK (solo `httpx`) | chiave del provider scelto: `GEMINI_API_KEY` (default) / `ANTHROPIC_API_KEY` / nessuna per `local` |
| TTS reale | ⛔ | installare Piper + voce IT (fino ad allora: `tts.impl: stub`) |
