# ADR 0014 — Valori di partenza misurati in M3

*   **Stato:** accettato
*   **Data:** 2026-12-10
*   **Decisione tecnica** di Claude: CONSTRAINTS.md, sezione "Measured, not yet enforced", chiedeva di misurare in M3 la dimensione dell'APK release e la copertura del modulo `app`. `scripts/floor-guard.mjs` chiede un ADR per ogni modifica alle tabelle di CONSTRAINTS.md.

## Decisione

Si scrivono in CONSTRAINTS.md i valori di oggi, che diventano il punto di partenza per la colonna "Direzione". Nessuna soglia cambia e nessun controllo diventa più debole.

| Metrica | Valore (MISURATO, 2026-12-10, commit della chiusura M3) | Come |
|---|---|---|
| Numero di test | 107: 86 `core` + 21 `patterns` | report JUnit di `:core:test`; `pytest patterns` |
| Dimensione APK release | 3.093.016 byte, non firmato | `gradlew :app:assembleRelease`, `app-release-unsigned.apk` |
| Copertura modulo `app` | 0% | il modulo non ha test: Camera2 e View si provano sul telefono; la logica che produce o scarta un numero sta in `core` (copertura ≥ 90%) |

La firma (M6) cambierà di poco la dimensione: il confronto del 10% si fa tra APK dello stesso tipo.

## Conseguenze

*   Da qui in avanti un commit che fa crescere l'APK release di più del 10% deve dire il motivo.
*   La copertura di `app` parte da 0%: un test aggiunto in `app` non la può far scendere. Il modulo resta senza logica di misura (CONSTRAINTS.md).
