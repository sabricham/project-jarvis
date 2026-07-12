# JARVIS — Specifica architetturale (contratto di progettazione)

> Riproduzione pulita della specifica originale. Ciò che è **vincolante** sono le
> interfacce, il flusso a stati e i punti di estensione. Le implementazioni concrete
> (STT, TTS, wake word, ecc.) sono raccomandazioni, sostituibili dietro le interfacce.
> Il mapping su codice è in [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Sintesi

JARVIS è un assistente vocale che:
1. resta in ascolto passivo finché una *sorgente di attivazione* non lo attiva
   (wake word "JARVIS" dal microfono USB, oppure hand wave dalla webcam);
2. all'attivazione pronuncia un **saluto diverso ogni volta**;
3. cattura l'audio e si ferma dopo **3 secondi di silenzio**;
4. trascrive l'audio (STT);
5. passa il testo al **Brain** (core cognitivo, per ora API LLM esterna), che può
   rispondere o invocare una **Skill**;
6. sintetizza la risposta (TTS) e la riproduce sul jack 3.5 mm;
7. torna in ascolto passivo.

**Il Core (Orchestrator) non conosce le implementazioni concrete.** Dipende solo da
interfacce astratte, cablate al primo avvio in un unico *composition root* (`main.py`).

## 2. Interfacce (contratti vincolanti)

Sono l'ossatura del progetto e vivono in `jarvis/interfaces/`:

- `ActivationSource` — `name`, `start(on_activation)`, `pause()`, `resume()`, `stop()`.
  Qualsiasi cosa possa richiedere l'inizio di una conversazione (wake word, wave,
  pulsante, app, sensore).
- `AudioCapture` — `capture_until_silence(silence_timeout_s=3.0) -> AudioBuffer`.
- `SpeechToText` — `transcribe(audio) -> str`.
- `Brain` — `process(Interaction) -> Reply` (con `Interaction{prompt, context}` e
  `Reply{text, skill_used}`).
- `TextToSpeech` — `synthesize(text) -> AudioBuffer`.
- `AudioOutput` — `play(audio)`.
- `GreetingProvider` — `next_greeting(context) -> str` (diverso ad ogni attivazione).
- `Skill` — `name`, `can_handle(intent, entities) -> bool`, `execute(...) -> str`.
- `GestureDetector` — `process_frame(frame) -> bool`.

## 3. Core: EventBus e macchina a stati

**EventBus**: pub/sub sincrono. Eventi principali: `ActivationRequested`,
`GreetingSpoken`, `CaptureStarted`, `TranscriptReady`, `ThinkingStarted`, `ReplyReady`,
`SpeechFinished`, `ReturnedToIdle`.

**Stati**:
```
IDLE → GREETING → CAPTURING → THINKING → RESPONDING → IDLE
```
- In IDLE tutte le sorgenti sono attive.
- Guard/debounce: se lo stato non è IDLE, l'attivazione è ignorata.
- Durante GREETING…RESPONDING le sorgenti sono in `pause()` (niente auto-trigger).

## 4. Microfono condiviso (§ delicato)

Un `MicrophoneService` è l'**unico proprietario** dello stream del mic. Wake word e
cattura non aprono il device: leggono i frame dal servizio. Analogo `CameraService` per
la webcam.

## 5. Componenti concreti raccomandati

| Ruolo | Implementazione consigliata (Pi 4) | Alternative |
|---|---|---|
| Cattura + VAD | `arecord` + `webrtcvad` (silenzio 3 s) | fallback VAD a energia |
| STT | **Vosk** (IT, leggero, offline) | faster-whisper |
| Brain | `RemoteApiBrain` → API Claude | LLM locale futuro |
| TTS | **Piper** (locale, voci IT) | TTS API |
| Output | `aplay` verso il jack | — |
| Wake word | **openWakeWord** ("hey jarvis") | Porcupine |
| Hand wave | **OpenCV** (moto + oscillazione orizzontale) | MediaPipe |
| Saluto | `RandomGreetingProvider` | LLM-generated |

## 6. Struttura del progetto

Vedi `jarvis/` (interfaces, core, services, activation, perception, stt, brain, tts,
greeting, utils) e `main.py` come composition root. Dettaglio in
[ARCHITECTURE.md](ARCHITECTURE.md) §2.

## 7. Roadmap (per fasi verificabili)

1. Scheletro (interfacce + EventBus + Orchestrator + stub) — valida il flusso.
2. Audio I/O reale (mic service, cattura+VAD, Piper, output jack).
3. STT reale (Vosk).
4. Brain (API Claude) + Skill.
5. Wake word.
6. Vision (camera + wave detector) + saluto variabile.
7. Skill registry + prima skill.
8. Estensioni (pulsante GPIO, gesture, face-ID, brain locale).

## 8. Criteri di accettazione

- Wake word **e** hand wave attivano lo stesso flusso.
- Ogni attivazione → saluto diverso dal precedente.
- Cattura arrestata dopo 3 s di silenzio.
- Prompt trascritto → Brain → risposta sul jack.
- Durante il parlato le sorgenti sono in pausa.
- Aggiungere `ButtonSource`/`Skill` non tocca `core/orchestrator.py`.
- Cambiare TTS/STT si fa solo in `config.yaml`/`main.py`.
