# 2026-07-11 — Bootstrap: scheletro completo e pipeline

Prima sessione. Costruito l'intero progetto JARVIS da zero (repo era vuoto) secondo la
specifica in `docs/JARVIS_architettura.md`.

## Cosa fatto
- Struttura completa `jarvis/` (interfaces, core, services, activation, perception, stt,
  brain, tts, greeting, utils) + `main.py` composition root config-driven.
- **Core**: EventBus (pub/sub sincrono), `State`/`ConversationContext`, `Orchestrator`
  (macchina a stati IDLE→GREETING→CAPTURING→THINKING→RESPONDING→IDLE con guard/debounce
  sotto lock e pause/resume delle sorgenti).
- **Interfacce** (§4 spec) tutte implementate come ABC.
- **Servizi condivisi**: `MicrophoneService` (proprietario unico del mic via `arecord`,
  fan-out a code), `CameraService` (webcam via OpenCV).
- **Implementazioni concrete**: `VadAudioCapture` (webrtcvad + fallback energia),
  `VoskSTT`, `RemoteApiBrain` (API Claude via httpx) + `SkillRegistry` + `TimeSkill`/
  `ExampleSkill`, `PiperTTS`, `AlsaAudioOutput` (jack via `aplay`), `RandomGreetingProvider`,
  `WakeWordSource` (openWakeWord), `WaveGestureDetector` (OpenCV) + `HandWaveSource`,
  `ButtonSource` (GPIO, estensione §11.1), `ConsoleActivationSource` (debug).
- **Stub** per ogni ruolo → `config.stub.yaml` valida il flusso senza hardware.
- Docs (`ARCHITECTURE`, `HARDWARE`, `DEPENDENCIES`, copia pulita della spec), README,
  `requirements.txt`, `setup.sh`, skill `.claude/skills/jarvis-handoff`.

## Scelte architetturali (e perché)
- **Audio I/O via subprocess ALSA** (`arecord`/`aplay`), non sounddevice/PyAudio:
  accettano i nomi `plughw:X,Y` della config e non dipendono da wheel nativi fragili su
  Pi/3.13. Un solo `arecord` possiede il mic e distribuisce i frame (no contesa §6).
- **Vision con OpenCV** (frame differencing + centroide del movimento + conteggio
  inversioni orizzontali), non MediaPipe: evita il rischio wheel su aarch64/3.13.
- **STT = Vosk**, **Brain = Claude API (httpx)** con default `claude-haiku-4-5` (latenza).
- Ogni componente rischioso ha **fallback + stub selezionabile da `config.yaml`** (chiave
  `impl:`), così il Core non cambia mai e il sistema parte anche con deps mancanti.
- Brain instrada prima verso le Skill (matching parole chiave), poi all'LLM.

## Cosa ha funzionato / cosa NO (dipendenze, hardware) — Python 3.13.5 aarch64
- OK: `pyyaml`, `numpy`, `httpx`, `vosk`, `opencv-python-headless`, `openwakeword` (v0.4.0,
  onnxruntime CPU OK). Binari `arecord`/`aplay` presenti.
- **NO: `webrtcvad`** — build wheel fallita (manca toolchain/header). NON riprovare senza
  prima `sudo apt install build-essential python3-dev`. Coperto dal **VAD a energia**.
- **openWakeWord 0.4.0**: l'API NON è `Model(wakeword_models=[nomi])` (dà errore
  `AudioFeatures ... wakeword_models`), ma `Model(wakeword_model_paths=[percorsi])`. I
  modelli pre-addestrati (incl. `hey_jarvis`) sono **inclusi nel pacchetto, niente
  download**. `download_models` non esiste in questa versione. → `WakeWordSource` carica
  `Model()` e filtra lo score sul nome `hey_jarvis` (altrimenti "alexa"/"hey_mycroft"/timer
  attiverebbero JARVIS). Bug risolto nel wave detector: `cv2.moments(binaryImage=True)`
  restituisce il CONTEGGIO pixel (non ×255) — il controllo area andava corretto.
- **Piper (TTS)**: binario NON installato. Fino ad allora usare `tts.impl: stub`.
  Da provare: `pip install piper-tts` o binario arm64 dalle release.

## Verificato (senza hardware)
- Macchina a stati end-to-end (stub): saluti diversi, guard/debounce, ritorno a IDLE.
- Entrypoint reale `python -m jarvis.main --config config.stub.yaml`.
- Skill routing (`che ore sono`→time, `chi sei`→about), AudioBuffer WAV round-trip,
  WaveGestureDetector (rileva il saluto, ignora il movimento monotono),
  openWakeWord `predict()` e filtro score.

## Aggiornamento (stessa sessione, 2026-07-12) — install mancanti + verifica finale
- **webrtcvad**: risolto con `webrtcvad-wheels` (wheel precompilato, no sudo) → VAD REALE
  attivo (`_WebrtcVad`). requirements.txt/setup.sh aggiornati. NON usare `webrtcvad` puro.
- **Piper TTS**: `pip install piper-tts` → **1.4.2** (rewrite). Attenzione: `-m/--model`
  vuole un PERCORSO `.onnx` (non un nome) e **NON scrive su stdout** se ometti `-f`
  (`--output_file -` crea un file "-"). → `PiperTTS` riscritto per usare un **file
  temporaneo** con `-f` e rileggerlo. Voce scaricata:
  `python -m piper.download_voices it_IT-paola-medium --data-dir models` → 63 MB in `models/`.
  Sintesi + **riproduzione reale sul jack CONFERMATA**.
- **Vosk IT** scaricato (`models/vosk-it`, 47 MB) — `VoskSTT` carica il modello OK.
- **Device ALSA — nomi stabili**: il mic USB è passato da `card 3` a `card 2` tra i
  riavvii! → `config.yaml` ora usa `plughw:CARD=PCLM1E,DEV=0` e
  `plughw:CARD=Headphones,DEV=0` (stabili). MicrophoneService reale verificato (59 frame/2s).
- **Verifica finale**: tutte le librerie, binari, modelli, componenti reali e hardware
  audio/video ✅. Unico da fornire: `ANTHROPIC_API_KEY`.

## Aperto / prossimi passi
- [ ] Impostare `ANTHROPIC_API_KEY` e provare il Brain end-to-end.
- [ ] Primo test hardware completo con `config.yaml`: dire "JARVIS" e salutare con la
      mano → deve partire lo stesso flusso; ogni volta saluto diverso.
- [ ] Verificare permessi device (`groups` deve includere `audio`, `video`).
- [ ] Tarare soglie sul campo: `wakeword.threshold`, `vision.min_amplitude`/`min_reversals`,
      `audio.vad_aggressiveness`, `audio.silence_timeout_s`.
- [ ] (Opzionale) valutare `it_IT-riccardo-x_low` se serve una voce più veloce.
