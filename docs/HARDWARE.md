# Hardware e device

Setup rilevato su questo Raspberry Pi 4 (aarch64, Raspberry Pi OS 64-bit).

## Dispositivi

| Componente | Collegamento | Enumerazione | Config (`config.yaml`) |
|---|---|---|---|
| Webcam Aukey (USB) — **mic** | USB | ALSA `CARD=PC-LM1E` (`PCLM1E`) | `audio.mic_device: plughw:CARD=PCLM1E,DEV=0` |
| Webcam Aukey (USB) — **video** | USB | `/dev/video0` (UVC/MJPG) | `video.device: /dev/video0` |
| Speaker / cuffie | Jack 3.5 mm | ALSA `CARD=Headphones` (bcm2835) | `audio.output_device: plughw:CARD=Headphones,DEV=0` |
| *(futuro)* Pulsante | GPIO BCM17 (pin 11) + GND (pin 9) | `gpiozero`/`lgpio`, pull-up interno | `sources: - type: button` |

Il mic e l'uscita jack sono **schede ALSA distinte**: full-duplex naturale, nessun
conflitto tra input e output.

> ⚠️ **Usa i nomi ALSA, non i numeri di card.** I device USB cambiano numero tra i
> riavvii (es. il mic è stato `card 3` e poi `card 2`). `plughw:CARD=PCLM1E,DEV=0` punta
> sempre al device giusto. Trova il nome (tra parentesi in `arecord -l`/`aplay -l`) e
> usalo in `config.yaml`. Verifica: `arecord -D plughw:CARD=PCLM1E,DEV=0 -f S16_LE -r 16000 -c1 -d1 /tmp/t.wav`.

## Comandi di analisi (rieseguibili)

```bash
arecord -l                                  # scheda/device del mic USB  → card 3
aplay -l                                    # conferma uscita jack        → card 0
v4l2-ctl --list-devices                     # trova /dev/videoN della webcam
v4l2-ctl -d /dev/video0 --list-formats-ext  # risoluzioni e fps (MJPG 640x480@30 → downscale 320x240)
```

## Forzare l'uscita audio sul jack

Di default il Pi può dirottare l'audio su HDMI. Forzare l'uscita analogica:

```bash
sudo raspi-config    # System Options → Audio → Headphones
```

In JARVIS l'output è comunque esplicito: `AlsaAudioOutput` usa `aplay -D plughw:0,0`,
quindi punta al jack a prescindere dal default di sistema.

## Verifiche rapide

```bash
# Uscita: deve suonare dal jack
speaker-test -D plughw:0,0 -c2 -twav -l1

# Ingresso: registra 3 s dal mic USB e riascolta
arecord -D plughw:3,0 -f S16_LE -r 16000 -c1 -d 3 /tmp/t.wav && aplay -D plughw:0,0 /tmp/t.wav

# Permessi device (l'utente deve essere nei gruppi 'audio' e 'video')
groups | tr ' ' '\n' | grep -E 'audio|video' || echo "AGGIUNGI: sudo usermod -aG audio,video $USER (poi ri-login)"
```
