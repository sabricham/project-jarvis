#!/usr/bin/env bash
# setup.sh — crea la venv, installa le dipendenze (registrando gli esiti) e
# (opzionale) scarica i modelli Vosk/Piper.
#
#   ./setup.sh            # venv + dipendenze pip
#   ./setup.sh --models   # anche download modelli Vosk IT + voce Piper (~80-100 MB)
#
# Le dipendenze ML su Pi/Python 3.13 possono non avere wheel: lo script NON si ferma
# se una fallisce — annota l'esito e prosegue. Il sistema resta usabile con gli stub
# e i fallback (vedi docs/DEPENDENCIES.md).
set -uo pipefail
cd "$(dirname "$0")"

VENV=.venv
PY=python3
MODELS_DIR=models
DOWNLOAD_MODELS=0
[[ "${1:-}" == "--models" ]] && DOWNLOAD_MODELS=1

echo "==> Creo la virtualenv ($VENV) con --system-site-packages"
$PY -m venv --system-site-packages "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --quiet --upgrade pip

# --- installa un pacchetto e registra l'esito ------------------------------
declare -A RESULT
pip_try () {
  local pkg="$1"
  printf '   - %-28s ' "$pkg"
  if python -m pip install --quiet "$pkg" >/tmp/jarvis_pip.log 2>&1; then
    echo "OK"; RESULT["$pkg"]="OK"
  else
    echo "FALLITO (fallback/stub disponibile)"; RESULT["$pkg"]="FALLITO"
  fi
}

echo "==> Dipendenze core (necessarie)"
for p in pyyaml numpy httpx; do pip_try "$p"; done

echo "==> Dipendenze opzionali (con fallback/stub)"
# webrtcvad-wheels = wheel precompilato (il 'webrtcvad' puro non compila su aarch64/3.13)
for p in webrtcvad-wheels vosk opencv-python-headless openwakeword piper-tts; do pip_try "$p"; done

# --- verifica binari di sistema (ALSA / Piper) -----------------------------
echo "==> Binari di sistema"
for bin in arecord aplay; do
  if command -v "$bin" >/dev/null 2>&1; then echo "   - $bin: presente"; else
    echo "   - $bin: MANCANTE (installa: sudo apt install alsa-utils)"; fi
done
if command -v piper >/dev/null 2>&1; then echo "   - piper: presente"; else
  echo "   - piper: assente (TTS reale). Opzioni:"
  echo "       pip install piper-tts   oppure   binario da github.com/rhasspy/piper/releases"
fi

# --- modelli (opzionali) ---------------------------------------------------
if [[ "$DOWNLOAD_MODELS" == "1" ]]; then
  mkdir -p "$MODELS_DIR"
  echo "==> Scarico modello Vosk IT (small)"
  VOSK_ZIP=vosk-model-small-it-0.22.zip
  VOSK_URL="https://alphacephei.com/vosk/models/$VOSK_ZIP"
  if [[ ! -d "$MODELS_DIR/vosk-it" ]]; then
    if command -v curl >/dev/null 2>&1 && command -v unzip >/dev/null 2>&1; then
      curl -fL "$VOSK_URL" -o "/tmp/$VOSK_ZIP" \
        && unzip -q "/tmp/$VOSK_ZIP" -d "$MODELS_DIR" \
        && mv "$MODELS_DIR/vosk-model-small-it-0.22" "$MODELS_DIR/vosk-it" \
        && echo "   Vosk IT -> $MODELS_DIR/vosk-it" \
        || echo "   Download Vosk fallito (scaricalo a mano da $VOSK_URL)"
    else
      echo "   Servono curl e unzip. Scarica a mano: $VOSK_URL -> $MODELS_DIR/vosk-it"
    fi
  else
    echo "   Vosk IT già presente."
  fi

  echo "==> Voce Piper IT (it_IT-paola-medium)"
  if [[ ! -f "$MODELS_DIR/it_IT-paola-medium.onnx" ]]; then
    if python -m piper.download_voices it_IT-paola-medium --data-dir "$MODELS_DIR" >/dev/null 2>&1; then
      echo "   Voce Piper -> $MODELS_DIR/it_IT-paola-medium.onnx"
    else
      echo "   Download voce Piper fallito. Scarica a mano:"
      echo "     python -m piper.download_voices it_IT-paola-medium --data-dir $MODELS_DIR"
      echo "     (o da https://huggingface.co/rhasspy/piper-voices/tree/main/it/it_IT)"
    fi
  else
    echo "   Voce Piper già presente."
  fi
else
  echo "==> (modelli saltati; usa './setup.sh --models' per scaricarli)"
fi

# --- riepilogo -------------------------------------------------------------
echo ""
echo "==================== RIEPILOGO DIPENDENZE ===================="
for p in "${!RESULT[@]}"; do printf '  %-28s %s\n' "$p" "${RESULT[$p]}"; done
echo "============================================================="
echo ""
echo "Test SENZA hardware:   python -m jarvis.main --config config.stub.yaml"
echo "Esecuzione reale:      export ANTHROPIC_API_KEY=... && python -m jarvis.main"
echo "Aggiorna gli esiti in docs/DEPENDENCIES.md e in .claude/history/ (handoff)."
