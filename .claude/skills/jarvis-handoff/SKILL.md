---
name: jarvis-handoff
description: >
  Workflow OBBLIGATORIO quando si lavora sul progetto JARVIS (questo repo:
  assistente vocale su Raspberry Pi in ./jarvis). Usala all'INIZIO di ogni sessione
  per leggere gli handoff precedenti in .claude/history/ (scelte architetturali già
  prese, opzioni implementative già provate — specie quelle NON funzionanti su
  Pi/Python 3.13) ed evitare di ripeterle; e alla FINE per scrivere il recap di
  sessione. Attivala quando l'utente chiede di modificare, estendere, debuggare o
  proseguire il progetto JARVIS.
---

# JARVIS — Handoff workflow

Obiettivo: **continuità tra sessioni**. Non ripartire da zero e non ri-testare opzioni
già scartate. Gli handoff vivono tutti in `.claude/history/`.

## 1. All'inizio della sessione (SEMPRE)

1. Elenca e leggi **in ordine cronologico** i file in `.claude/history/`
   (formato `YYYY-MM-GG-titolo-recap.md`). Sono la memoria del progetto.
2. Estrai in particolare:
   - **Scelte architetturali** già fatte (e il perché) — non rimetterle in discussione
     senza motivo.
   - **Opzioni implementative già provate**, soprattutto quelle **fallite** (es. wheel
     ML mancanti su aarch64/Python 3.13). Evitale e punta su alternative valide **non
     ancora esplorate**.
   - **Aperto / prossimi passi** dell'ultima sessione.
3. Leggi anche `docs/ARCHITECTURE.md` e `docs/DEPENDENCIES.md` per il contesto tecnico.

> Regola d'oro: se un handoff dice che un'opzione NON funziona su questo hardware, non
> riprovarla — a meno che non sia cambiato qualcosa (nuova versione, nuovo wheel). In
> quel caso annotalo.

## 2. Durante la sessione

Prendi nota man mano di: decisioni prese, dipendenze che installano/falliscono,
workaround, comandi utili, e qualsiasi cosa che eviterebbe lavoro alla sessione
successiva.

## 3. A fine sessione (SEMPRE): scrivi il recap

Crea `.claude/history/YYYY-MM-GG-titolo-recap.md` (data odierna, titolo kebab-case)
usando questo template:

```markdown
# YYYY-MM-GG — <titolo>

## Cosa fatto
- ...

## Scelte architetturali (e perché)
- ...

## Cosa ha funzionato / cosa NO (dipendenze, hardware)
- OK:   ...
- NO:   ...  (motivo, così non si riprova)

## Aperto / prossimi passi
- [ ] ...
```

Aggiungi il file **senza sovrascrivere** i precedenti (la storia è append-only).
Se correggi un fatto di un handoff vecchio, non modificarlo: annota la correzione nel
nuovo recap.
