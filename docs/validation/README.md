# Dati di validazione

Questa cartella è l'unico posto da cui README, app e store listing possono citare un'accuratezza (regola O3 di `CONSTRAINTS.md`). Una frase che dichiara un margine d'errore deve indicare, nella stessa riga, il file di questa cartella da cui viene.

## Che cosa chi legge non può controllare da solo

*   **La storia di sviluppo è privata.** Questo repository parte da un commit solo. Gli id di commit citati nei documenti (per esempio `ff2a48a` o `a5b7b74`) si riferiscono alla storia privata e qui non portano a niente.
*   **"Regole scritte prima dei dati".** Molti documenti dicono che regole, soglie e previsioni erano scritte prima delle catture. L'ordine si vedeva dai commit: qui va creduto sulla parola.
*   **Le catture originali** (cartelle `out/…`), le scalette delle serate e le revisioni non sono pubblicate. Qui restano i numeri e i CSV elencati nei report.
*   **Orari tolti prima di pubblicare (2026-12-31).** Nei report gli orari sono diventati minuti dall'inizio della sessione, oppure sono stati tolti. Nei CSV l'intestazione ha la data senza l'ora, e nei nomi dei file di misura l'ora è diventata un numero d'ordine (`n01`, `n02`…). Valori misurati, soglie ed esiti non sono cambiati.
*   **Parole:** "serata" è una sessione di misura. "Claude" è l'IA che scrive il codice; "il consigliere" è un'altra sessione di IA che ha ricontrollato una parte dei conti. Non è un controllo indipendente fatto da una persona o con uno strumento.

## Formato

Ogni file è un CSV in UTF-8, con il punto come separatore decimale. La prima riga è `# schemaVersion=1`. Le righe che iniziano con `#` sono commenti (data della sessione, versione dei video, note sulle impostazioni della TV).

Colonne, in quest'ordine:

| Colonna | Contenuto |
|---|---|
| `date` | data della misura, `AAAA-MM-GG` |
| `phone` | marca e modello del telefono (niente fingerprint o numero di serie) |
| `tv` | marca e modello della TV |
| `picture_mode` | modalità della TV durante la misura |
| `patch` | `100`, `203`, `400`, `picco`, oppure il nome del segmento del manifest |
| `window_pct` | area della finestra in percentuale dello schermo |
| `exposure_ns` | tempo di esposizione riportato dal telefono, in nanosecondi |
| `s` | segnale normalizzato S (sezione 2 del design) |
| `ratio` | rapporto MISURATO rispetto alla patch a 203,7 nits della calibrazione |
| `nits_est` | nits STIMATI (`ratio × 203,7`) |
| `reference_instrument` | strumento di riferimento (vuoto se non c'è) |
| `reference_nits` | valore letto dallo strumento (vuoto se non c'è) |
| `note` | testo libero |

I nomi dei file seguono lo schema `<origine>-<AAAA-MM-GG>.csv`, per esempio `v0-2026-12-20.csv` per la prova senza app.
