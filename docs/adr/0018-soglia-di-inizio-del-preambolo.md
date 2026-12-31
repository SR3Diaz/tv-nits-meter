# ADR 0018 — L'impulso d'inizio del preambolo si riconosce dal gruppo, non dalla durata

*   **Stato:** accettato
*   **Data:** 2026-12-14
*   **Decisione dell'autore** (strada B); la strada A resta per la M5, solo se serve
*   **Fonte:** `docs/validation/m4.md`, sezione 2 ("Prima calibrazione: SINCRONIA_PERSA"); design, sezione 7

## Contesto

`Segmenter` cercava il preambolo nel primo gruppo di 9 tratti in cui il primo durava più di (1,0 + 0,8)/2 = 0,9 s. Con la scala da 143 ms (ADR 0016) il Find X9 dà frame a 60, 40, 36 e 208 ms, e la durata misurata di un impulso sbaglia fino a circa ±0,13 s. In simulazione (scala vera, tutte le fasi) l'impulso d'inizio da 1 s misura almeno 0,918 s: **18 ms di margine**. I bit hanno più margine (0,4 contro 0,8 s, soglia a 0,6): "1" almeno 0,69 s, "0" al massimo 0,53 s.

## Decisione

L'impulso d'inizio deve durare solo più della soglia dei bit, (0,4 + 0,8)/2 = 0,6 s. Il margine sull'inizio passa da 18 ms a circa 0,3 s. I video non cambiano.

L'inizio resta riconosciuto dalla forma del gruppo: 9 impulsi brevi (al massimo 1,5 s) con pause sotto 1 s, poi la pausa da 5 s e le patch. Se un lampo lungo almeno 0,6 s cade a meno di 1 s dall'impulso d'inizio, il gruppo si sposta di un impulso e ID e versione non tornano: la cattura finisce con `VIDEO_NON_VALIDO`, mai con un numero di un altro video. Prima un lampo così (sotto 0,9 s) non disturbava: è il prezzo della decisione, accettato perché il nero iniziale dura 10 s.

Test in `SegmenterTest`: impulso d'inizio da 0,7 s riconosciuto, da 0,5 s no; lampo da 0,7 s a 0,5 s dall'inizio dà `VIDEO_NON_VALIDO`. Rossi con la soglia di prima.

## Alternative

*   **A. Impulsi più lunghi nei video** (per esempio tutti ×2). È l'unica strada che regge esposizioni molto più lunghe (scala a +2 EV, frame da 573 ms), perché allarga anche i bit. Costa la versione 2 dei tre video, una nuova prova alla TV e circa 6 s di preambolo in più. Rinviata alla M5, solo se un telefono ha bisogno di esposizioni sopra circa 200 ms.
*   **C. Nessun cambio**, con il rischio scritto. Scartata: 18 ms dipendono dalla fase dei frame e un telefono un po' più lento li perde.

## Conseguenze

*   NON VERIFICATO sulla TV: la prova è solo in simulazione. La prossima calibrazione alla TV la conferma.
*   `tools/v0/analyze_dng.py` non cambia: non ha mai controllato la durata dell'impulso d'inizio.
