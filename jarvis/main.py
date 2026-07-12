"""Composition root di JARVIS.

È l'UNICO modulo che nomina le classi concrete. Legge `config.yaml`, istanzia le
implementazioni indicate (import lazy, così una dipendenza mancante non blocca le
altre modalità) e le inietta nell'Orchestrator.

Uso:
    python -m jarvis.main                     # usa ./config.yaml
    python -m jarvis.main --config path.yaml  # config alternativa (es. config.stub.yaml)

Cambiare motore STT/TTS/wakeword/vision si fa QUI o in config.yaml: il Core non cambia.
"""
from __future__ import annotations

import argparse
import os

from jarvis.core.event_bus import EventBus
from jarvis.core.orchestrator import Orchestrator
from jarvis.greeting.random_greeting import RandomGreetingProvider
from jarvis.utils.config import Config
from jarvis.utils.logging import get_logger, setup_logging

log = get_logger("main")


# ---------------------------------------------------------------------------
# Factory: mappano una stringa `impl` di config alla classe concreta (lazy import).
# ---------------------------------------------------------------------------
def build_capture(cfg: Config, mic_service):
    impl = cfg.get("stt.capture_impl", "stub")
    if impl == "real":
        from jarvis.stt.capture import VadAudioCapture

        return VadAudioCapture(
            mic_service,
            aggressiveness=int(cfg.get("stt.vad_aggressiveness", 2)),
        )
    from jarvis.stt.stub_stt import StubAudioCapture

    return StubAudioCapture()


def build_stt(cfg: Config):
    impl = cfg.get("stt.impl", "stub")
    if impl == "vosk":
        from jarvis.stt.vosk_stt import VoskSTT

        return VoskSTT(model_path=cfg.get("stt.model_path", "models/vosk-it"),
                       sample_rate=int(cfg.get("audio.sample_rate", 16000)))
    from jarvis.stt.stub_stt import StubSTT

    return StubSTT(fixed_text=cfg.get("stt.stub_text", "che ore sono"))


# Provider LLM disponibili: nome di config -> classe concreta (import lazy).
_PROVIDERS = {
    "anthropic": ("jarvis.brain.providers.anthropic_provider", "AnthropicProvider"),
    "gemini": ("jarvis.brain.providers.gemini_provider", "GeminiProvider"),
    "local": ("jarvis.brain.providers.local_provider", "LocalProvider"),
}


def build_provider(cfg: Config):
    """Costruisce l'`LLMProvider` scelto in `brain.provider`.

    Il modello: `brain.model` se valorizzato, altrimenti il default del provider.
    La chiave API: `brain.api_key` se valorizzata, altrimenti la env del provider
    (ANTHROPIC_API_KEY / GEMINI_API_KEY). Il provider 'local' di norma non ne serve.
    """
    import importlib

    name = (cfg.get("brain.provider", "anthropic") or "anthropic").lower()
    if name not in _PROVIDERS:
        log.warning("Provider LLM sconosciuto: %r — uso 'anthropic'.", name)
        name = "anthropic"

    module_name, class_name = _PROVIDERS[name]
    provider_cls = getattr(importlib.import_module(module_name), class_name)
    info = provider_cls.INFO

    model = cfg.get("brain.model") or info.default_model
    api_key = cfg.get("brain.api_key") or (os.environ.get(info.env_key, "") if info.env_key else "")
    max_tokens = int(cfg.get("brain.max_tokens", 300))
    log.info("Provider LLM: %s (model=%s)", name, model)

    if name == "local":
        return provider_cls(
            model=model,
            base_url=cfg.get("brain.base_url", "http://localhost:11434/v1"),
            api_key=api_key,
            max_tokens=max_tokens,
        )
    return provider_cls(api_key=api_key, model=model, max_tokens=max_tokens)


def build_brain(cfg: Config):
    impl = cfg.get("brain.impl", "echo")
    if impl == "remote_api":
        from jarvis.brain.remote_api_brain import RemoteApiBrain
        from jarvis.brain.skill_registry import SkillRegistry
        from jarvis.brain.skills.time_skill import TimeSkill
        from jarvis.brain.skills.example_skill import ExampleSkill

        registry = SkillRegistry([TimeSkill(), ExampleSkill()])
        return RemoteApiBrain(
            provider=build_provider(cfg),
            system_prompt=cfg.get("brain.system_prompt", ""),
            registry=registry,
        )
    from jarvis.brain.echo_brain import EchoBrain

    return EchoBrain()


def build_tts(cfg: Config):
    impl = cfg.get("tts.impl", "stub")
    if impl == "piper":
        from jarvis.tts.piper_tts import PiperTTS

        return PiperTTS(
            binary=cfg.get("tts.binary", "piper"),
            voice=cfg.get("tts.voice", "models/it_IT-paola-medium.onnx"),
        )
    from jarvis.tts.stub_tts import StubTTS

    return StubTTS()


def build_output(cfg: Config):
    impl = cfg.get("tts.output_impl", "stub")
    if impl == "real":
        from jarvis.tts.audio_output import AlsaAudioOutput

        return AlsaAudioOutput(device=cfg.get("audio.output_device", "default"))
    from jarvis.tts.stub_tts import StubAudioOutput

    return StubAudioOutput(simulate_realtime=bool(cfg.get("tts.stub_realtime", False)))


