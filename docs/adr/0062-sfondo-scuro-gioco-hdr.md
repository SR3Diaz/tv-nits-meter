# ADR 0062 — Gioco HDR: perché le ombre salgono appena lo sfondo non è nero?

*   **Stato:** accettato (regole dell'autore, 2026-12-30), **prima di ogni cattura.** Solo INFO. **Catture portate da due a quattro** con la prima già in corso (sezione 2b)
*   **Esito (2026-12-30): "CRESCE CON LO SFONDO" in tutte e quattro,** con un andamento diverso tra Basso e Alto (sezione 7). Nessun valore cambia
*   **Data:** 2026-12-30
*   **Fonte:** ADR 0053 (nero e 5 nits in Basso), ADR 0061 (nero e 5 nits in Alto)
*   **Non cambia nessun valore di riferimento**

**Domanda:** con lo sfondo a 5 nits le ombre sono molto più luminose che su nero. L'aumento c'è già tutto appena lo sfondo non è nero, o cresce insieme allo sfondo?

## 1. Il video

`f3-sfondi-1000-nits.mp4`, ID 0 versione 9, fatto dal consigliere; manifest in `tools/v0/sfondi-hdr.json`. **Solo da Kodi, mai dalla USB della TV.** Non pubblicato.

*   SHA-256: `e6ab4eae409f5964d92741d8604d28d822c76ddf3605137758fb93d571b7b9a1`.
*   278,8 secondi, 34 tratti dopo il preambolo: assestamento, poi **11 blocchi** con finestra al 10% a 203, 10 e 50 nits. Tra un blocco e l'altro cambia solo lo sfondo: **0 / 0,01 / 0,1 / 0,5 / 2 / 5 / 2 / 0,5 / 0,1 / 0,01 / 0 nits**.
*   Picco 1000, minimo 50, MaxCLL 402, MaxFALL 41, come gli altri video della serie.
*   **Ricontrollato da Claude** prima delle catture: impronta uguale, `verify.py` dà solo i due errori previsti.

## 2. Condizioni e catture

**Fisse:** Gioco HDR, Kodi su Xbox a 60 Hz, 24 Hz disattivati, Game HDR acceso, Xbox 0 / 1000 / 1000, ST.2084 −2, Contrasto 50, Luminosità 50, Colore 25, Dettaglio ombre 0, guadagno 0/0/0, Caldo2, Spazio colore Auto. TV accesa da 30 minuti. Telefono rimontato e mira controllata con `mira.py`. **L'inclinazione non serve:** si confronta sempre la stessa finestra con sé stessa. Telefono fermo dall'inizio alla fine di ogni cattura.

| # | Cartella in `out/sfondi` | Local dimming | Secondi |
|---|---|---|---|
| 1 | `basso` | Basso | 315 |
| 2 | ~~`alto`~~, ora tre catture: sezione 2b | Alto, dopo **2 minuti** contati da Claude | 315 |

## 2b. Aggiunta: quattro catture invece di due (autore)

**Quando:** la cattura 1 era partita da pochi minuti e non era finita; nessun risultato era stato letto. È identica nei due piani, quindi vale. Le altre tre non esistevano.

Stesso video, telefono fermo dalla prima all'ultima.

| # | Cartella in `out/sfondi` | Local dimming | ST.2084 | Contrasto | Attesa dopo il cambio |
|---|---|---|---|---|---|
| 1 | `basso` | Basso | −2 | 50 | — |
| 2 | `alto-st-2` | Alto | −2 | 50 | 2 minuti, contati da Claude |
| 3 | `alto-st-3` | Alto | −3 | 50 | 30 secondi |
| 4 | `alto-st-3-c43` | Alto | −3 | 43 | 30 secondi |

*   **Ogni cattura si giudica da sola** con le regole della sezione 3. Se una non è valida, le altre valgono lo stesso.
*   **Confronto tra le tre in Alto, solo INFO:** "ST.2084 e Contrasto non cambiano l'effetto dello sfondo" se l'effetto a 10 nits (R a 5 nits meno 1) sta entro **10 punti** tra la più alta e la più bassa. Altrimenti si scrive quale lo cambia e di quanto.
*   Precisazioni di Claude: il confronto si fa solo se tutte e tre sono valide. ST.2084 si giudica tra la 2 e la 3, il Contrasto tra la 3 e la 4. I numeri si leggono dopo la quarta cattura.

| Alto, da nero a 5 nits, a 10 / 50 / 203 nits, STIMATE | Consigliere | Claude |
|---|---|---|
| −2, Contrasto 50 | +56% / +36% / +15% | **+50% / +33% / +13%** |
| −3, Contrasto 50 | +61% / +39% / +16% | **+55% / +35% / +14%** |
| −3, Contrasto 43 | +63% / +47% / +19% | **+57% / +42% / +17%** |
| Confronto | entro 10 punti, stesso verdetto in tutte e tre | **lo stesso** |

Quelle di Claude sono i numeri di stasera (ADR 0061: +56%, +61% e +63% a 10 nits) ridotti di circa un decimo, per il motivo scritto nella sezione 4.

**Limite in più:** questa prova dice come cambia l'effetto dello sfondo, **non quale impostazione segue meglio la PQ.** Non riapre l'esito dell'ADR 0061. Tra due catture uguali di stasera l'effetto a 10 nits cambiava già di circa 4 punti (+56% e +60%): una differenza così piccola non vuol dire niente.

## 3. Regole (autore)

Si giudica il verde, separatamente per Basso e Alto.

1.  **R** = luce a un certo sfondo / luce sul nero (media del primo e dell'ultimo blocco nero), per 10, 50 e 203 nits.
2.  **Valida** solo se a 10, 50 e 203 nits il primo e l'ultimo blocco nero sono uguali entro il **5%**. È 5% e non 2% perché l'effetto atteso è oltre il 50%.
3.  **Effetto** = R a 5 nits meno 1, a 10 nits di segnale. Sotto **+20%**: "effetto non riprodotto", nessun verdetto.
4.  **Quota** = parte dell'effetto già presente a ogni sfondo, media di salita e discesa, a 10 nits di segnale.
5.  **"SCATTA APPENA NON È NERO"** se la quota a 0,1 nits è almeno il **70%**. **"CRESCE CON LO SFONDO"** se la quota a 0,5 nits è al massimo il **50%**. Altrimenti **"INTERMEDIO"**.
6.  **Solo INFO:** salita contro discesa allo stesso sfondo; prima contro seconda metà di ogni tratto; aumento in DN/s a 10, 50 e 203 nits (se fosse solo luce aggiunta dallo sfondo, sarebbe uguale nei tre).
7.  Le soglie non cambiano dopo aver visto i dati. Una cattura non si rifà perché il risultato non piace. Non si cancella niente.

Precisazioni di Claude, scritte prima delle catture:

*   I blocchi restano separati: `read_steps` farebbe la media dei tratti con gli stessi nits. `sfondi.py` legge gli stessi tratti senza unirli.
*   Se valgono insieme le due condizioni della regola 5 (quota alta a 0,1 e bassa a 0,5) l'esito è INTERMEDIO.
*   Ogni tratto si legge senza il primo secondo, come sempre. Le due metà si contano su quello che resta.
*   Un tratto non leggibile o la sincronia persa: cattura da rifare. Una cattura rovinata da un gesto si rifà una volta.
*   I numeri si leggono dopo l'ultima cattura. Prima, lo script dice solo "buona" o "da rifare".

Script: `tools/v0/sfondi.py`. Passi: `tools/v0/README.md`, sezione 23.

## 4. Previsioni, STIMATE, scritte prima

| Da nero a 5 nits | Consigliere | Claude |
|---|---|---|
| Basso, a 10 / 50 / 203 nits | circa +72% / +47% / +19% | **+65% / +42% / +17%** |
| Alto, a 10 / 50 / 203 nits | circa +56% / +36% / +15% | **+50% / +33% / +13%** |
| Verdetto | "cresce con lo sfondo" in tutti e due, fiducia bassa | **"scatta appena non è nero"** in tutti e due, fiducia bassa |
| Aumento in DN/s nei tre livelli | non uguale | **non uguale**: a 203 nits circa sei volte quello a 10 |

*   **Perché "scatta":** in Basso uno sfondo a 40 nits e uno a 5 danno quasi la stessa curva (ADR 0053, errore 2,06% e 2,03% a −2). Se la luce crescesse insieme allo sfondo, tra 5 e 40 dovrebbe cambiare ancora. Dice però solo che sotto i 5 nits l'effetto è già finito, non dove comincia.
*   **Perché un po' meno del consigliere:** i dati vecchi confrontano due video che non cambiano solo nello sfondo. Su nero, tra un gradino e l'altro lo schermo diventa tutto nero per 5 secondi; su 5 nits torna a 203. Una parte dell'aumento può venire da lì. **Nel video nuovo questa differenza non c'è.**
*   L'aumento diverso nei tre livelli si vede già nei dati vecchi: in Basso +240, +861 e +1667 DN/s, in Alto +368, +1255 e +2140 (MISURATI).

## 5. Limiti

*   **È un indizio, non una prova della causa.** Anche il local dimming può scattare quando una zona passa da spenta al minimo: "scatta" non vuol dire per forza tone mapping dinamico.
*   Una cattura per caso, finestra al 10%, Kodi non è un gioco.
*   Lo sfondo cambia sempre nello stesso ordine e insieme al segnale a 203 nits. La media di salita e discesa toglie solo una deriva costante nel tempo.
*   Il telefono vede solo la finestra. Quanto valga davvero lo sfondo sullo schermo non è misurato: 0,01 nits potrebbe essere mostrato come nero.
*   La luce è MISURATA in DN/s, i nits sono nominali.

## 6. Alla fine

L'autore rimette e rilegge, uno per uno, **Gioco HDR:** Basso, ST.2084 −2, **Contrasto 50**, Dettaglio ombre 0, Colore 25. Poi si controlla **Gioco SDR:** 40 / 30 / Colore 21, BT.1886 −1.

## 7. Esito (2026-12-30)

Quattro catture valide. Tabelle blocco per blocco in `docs/validation/m5b.md`.

| | Nero alla fine / all'inizio, 10 / 50 / 203 nits | Effetto a 10 nits | Quota a 0,01 | 0,1 | 0,5 | 2 nits | Verdetto |
|---|---|---|---|---|---|---|---|
| Basso, −2, Contrasto 50 | +0,4% / +0,3% / +0,3% | **+96,4%** | 4% | 14% | 25% | 53% | CRESCE CON LO SFONDO |
| Alto, −2, Contrasto 50 | +0,0% / +0,1% / +1,3% | **+60,5%** | −23% | 5% | 9% | 9% | CRESCE CON LO SFONDO |
| Alto, −3, Contrasto 50 | −0,1% / +0,1% / +1,5% | **+62,0%** | −22% | 3% | 10% | 9% | CRESCE CON LO SFONDO |
| Alto, −3, Contrasto 43 | −0,1% / +0,1% / +2,4% | **+64,1%** | −18% | 2% | 10% | 10% | CRESCE CON LO SFONDO |

*   **Basso:** sale piano piano, da 0,01 a 5 nits.
*   **Alto:** quasi fermo da 0,1 a 2 nits, poi un salto tra 2 e 5. La regola lo chiama "cresce" perché la quota a 0,5 nits è sotto il 50%, ma la forma è uno scalino. Le soglie non si toccano: questo resta come osservazione.
*   **Confronto in Alto, INFO:** ST.2084 e Contrasto non cambiano l'effetto dello sfondo (+60,5%, +62,0%, +64,1%).
*   **Cattura 4 rifatta una volta:** la prima era a Contrasto 50 invece che 43. Me ne sono accorto dalla luce, uguale alla cattura 3 entro lo 0,3%, dopo aver visto i numeri; l'autore ha confermato. Si è rifatta per l'impostazione sbagliata, non per il risultato. A 43 la luce a 203 nits su nero è scesa del 29%.

| Da nero a 5 nits, a 10 / 50 / 203 nits | Consigliere | Claude | Misurato |
|---|---|---|---|
| Basso | +72% / +47% / +19% | +65% / +42% / +17% | +96% / +62% / +20% |
| Alto, −2, C 50 | +56% / +36% / +15% | +50% / +33% / +13% | +61% / +35% / +13% |
| Alto, −3, C 50 | +61% / +39% / +16% | +55% / +35% / +14% | +62% / +36% / +13% |
| Alto, −3, C 43 | +63% / +47% / +19% | +57% / +42% / +17% | +64% / +44% / +15% |
| Verdetto | cresce | scatta | cresce |

**Le previsioni di Claude erano sbagliate** sul verdetto, e il motivo per abbassare i numeri non si è visto: in Basso l'effetto è più grande di quello del 28 dicembre, non più piccolo. In Alto il consigliere è entro circa 5 punti.
