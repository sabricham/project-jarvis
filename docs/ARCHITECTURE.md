# Architettura — mapping design → codice

> La specifica di progettazione originale (il *contratto*) è `docs/JARVIS_architettura.md`.
> Questo documento spiega **come** quel contratto è realizzato nel codice.

## 1. Principio guida (DIP)

L'`Orchestrator` (`jarvis/core/orchestrator.py`) è il Core. Dipende **solo** dalle
interfacce astratte in `jarvis/interfaces/`. Non nomina mai una classe concreta. Le
concrete sono istanziate e iniettate nel *composition root* `jarvis/main.py`, l'unico
posto che le nomina, guidato da `config.yaml`.

## 2. Componenti e file

```
                         ┌─────────────────────────────┐
                         │        ORCHESTRATOR          │  core/orchestrator.py
                         │  (macchina a stati, Core)    │  — dipende da interfacce
                         └───────────────┬─────────────┘
        ┌───────────────┬───────────────┼───────────────┬─────────────────┐
        ▼               ▼               ▼               ▼                 ▼
 ActivationSource   AudioCapture     Brain          TextToSpeech      GreetingProvider
 (lista)          + SpeechToText  (+ Skills)      + AudioOutput      (RandomGreeting)
   │  wake_word.py    capture.py     remote_api_brain.py  piper_tts.py   random_greeting.py
   │  hand_wave.py    vosk_stt.py    skill_registry.py    audio_output.py
   │  console.py                     skills/*.py
   │  button.py
   ▼
 Servizi condivisi (proprietari unici dei device):
   • MicrophoneService  services/microphone_service.py  (mic USB, via arecord)
   • CameraService      services/camera_service.py       (webcam, via OpenCV)
   • EventBus           core/event_bus.py                (pub/sub sincrono)
```

| Ruolo | Interfaccia (`interfaces/`) | Implementazioni (`impl` in config) |
|---|---|---|
| Attivazione | `ActivationSource` | `wake_word` · `hand_wave` · `console` · `button` |
| Cattura audio | `AudioCapture` | `real` (VAD) · `stub` |
| STT | `SpeechToText` | `vosk` · `stub` |
| Brain | `Brain` | `remote_api` (Claude) · `echo` (stub) |
| TTS | `TextToSpeech` | `piper` · `stub` |
| Output | `AudioOutput` | `real` (ALSA jack) · `stub` |
| Saluto | `GreetingProvider` | `RandomGreetingProvider` |
| Gesture | `GestureDetector` | `WaveGestureDetector` (OpenCV) |
| Skill | `Skill` | `TimeSkill` · `ExampleSkill` |

## 3. Macchina a stati (`core/state.py`, `core/orchestrator.py`)

```
IDLE ──(ActivationRequested)──► GREETING ──► CAPTURING ──► THINKING ──► RESPONDING ──► IDLE
  ▲                                                                                      │
  └──────────────────────────────────────────────────────────────────────────────────┘
```

- In **IDLE** tutte le `ActivationSource` sono attive.
- **Guard/debounce**: `_on_activation` prenota lo stato `GREETING` sotto lock; se lo
  stato non è `IDLE`, il nuovo trigger è ignorato (una wave mentre JARVIS parla non
  ri-triggera).
- Durante GREETING→RESPONDING le sorgenti sono in `pause()`; tornano in `resume()` nel
  `finally`, insieme al ritorno a IDLE (anche in caso di errore).
- Ogni transizione pubblica un evento sull'`EventBus` (logging/telemetria/futura dashboard).

## 4. Microfono condiviso (punto delicato §6)

Wake word **e** cattura usano lo stesso mic USB. Il `MicrophoneService` è l'**unico
proprietario** dello stream: apre `arecord` una sola volta e distribuisce i frame PCM
(16 kHz mono, blocchi da 30 ms) ai subscriber tramite code. `WakeWordSource` e
`VadAudioCapture` **leggono** da qui, non aprono il device → nessuna contesa.
`CameraService` è l'analogo per la webcam.

Scelta backend: `arecord`/`aplay` (subprocess ALSA) invece di sounddevice/PyAudio —
accettano direttamente i nomi `plughw:X,Y` della config e non dipendono da wheel nativi
fragili su Pi/Python 3.13.

## 5. Come rispetta SOLID

- **SRP** — ogni modulo una responsabilità (il servizio mic possiede il device; `VoskSTT`
  trascrive e basta).
- **OCP** — nuove sorgenti/skill si registrano via config, senza toccare l'Orchestrator.
- **LSP** — qualunque `TextToSpeech`/`Brain`/`SpeechToText` è sostituibile.
- **ISP** — interfacce piccole: il pulsante implementa solo `ActivationSource`.
- **DIP** — l'Orchestrator dipende da astrazioni; le concrete sono iniettate in `main.py`.

## 6. Punti di estensione (già previsti)

| Estensione | Cosa fare | Core cambia? |
|---|---|---|
| Pulsante GPIO | `ButtonSource` (già presente) → aggiungi a `sources` in config | No |
| Nuova gesture | nuovo `GestureDetector`; se attiva → nuova `ActivationSource` | No |
| Nuova capacità | nuova `Skill` registrata nel `SkillRegistry` | No |
| AI locale reale | nuovo `LocalLlmBrain(Brain)` al posto di `RemoteApiBrain` | No |
| Face-ID → saluto col nome | consumatore del `CameraService` che popola `context["user"]` | No |
| Cambio STT/TTS | nuova impl + una riga in `config.yaml`/`main.py` | No |
