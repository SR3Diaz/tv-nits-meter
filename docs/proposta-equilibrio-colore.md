# Proposta: seconda misura SDR, "Equilibrio del colore"

*   **Stato:** approvata per la seconda release (autore, 2026-12-22), con le decisioni in fondo. Niente codice finché non ci sono i dati della LG.
*   **Data:** 2026-12-22

## In breve

**Come numero assoluto non è affidabile entro uno scatto.** Con i dati che abbiamo l'equilibrio cade tra Colore 17 e 20,4 secondo i colori che si sommano, e quasi tutti questi valori stanno sotto il 20, dove non c'è nessuna cattura. **Come confronto prima / dopo funziona:** uno scatto sposta la somma circa dieci volte più di una cattura ripetuta. Proposta: **seconda release, solo prima / dopo**, dopo averla provata sulla LG.

## L'idea

Luce del rosso pieno + verde pieno + blu pieno, divisa per la luce del bianco dello stesso video. Se la TV somma i tre colori senza rinforzarli, fa 1. Sopra 1 i colori sono più forti del bianco, sotto 1 più deboli. Non serve una modalità di riferimento.

## I dati

QN90A in SDR, catture del 2026-12-19, colori e bianco al 75% (MISURATO, una cattura per riga). Le tre colonne sono i canali della fotocamera. Rifatti con `tools/v0/somma_sdr.py`.

| Cattura | Rosso | Verde | Blu | **Media** | Quadranti (solo verde) |
|---|---|---|---|---|---|
| Gioco, Colore 20 | 1,009 | 0,995 | 1,047 | **1,017** | 0,984–1,006 |
| Gioco, Colore 21 | 1,038 | 1,015 | 1,084 | **1,046** | 1,004–1,026 |
| Gioco, Colore 22 | 1,070 | 1,037 | 1,113 | **1,073** | 1,026–1,049 |
| Gioco, Colore 23 | 1,106 | 1,061 | 1,155 | **1,107** | 1,048–1,073 |
| Gioco, Colore 25 | 1,206 | 1,127 | 1,270 | **1,201** | 1,115–1,140 |
| Film, Colore 25 | 0,984 | 0,984 | 1,062 | **1,010** | 0,975–0,993 |

**Quanto vale uno scatto** (media dei canali): 0,029 da 20 a 21, 0,028 da 21 a 22, 0,034 da 22 a 23, 0,047 per scatto da 23 a 25.

**Quanto cambia da sola:**

| Confronto | Differenza massima in un canale |
|---|---|
| Film due volte, a inizio e fine serata | 0,002 |
| Stesso Colore, Spazio colore Auto o Personalizzato (Film 25, Gioco 21 e 23) | 0,001 |
| Gioco 21 con Luminosità 25 o 38 | 0,003 |
| Tra i quattro quadranti della stessa cattura (verde) | da 0,018 a 0,025: circa uno scatto di quel canale |

**In quale Colore la somma fa 1, in Gioco** (STIMATO, retta tra i due valori più vicini):

| Somma | Media | Canale rosso | Canale verde | Canale blu |
|---|---|---|---|---|
| Rosso + verde + blu | **19,4** | 19,7 | 20,3 | 18,7 |
| Rosso + ciano | 20,4 | 20,6 | 20,3 | 20,0 |
| Verde + magenta | 20,3 | 20,5 | 20,0 | 20,4 |
| Blu + giallo | 16,9 | non si calcola | 18,9 | 18,3 |

*   Anche le altre tre coppie danno il bianco, quindi in una TV ideale tutte le righe direbbero lo stesso numero. Qui no: è la misura più onesta di quanto è incerta.
*   I valori sotto 20 sono un prolungamento: **sotto Colore 20 non c'è nessuna cattura**. Per il canale rosso di "blu + giallo" il prolungamento cade lontanissimo e non vuol dire niente.
*   **Tra i valori misurati la somma preferisce 20**, il confronto con Film 21 (20 e 21 sono quasi pari). **Il riferimento resta 21.**
*   Per Film c'è solo Colore 25, quindi il punto in cui fa 1 non si può calcolare. Nemmeno Film fa 1 in ogni canale: va da 0,98 a 1,06.

## Quale incertezza può dichiarare l'app?

*   **Prima / dopo, telefono fermo:** uno scatto è realistico. Vale circa 0,03 e la ripetizione al massimo 0,003. Una sola TV, una sola sera.
*   **Valore assoluto:** uno scatto **non** è realistico. Le somme qui sopra non sono d'accordo tra loro per 3 o 4 scatti. L'app dovrebbe mostrare sempre il numero di ogni canale e mai consigliare un valore del menu.
*   Tra due serate, e su altre TV: NON VERIFICATO.

## Quando inganna

| Caso | Cosa succede | L'app se ne accorge? |
|---|---|---|
| **Pixel bianco (WRGB, RGBW)** | Il bianco usa anche un pixel che i colori puri non hanno: la somma può scendere sotto 1 con i colori regolati bene (ipotesi, NON VERIFICATA) | No. Va chiesto il tipo di pannello, o scritto come avviso |
| **Local dimming o curva che dipende dalla scena** | La luce cambia tra la schermata bianca e quella colorata. È già successo: in Film HDR la somma è 1,61 con colori che a occhio erano a posto | In parte: un numero così lontano da 1 è sospetto, uno scarto piccolo no |
| **Limite di potenza** | Il bianco viene abbassato più dei colori e la somma sale. Con un rettangolo al 10% dovrebbe contare poco (NON VERIFICATO) | Solo se la luce cala mentre il bianco è fermo |
| **Colori dinamici** | La TV rinforza i colori secondo l'immagine | No. Nella guida: spegnere le funzioni automatiche |
| **Due errori opposti** | Un colore troppo forte e uno troppo debole possono dare 1 (ADR 0030) | In parte, guardando i tre canali e le coppie |

