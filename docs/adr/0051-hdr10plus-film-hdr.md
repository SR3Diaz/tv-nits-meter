# ADR 0051 — HDR10+ in Film HDR: i metadati dinamici cambiano la curva?

*   **Stato:** accettato (regole dell'autore, 2026-12-26), scritto prima delle catture. **Esito (2026-12-27):** la curva cambia e con HDR10+ è più vicina alla PQ. **Alto con ST 0 è "candidato" sia in HDR10 sia in HDR10+** (sezione 6). `docs/validation/m5b.md`. **Decisione dell'autore (2026-12-28): resta Basso.** Ha già guardato Alto a occhio, in Gioco e in Film: perde dettaglio nelle piccole luci. È dichiarato, non misurato. Il "candidato" è chiuso e le prove a occhio in Alto non servono più.
*   **Data:** 2026-12-26
*   **Fonte:** ADR 0048 (la TV guarda il picco del mastering), ADR 0050 (gradini e calcolo dell'errore)
*   **Priorità:** si fa per prima, poi la fase 2 in Gioco HDR (ADR 0050), poi la LG (autore, 2026-12-26). Non blocca la release

**Scopo:** vedere se in Film HDR, dalla USB della TV, gli stessi gradini escono diversi quando il video porta anche metadati HDR10+, e se la curva è più vicina alla PQ.

## 1. I due video

Solo laboratorio, solo dalla **USB della TV**, mai da Kodi. Manifest: `tools/v0/hdr10plus.json`.

| File | Metadati |
|---|---|
| `A-solo-hdr10.mp4` | HDR10 |
| `B-hdr10plus.mp4` | lo stesso HDR10, più HDR10+ su ogni fotogramma |

*   Gradini di `f2-nero`: da 10 a 2000 nits, finestra al 10% su nero, 251 secondi. Immagini identiche tra i due.
*   Mastering 4000 nits **con la scala normale**, `L(40000000,50)`. MaxCLL 2004 e MaxFALL 201, veri: calcolati dai codici del file.
*   **Preambolo uguale nei due,** ID 0 versione 6: li distingue solo il nome letto sullo schermo. La versione 6 è nuova, così lo script rifiuta i video della fase 2, che sono per Kodi.
*   HDR10+ scritto da libx265 (`dhdr10-info`). I valori seguono lo standard pubblico, [SMPTE ST 2094-40:2020](https://pub.smpte.org/pub/st2094-40/st2094-40-2020.pdf), versione 1. Ogni tratto è una scena con i suoi valori veri: massimo di R, G e B, media e percentili. A 1000 nits: 1004,2 / 1004,2 / 1004,2, media 100,5.
*   Non sono misure dell'immagine tre campi: i percentili 5 e 10, che lo standard vuole fissi (0 e 255); la frazione di pixel luminosi, che x265 scrive 0, cioè "non calcolata".
*   **Solo statistiche, senza una curva già pronta** (si chiama "profilo A"). Una curva inventata da noi non sarebbe un valore vero: qui la curva la sceglie la TV.

## 2. Regole (autore)

1.  **Inclinazione.** Una cattura del video 12 dalla USB in Film SDR: la gamma nei quattro quadranti può differire al massimo di **0,04**. Poi il telefono non si tocca.
2.  **Tre catture: A, B, A.** Le due A uguali entro il **2%**, altrimenti nessun verdetto.
3.  **"Cambia":** almeno un gradino **da 50 a 1000 nits** diverso di oltre il **4%**.
4.  **"Migliore":** errore di forma dalla PQ da 50 a 1000 nits più basso di oltre **2 punti**. Stesso calcolo della fase 2 (ADR 0050, regola 4).
5.  **Se con B la TV non mostra HDR10+, si scrive:** in quel caso un risultato uguale non dimostra che HDR10+ non serva.
6.  **Menu con B aperto** (autore, 2026-12-27, aggiunta prima delle catture). Prima di "via B" l'autore ricontrolla tutte le voci del menu immagine e lo fotografa. Se una voce è diversa da quella con A, o è bloccata, **ci si ferma prima di catturare**. Le foto del menu non vanno nel repository.

Precisazioni di Claude, anche queste scritte prima delle catture:

*   B si confronta con la **media delle due A**: così uno spostamento lento della TV durante la prova pesa meno.
*   Il controllo del 2% guarda i gradini da 50 nits in su, compresi quelli oltre 1000, come nella fase 2.
*   "Migliore" vale nei due versi: se è A ad avere oltre 2 punti in meno, vince A. Altrimenti è pari.
*   I gradini a 10 e 20 nits e quelli oltre 1000 sono INFO. Si giudica il verde.

## 3. Impostazioni, ordine, durata

*   **Film SDR** per l'inclinazione: Contrasto 45, Luminosità 25, Colore 25, local dimming Basso, il resto a 0.
*   **Film HDR:** Contrasto **50**, Colore **25**, local dimming **Basso**, il resto come nelle misure di Film HDR: ST.2084 0, Caldo2, Spazio colore Auto, funzioni automatiche spente. Luminosità, Dettaglio ombre e Tinta di Film HDR non sono scritte in nessun ADR: si leggono dal menu e si fotografano, uguali per le tre catture. Letti il 2026-12-27: 50, 0 e 0.
*   Le impostazioni si guardano **con il video aperto dalla USB**: che siano le stesse dell'ingresso HDMI è NON VERIFICATO.
*   Ordine: inclinazione, A, B, A.
*   **Durata: circa 35 minuti,** più 30 di TV accesa (STIMATO): circa 10 per mirare e per l'inclinazione, circa 6 per ogni cattura HDR, il resto per i controlli. Passi: `tools/v0/README.md`, sezione 15.

## 4. Limiti

*   **I metadati sono nostri, non quelli di un film** (autore). Un film può avere anche una curva scelta da chi l'ha fatto ("profilo B"), che qui manca: la TV può trattarlo in modo diverso.
*   **Nel nero tra i gradini il massimo è 0,** che è il valore vero, ma lo standard lo legge come "non calcolato". Come reagisce la TV è NON VERIFICATO.
*   Che la TV usi HDR10+ da un file sulla USB è NON VERIFICATO. La scritta sullo schermo dice che lo riconosce, non quanto lo usa.
*   B contro A cambia **tutti** i metadati dinamici insieme: se la curva cambia non si sa quale valore conta.
*   Finestra al 10% su nero, Film, local dimming Basso, questa TV. Una cattura sola di B.
*   I nits sono nominali; i rapporti sono MISURATI.

## 5. Local dimming Alto (autore, 2026-12-27) — **sostituita dalla sezione 6**, nessuna cattura fatta

**Scopo:** con HDR10+ in Film HDR, Alto dà una curva più vicina alla PQ di Basso?

*   Contrasto 50, Luminosità 50, Colore 25, ST.2084 0, ombre 0, Tinta 0. **Cambia solo il local dimming:** 2 minuti di attesa e menu riletto dopo ogni cambio.
*   Tre catture in `out/hdr10plus-film-alto`: `b-alto` (B in Alto), `a-alto` (A in Alto, INFO), `b-basso` (B di nuovo in Basso).

1.  **Controllo:** `b-basso` uguale entro il **2%** alla cattura `b` della sezione 2, da 50 nits in su. Se no, **nessun verdetto**.
2.  Con B l'autore controlla che la TV mostri HDR10+ **anche in Alto**.
3.  **"Alto più vicino":** errore di B da 50 a 1000 nits più basso di oltre **2 punti** rispetto a Basso. Entro 2 punti è **pari e decide l'autore**.
4.  INFO: gradini distinti sopra i 1000 nits, luce massima, gradino dove si ferma, gradini a 10 e 20 nits.
5.  **Gradini non leggibili in Alto:** si segnalano e ci si ferma prima di decidere come rifarli. Se ne manca uno da 50 a 1000 nits, il confronto è INFO.

Precisazioni di Claude: Basso è la cattura `b`, la stessa del controllo. Vale anche nell'altro verso: oltre 2 punti in più, Basso è più vicino. Un gradino "si distingue" come nell'ADR 0052. Script: `tools/v0/hdr10plus_alto.py`.

**Limiti:** quelli della sezione 4 e dell'ADR 0052: aloni e dettagli piccoli nelle ombre non si misurano con una finestra al 10%. Qui c'è solo lo sfondo nero. Tra `b` e queste catture la chiavetta è stata spostata nell'Xbox e di nuovo nella TV: il controllo lo vede solo se qualcosa si è mosso.

## 6. Film HDR, HDR10 e HDR10+: Alto e ST.2084 (autore, 2026-12-27, scritta prima di queste catture)

Tutto dalla **USB della TV**, niente Kodi. Telefono mai toccato, TV accesa. Script: `tools/v0/film_hdr.py`; passi in `tools/v0/README.md`, sezione 17.

**Tre video nuovi** (`tools/v0/film-usb.json`), con la scala normale nel mastering:

| File | Immagini | Metadati |
|---|---|---|
| `usb-nero-1000.mp4` | `f2-nero` | HDR10, mastering 1000, MaxCLL 1005, MaxFALL 101 |
| `usb-grigio-1000.mp4` | `f2-grigio` | HDR10, mastering 1000, MaxCLL 1005, MaxFALL 137 |
| `usb-grigio-hdr10plus.mp4` | `f2-grigio` | come `B-hdr10plus`: mastering 4000, MaxCLL 2004, MaxFALL 237 (veri), più HDR10+ con i valori veri di ogni scena |

*   Nei due HDR10, MaxCLL e MaxFALL sono veri **fino al gradino a 1000 nits**. **I gradini sopra sono fuori da quanto dichiarato: INFO.** Il gradino "a 1000" è 1004 nits: MaxCLL 1005 supera di poco il mastering.
*   Su grigio l'HDR10+ conta anche lo sfondo, circa 40 nits sul 90% dei pixel: entra nella media, nei percentili e, nei gradini a 10 e 20 nits, nel massimo.

**Impostazioni:** Film HDR, Contrasto 50, Luminosità 50, Colore 25, ombre 0, Tinta 0, Caldo2, Spazio colore Auto, funzioni automatiche spente. Cambiano solo local dimming e ST.2084. 2 minuti dopo ogni cambio di local dimming; menu riletto con il video aperto. Con HDR10+ l'autore controlla la scritta sulla TV.

**Catture, in quest'ordine** (`out/film-hdr`):

1.  **Basso, ST 0:** `usb-grigio-1000`, `usb-nero-1000`, `usb-grigio-hdr10plus`. Per B in Basso vale la cattura `b` della sezione 2.
2.  **Alto, ST 0:** `B-hdr10plus`, `usb-grigio-hdr10plus`; `usb-grigio-1000` e `usb-nero-1000` solo se Film non è simile a Gioco.
3.  **Alto, ST −2:** `usb-grigio-1000`, `usb-nero-1000`; `B-hdr10plus` e `usb-grigio-hdr10plus` solo se in Alto a ST 0 almeno uno dei due ha un errore oltre il **6,3%** (4,3% di `b`, più 2 punti). Se la curva va bene a 0, si resta a 0.
4.  **Ritorno, Basso, ST 0:** `B-hdr10plus`, uguale entro il **2%** a `b` da 50 nits in su. **Se no, non vale niente di Film.** Non si salta mai.

**Ordine nuovo (autore, 2026-12-27, scritto prima della prima cattura), al posto di quello sopra. Stasera solo HDR10+;** l'HDR10 in Film un'altra sera. Regole e impostazioni non cambiano.

1.  Alto, ST 0: `B-hdr10plus`. Solo se l'errore è oltre il 6,3%: Alto, ST −2, `B-hdr10plus`.
2.  Alto, ST 0: `usb-grigio-hdr10plus`. Alto, ST −2, solo se a ST 0 almeno uno dei due sfondi è oltre il 6,3%: `usb-grigio-hdr10plus`, e `B-hdr10plus` se non è già fatta.
3.  Basso, ST 0: `usb-grigio-hdr10plus`, poi il ritorno con `B-hdr10plus`. Se il ritorno non è uguale entro il 2% a `b`, non vale niente di Film in Alto.

**Modifica (autore, 2026-12-27, scritta durante la prima cattura, prima di vederne l'esito).** Sulla TV HDR10 e HDR10+ usano le stesse impostazioni: se ne cambia una, cambia anche l'altra (autore). Quindi local dimming e ST.2084 **si scelgono per tutti e due insieme**. Al posto delle regole 1, 3, 4 e 5 qui sotto e del limite del 6,3%:

*   **Nessuna cattura si salta:** i quattro video (HDR10 e HDR10+, nero e grigio) si misurano tutti in Basso ST 0, Alto ST 0 e Alto ST −2. Dopo l'HDR10+ si chiede all'autore se fare l'HDR10 la stessa sera; in quel caso il controllo in Basso con `B-hdr10plus` va alla fine di tutto.
*   **Scelta comune:** media dei quattro errori di forma da 50 a 1000 nits. Vince l'impostazione con la media più bassa.
*   **Alto è "candidato"** solo se batte la media di Basso di oltre **2 punti** e in nessuno dei quattro casi è peggiore di Basso di oltre **2 punti**.
*   **Tra Alto ST 0 e −2,** entro 2 punti di media resta 0.
*   **Se nessuna impostazione passa,** si riporta la tabella dei quattro casi e decide l'autore.
*   **Finché manca l'HDR10, nessuna scelta per Film:** solo risultati INFO. Film resta su Basso, ST 0.
*   **Gradini non leggibili:** per ogni caso gli stessi gradini in tutte e tre le impostazioni. La regola 2 resta: se ne manca uno da 50 a 1000 nits, il confronto è INFO.

Precisazione di Claude: ST 0 e −2 si confrontano tra loro solo se passano tutti e due; se ne passa uno solo, il candidato è quello. Il confronto con Gioco resta, solo INFO. Se l'HDR10 si fa un'altra sera, serve un controllo in Basso anche quella sera.

**Ordine finale (autore, 2026-12-27, scritto dopo le due catture di `B-hdr10plus` in Alto e prima delle altre).** Con HDR10+ su nero, Alto a ST −2 ha un errore dell'8,9% contro il 4,3% di Basso: è peggiore di oltre 2 punti in un caso, quindi con le regole qui sopra non può più essere candidato. **Le altre tre catture a ST −2 non si fanno; ST resta 0.** L'HDR10 si fa la stessa sera, solo a ST 0.

1.  **Alto, ST 0:** `usb-grigio-hdr10plus`, `usb-grigio-1000`, `usb-nero-1000`.
2.  **Basso, ST 0,** 2 minuti e menu riletto: `usb-grigio-hdr10plus`, `usb-grigio-1000`, `usb-nero-1000`, poi `B-hdr10plus`, il controllo entro il 2% da `b`. Non si salta mai: se l'autore si ferma prima si passa subito a questo, e le altre si fanno un'altra sera.

La scelta comune è **tra Alto ST 0 e Basso ST 0**, con le stesse regole. Se Alto non passa per colpa dell'HDR10 non si provano altri valori: si riporta la tabella e decide l'autore.

**Ordine e regole in vigore (autore, 2026-12-27): HDR10 e HDR10+ si giudicano SEPARATI.** Al posto di tutti gli ordini e di tutte le regole di scelta scritti sopra, scelta comune compresa.

*   **Motivo:** l'autore ha deciso di cambiare ST.2084 a mano quando passa da HDR10 a HDR10+, quindi un valore solo per tutti e due non serve più. **L'ha deciso dopo aver visto `B-hdr10plus` in Alto a ST 0 (1,3%) e a ST −2 (8,9%)**, prima di ogni cattura HDR10 in Film.
*   **Domanda principale:** in Film HDR10, Alto con ST −2 è meglio di Basso con ST 0?

1.  **Alto, ST 0:** `usb-grigio-hdr10plus`, `usb-grigio-1000`.
2.  **Alto, ST −2:** `usb-grigio-1000`, `usb-nero-1000`.
3.  **Basso, ST 0,** 2 minuti: `usb-grigio-1000`, `usb-nero-1000`, `usb-grigio-hdr10plus`, poi `B-hdr10plus`, il controllo: entro il 2% da `b`, da 50 nits in su. Se non passa, non vale niente di Film in Alto. Non si salta mai.

Errore di forma da 50 a 1000 nits, su nero e su grigio:

*   **HDR10:** Alto a ST −2 è "candidato" se non è peggiore di Basso di oltre **2 punti** su nessuno dei due sfondi, e su almeno uno è migliore di oltre 2 punti.
*   **HDR10+:** la stessa regola per Alto a ST 0 contro Basso. ST −2 con HDR10+ è chiuso: 8,9% su nero.
*   **Quanto conta ST in HDR10:** se su grigio Alto a ST 0 è migliore di −2 di oltre 2 punti, l'autore lo sa **prima di passare a Basso** e decide se fare anche `usb-nero-1000` a ST 0.
*   **Gradini non leggibili:** solo quelli leggibili in tutte le impostazioni, e si scrive quali. Se ne manca uno da 50 a 1000 nits, il confronto è INFO.
*   Film si confronta con Gioco a parità di impostazioni e di video: solo INFO.

**Aggiunta: HDR10 si giudica anche in Alto a ST 0 (autore, 2026-12-27).** Decisa **dopo aver visto** il grigio HDR10 a ST 0 (7,0%) e a ST −2 (6,1%) e i gradini della cattura scartata di `usb-nero-1000` a ST −2, e scritta prima di `usb-nero-1000` a ST 0.

*   **La cattura scartata:** `usb-nero-1000` in Alto a ST −2. Il telefono ha perso fotogrammi nel preambolo: un impulso da 0,58 secondi, soglia 0,6, che resta com'è. I gradini sono interi; letti senza quel controllo danno **8,9%, solo indicativo**. È in `out/film-hdr-scartate`.
*   **Stessa regola del candidato:** Alto a ST 0 contro Basso a ST 0, non peggiore di oltre **2 punti** su nessuno sfondo e migliore di oltre 2 punti su almeno uno.
*   **Tra ST 0 e −2** vince la media più bassa di nero e grigio; entro 2 punti resta 0.
*   `usb-nero-1000` in Alto a ST 0 si fa subito, al posto della ripetizione a −2. **Se il suo errore è entro il 6,9%** (2 punti sotto l'8,9% indicativo) la ripetizione non si fa, e ST −2 su nero resta "non misurato validamente, 8,9% solo indicativo". **Se è oltre,** si ripete `usb-nero-1000` a ST −2.
*   **Limite:** è una regola aggiunta dopo aver visto parte dei dati, non una previsione.

**Regole di partenza, superate da quelle qui sopra** (errore di forma da 50 a 1000 nits):

1.  **"Simile a Gioco":** Film contro Gioco, tutti e due in Basso a ST 0 con picco 1000, su nero e su grigio, da 50 a 1000 nits: ogni gradino diviso per il 203 entro il **5%**, errore entro **2 punti**. Se vale per tutti e due gli sfondi, Alto a ST 0 in HDR10 si salta e **si scrive che non è misurato**. Se poi Alto a ST −2 non è simile a quello di Gioco, l'autore lo sa **prima del ritorno**.
2.  **Gradini troppo luminosi per il telefono:** le catture non si rifanno. Si confrontano le impostazioni sugli stessi gradini, leggibili in tutte, e si scrive quali. Se ne manca uno da 50 a 1000 nits, il confronto è **INFO**.
3.  **Alto è "candidato"** se non supera Basso di oltre **2 punti** su nessuno dei due sfondi, e su almeno uno è più basso di oltre 2 punti.
4.  **Tra ST 0 e −2** vince la media più bassa dei due sfondi. Entro 2 punti resta 0.
5.  Se HDR10 e HDR10+ vogliono valori diversi si riporta: **decide l'autore**.

**Precisazioni di Claude**, scritte prima delle catture: prima si sceglie l'ST, poi quello scelto si confronta con Basso. Se in Basso un gradino non si legge, Film non si dichiara simile e la cattura non si salta. In Gioco, Alto su grigio non ha il gradino a 1004 nits: quel confronto si fa senza. Il preambolo è quello dei video della fase 2, perché le immagini sono le stesse: li distingue solo il nome letto sullo schermo.

**Limiti:** metadati nostri, non di un film. Aloni e dettagli piccoli nelle ombre non si misurano. HDR10 dichiara un mastering di 1000 nits e HDR10+ di 4000: la differenza tra i due non è solo l'HDR10+. Una cattura per caso. `b` è di prima delle prove in Gioco: tra le due la chiavetta è stata spostata. **Nessun valore di riferimento cambia.**

## 7. Film HDR da Kodi: conta l'ingresso? (autore, 2026-12-27, INFO, scritta prima della cattura)

**Perché:** Alto vuole ST −2 in Gioco e ST 0 in Film, ma Gioco è stato misurato da Kodi e Film dalla USB. Si vuole escludere che la differenza dipenda dall'ingresso.

*   **Una cattura** (`out/film-hdr/kodi-alto-nero-1000`): Kodi su Xbox, `f2-nero-1000-nits.mp4`, lo stesso file di Gioco. TV in **Film** HDR, controllato nel menu; Alto, ST 0, Contrasto 50, Luminosità 50, Colore 25, ombre 0, Tinta 0, Caldo2, Spazio colore Auto, funzioni automatiche spente. 2 minuti dopo aver messo Alto.
*   **Confronto** da 50 a 1000 nits, ogni gradino diviso per il 203 ed errore di forma, con Film Alto ST 0 dalla USB (`usb-nero-1000`, 1,4%) e con Gioco Alto ST 0 da Kodi (10,0%).
*   **"L'ingresso non c'entra":** entro il **5%** su ogni gradino ed entro **2 punti** di errore da Film dalla USB.
*   **Se invece assomiglia a Gioco,** con gli stessi limiti, il candidato di Film vale solo per la USB: ci si ferma prima di smontare, perché va deciso il valore per l'Xbox. Precisazione di Claude: ci si ferma anche se non assomiglia a nessuno dei due.
*   **Limite:** cambiano insieme l'ingresso, il lettore e i metadati (Kodi legge la scala del mastering in modo diverso, ADR 0048). Se il risultato è uguale non conta nessuno dei tre; se è diverso non si sa quale.
*   Dopo la cattura Film torna su Basso, ST 0.

**Esito (2026-12-27): "l'ingresso non c'entra" NON è dimostrato, e Film non assomiglia a Gioco.** Numeri in `docs/validation/m5b.md`.

*   **Contro Gioco da Kodi** (stesso file, stesso ingresso, stesse impostazioni): errore 4,3% contro 10,0%, scarto massimo +10,9% a 797 nits. **Film resta diverso da Gioco anche a parità di ingresso.**
*   **Contro Film dalla USB:** errore 4,3% contro 1,4%, scarto massimo −7,6% a 797 nits (limite 5%). Fino a 401 nits la luce è uguale entro l'1,6%; tra 600 e 900 nits da Kodi è più bassa del 4–9%. **Causa NON VERIFICATA:** ingresso, lettore e metadati cambiano insieme.
*   **ST.2084 da Kodi, STIMATO dal consigliere dell'autore e rifatto da Claude:** applicando alla curva da Kodi l'effetto di ST −2 misurato in Film (su nero, HDR10+ dalla USB), l'errore sarebbe circa 2,7% a ST −1 e 6,8% a ST −2. Quindi −2 non conviene nemmeno da Kodi. È una stima, non una misura.
*   **Il candidato, Film in Alto con ST 0, vale dalla USB.** **Limite:** da Kodi il Basso non è misurato, quindi sull'Xbox non si sa se Alto è meglio di Basso.
*   L'autore ha chiuso qui le misure. Nessun valore di riferimento cambia.

## Alternative

*   **Profilo B con una curva nostra:** respinta. Misurerebbe la nostra curva, non l'HDR10+ della TV.
*   **Unire a ogni gradino il nero che lo segue, in una scena sola:** respinta. La media cambierebbe con la durata del gradino (8 o 10,5 secondi) e non sarebbe quella del gradino.
*   **Un preambolo diverso per B:** respinta dall'autore, le immagini non sarebbero più identiche.

## 8. Contrasto 43 con HDR10+, solo INFO (autore, 2026-12-28, scritto prima delle catture)

**NON ESEGUITA, per scelta dell'autore (2026-12-28).** Nessuna cattura. Motivo: il film che gli interessa sta sotto i 200 nits, quindi i gradini sopra i 1000 non contano. Contrasto resta 50. Regole, previsioni e script restano, se un giorno servissero.

**Domanda:** con HDR10+, Contrasto 43 distingue i gradini sopra i 1000 nits meglio di 50, e quanta luce costa?

*   **Fissi:** Film, local dimming Basso, ST.2084 0, Dettaglio ombre 0, Colore 25, Luminosità 50, Tinta 0, Caldo2, Spazio colore Auto, come il 27 dicembre. `B-hdr10plus.mp4`, su nero, dalla **USB della TV**. Cambia solo il Contrasto.
*   **Due catture:** `film-43`, poi `film-50`. Così la TV resta a 50. A ogni cattura l'autore conferma che la TV mostra HDR10+; se non lo mostra, nessun verdetto.
*   **Controllo sul 50** (proposto da Claude, accettato dall'autore): 0 gradini distinti sopra i 1000 nits ed errore entro **2 punti** da quello del 27 dicembre (`out/hdr10plus-film/b`, 4,31%). Se no, nessun verdetto.
*   **43 è un candidato** solo se distingue almeno **2 gradini in più** e l'errore da 50 a 1000 nits non sale di oltre **2 punti**.
*   **Si riporta:** scarto dalla PQ di tutti i gradini, luce a 203 nits e massima, dove si ferma, gradini saturi.
*   **È INFO.** Alla fine Contrasto resta 50. "Distinto" è come nell'ADR 0052: oltre il 2% sopra l'ultimo distinto.

**Previsioni sulla luce a 203 nits, STIMATE, scritte prima:**

*   **Consigliere: circa −10%,** perché a Contrasto 38 Film perdeva il 16% e Gioco il 39% (MISURATI, ADR 0030, sezione 3e).
*   **Claude: più vicina al −30%** visto stasera in Gioco. L'ho scritta prima di guardare il dato a Contrasto 38; dopo averlo letto, la previsione del consigliere è fondata meglio della mia.
*   Sulle alte luci nessuna previsione.

**Limiti:** una cattura per caso; solo sfondo nero; metadati nostri, non di un film. Per questa prova la chiavetta passa dall'Xbox alla TV: se qualcosa si muove, si muove prima di tutte e due le catture. L'inclinazione è quella controllata in Gioco SDR (0,019) e non si ripete.

Script: `tools/v0/prove_finali.py film`. Passi: `tools/v0/README.md`, sezione 19.