def build_sources(cfg: Config, mic_service, camera_service):
    """Costruisce la lista di ActivationSource dalla config.

    Ogni voce che fallisce l'import (dipendenza mancante) viene saltata con warning,
    così il sistema parte comunque con le sorgenti disponibili.
    """
    sources = []
    for entry in cfg.get("sources", []) or []:
        stype = entry.get("type")
        try:
            if stype == "console":
                from jarvis.activation.console import ConsoleActivationSource

                sources.append(ConsoleActivationSource(entry.get("name", "console")))
            elif stype == "wake_word":
                from jarvis.activation.wake_word import WakeWordSource

                sources.append(WakeWordSource(
                    mic_service,
                    model=entry.get("model", "hey_jarvis"),
                    threshold=float(entry.get("threshold", 0.5)),
                ))
            elif stype == "hand_wave":
                from jarvis.activation.hand_wave import HandWaveSource
                from jarvis.perception.gestures.wave_detector import WaveGestureDetector

                detector = WaveGestureDetector(
                    min_reversals=int(entry.get("min_reversals", 3)),
                    window_s=float(entry.get("window_s", 1.5)),
                    min_amplitude=float(entry.get("min_amplitude", 0.06)),
                )
                sources.append(HandWaveSource(
                    camera_service, detector,
                    cooldown_s=float(entry.get("cooldown_s", 5.0)),
                ))
            elif stype == "button":
                from jarvis.activation.button import ButtonSource

                sources.append(ButtonSource(pin=int(entry.get("pin", 17))))
            else:
                log.warning("Tipo sorgente sconosciuto: %r (saltata)", stype)
        except Exception as exc:
            log.warning("Sorgente '%s' non disponibile (%s) — saltata.", stype, exc)
    return sources


def needs_microphone(cfg: Config) -> bool:
    if cfg.get("stt.capture_impl", "stub") == "real":
        return True
    return any((e or {}).get("type") == "wake_word" for e in (cfg.get("sources", []) or []))


def needs_camera(cfg: Config) -> bool:
    return any((e or {}).get("type") == "hand_wave" for e in (cfg.get("sources", []) or []))


# ---------------------------------------------------------------------------
def build_orchestrator(cfg: Config) -> Orchestrator:
    bus = EventBus()

    mic_service = None
    if needs_microphone(cfg):
        try:
            from jarvis.services.microphone_service import MicrophoneService

            mic_service = MicrophoneService(
                device=cfg.get("audio.mic_device", "default"),
                sample_rate=int(cfg.get("audio.sample_rate", 16000)),
                block_ms=int(cfg.get("audio.block_ms", 30)),
            )
            mic_service.start()
        except Exception as exc:
            log.warning("MicrophoneService non disponibile (%s). Wake word/cattura reale disabilitati.", exc)
            mic_service = None

    camera_service = None
    if needs_camera(cfg):
        try:
            from jarvis.services.camera_service import CameraService

            camera_service = CameraService(
                device=cfg.get("video.device", "/dev/video0"),
                width=int(cfg.get("video.width", 320)),
                height=int(cfg.get("video.height", 240)),
                fps=int(cfg.get("video.fps", 12)),
            )
            camera_service.start()
        except Exception as exc:
            log.warning("CameraService non disponibile (%s). Hand wave disabilitato.", exc)
            camera_service = None

    sources = build_sources(cfg, mic_service, camera_service)
    if not sources:
        log.warning("Nessuna ActivationSource attiva! Aggiungine una in config.yaml (es. type: console).")

    orch = Orchestrator(
        sources=sources,
        capture=build_capture(cfg, mic_service),
        stt=build_stt(cfg),
        brain=build_brain(cfg),
        tts=build_tts(cfg),
        output=build_output(cfg),
        greeter=RandomGreetingProvider(
            pool=cfg.get("greetings"),
            use_time_of_day=bool(cfg.get("greeting.use_time_of_day", False)),
        ),
        bus=bus,
        silence_timeout_s=float(cfg.get("audio.silence_timeout_s", 3.0)),
    )
    return orch


def apply_cli_overrides(cfg: Config, args) -> None:
    """Applica gli override da riga di comando SOPRA la config (hanno la precedenza).

    Comodo per cambiare motore/modello al volo senza editare `config.yaml`:
        python -m jarvis.main --provider gemini
        python -m jarvis.main --provider local --model qwen2.5:7b
        python -m jarvis.main --provider anthropic --model claude-haiku-4-5-20251001
    """
    if args.brain:
        cfg.set("brain.impl", args.brain)
    if args.provider:
        cfg.set("brain.provider", args.provider)
        # cambiando provider senza specificare --model, si usa il default del provider
        if not args.model:
            cfg.set("brain.model", "")
    if args.model:
        cfg.set("brain.model", args.model)
    if args.base_url:
        cfg.set("brain.base_url", args.base_url)


def main() -> None:
    parser = argparse.ArgumentParser(description="JARVIS voice assistant")
    parser.add_argument("--config", default="config.yaml", help="percorso del file di configurazione")
    parser.add_argument("--brain", choices=["remote_api", "echo"],
                        help="override brain.impl (remote_api = LLM ; echo = stub locale)")
    parser.add_argument("--provider", choices=["anthropic", "gemini", "local"],
                        help="override brain.provider (motore LLM)")
    parser.add_argument("--model", help="override brain.model (vuoto = default del provider)")
    parser.add_argument("--base-url", dest="base_url",
                        help="override brain.base_url (solo provider 'local', es. Ollama)")
    args = parser.parse_args()

    cfg = Config.load(args.config)
    apply_cli_overrides(cfg, args)
    setup_logging(cfg.get("log_level", "INFO"))
    log.info("Config caricata da %s", args.config)

    orch = build_orchestrator(cfg)
    orch.run()


if __name__ == "__main__":
    main()