I bianchi ripetuti nel video scoprono una luce che cala piano. Non scoprono una TV che reagisce alla singola schermata, perché ogni volta reagisce allo stesso modo.

## Basta il video della saturazione?

**Per le prove sì:** contiene già tutto. Dura circa 3 minuti di cattura.

**Per l'app conviene uno corto**, solo bianco e sei colori pieni: circa **1 minuto e 50 secondi** (STIMATO). In H.264 come il video 12. Il numero **non è assegnato** (vedi le decisioni in fondo); lo 0 è fuori dal manifest dell'app. Aggiungere un video cambia l'impronta del manifest.

## Testo per l'utente

> **Equilibrio del colore: 1,05 (misurato).** I colori pieni sono il 5% più luminosi del bianco. 1 vuol dire in equilibrio con il bianco.
>
> Non misura la tinta né lo spazio colore. Un valore vicino a 1 non garantisce che i colori siano fedeli. Sulle TV con il pixel bianco il numero può ingannare.

Mai "colore giusto", e niente "alza" o "abbassa Colore".

## Prima o seconda release?

**Seconda.** La prima deve ancora passare la prova dal portatile, la giornata sul QN90A e la LG: un'altra misura allunga tutte e tre.

*   **Lavoro:** per Claude circa mezz'ora (STIMATO), tra calcolo in `core` con i test, video corto, schermata e testi in due lingue.
*   **Minuti in più alla TV, per l'utente:** circa 2 per ogni misura, 4 per un prima / dopo.
*   **Minuti in più per noi:** circa 20 sulla LG e 20 sul QN90A, con il video che c'è già (minuti nella scaletta).

**Prima di scrivere codice** servono i dati della LG: se lì uno scatto non si vede bene o la somma è lontana da 1 senza motivo, la misura si lascia perdere.

## Provato e scartato: k da una sola cattura

**L'idea (2026-12-22).** Ricavare da una sola cattura del video della saturazione un numero k, la forza del comando Colore: 1 = neutro rispetto al bianco. Senza Film e senza modalità solo blu. Il modello moltiplica Cb e Cr per k prima della gamma e trova insieme k e una matrice tra i colori della TV e i canali della fotocamera.

**I conti tornano, la conclusione no.** Due calcoli scritti separatamente danno gli stessi k entro 0,001 sulle catture del 2026-12-19. Ma il modello dà per scontato che la TV tratti allo stesso modo le schermate scure e quelle chiare. Aggiungendo questo effetto ("effetto scena": luce moltiplicata per una potenza della luminanza della patch) il risultato si sposta di 3–4 scatti:

| Patch usate | Modello | k = 1 a Colore (STIMATO) | Errore su una patch non vista (Gioco 20) |
|---|---|---|---|
| 6 piene | senza effetto scena | 19,7 | 0,024 |
| 6 piene | con effetto scena | 22,5 | 0,037 |
| 12 | senza effetto scena | 19,1 | 0,026 |
| 12 | con effetto scena | 23,5 | 0,013 |

**Perché non si può scegliere tra le due spiegazioni.** Con 12 patch prevede meglio l'effetto scena, con le 6 piene prevede meglio il modello senza. Con l'effetto scena anche Film, regolato a occhio col solo blu, scende a 0,88–0,97. Il residuo non aiuta: in una TV finta basta che la patch blu esca l'8% più forte, e le altre in proporzione, per spostare k di 0,026, più di uno scatto, con un residuo di 0,004. Quale sia la causa vera è NON VERIFICATO.

**Colore 18 e 19 non risolvono il dubbio:** non mancano valori del menu, manca un modo di separare i due effetti.

**Decisione (autore, 2026-12-22):** k si lascia perdere. Resta la somma, solo prima / dopo. Il riferimento di Gioco SDR resta Colore 21.

### Idea per la seconda release: bianco e colori nella stessa schermata (NON VERIFICATA)

Due disegni a strisce, da confrontare tra loro:

*   strisce rosso / verde / blu;
*   strisce bianco / nero / nero, della stessa larghezza.

La luminanza media è la stessa. Le strisce devono essere larghe abbastanza da reggere il 4:2:0; a mescolarle è il telefono, vicino allo schermo. Se la TV si comporta allo stesso modo con i due disegni, l'effetto scena si annulla nel rapporto.

**Dubbio:** il local dimming può guardare il canale più alto invece della luminanza. Allora per la TV i due disegni non sono uguali, e l'effetto resta. Nessun video adesso.

## Decisioni dell'autore (2026-12-22)

1.  **Seconda release, solo prima / dopo.** Niente codice finché non ci sono i dati della LG. Il Colore 21 di riferimento resta.
2.  **Catture nella scaletta** delle prove alla TV (non pubblicata; allora A7 e B7), in fondo e prime da saltare. ~~Sul QN90A Colore 21, 20, 19 e 18 nella stessa sera (22 minuti), poi si rimette 21.~~ **Tolte il 2026-12-23** (ADR 0045): al loro posto A6 controlla il bianco di riferimento. Sulla LG un valore, uno scatto in più e il primo ripetuto (19 minuti).
3.  **Il numero 15 non si assegna adesso.** Per le prove basta il video che c'è. Quando servirà un numero, prima si valuta se liberare il 13 (video 203) o il 14 (misura rapida): sono prenotati per misure che ora vengono dopo la release.
