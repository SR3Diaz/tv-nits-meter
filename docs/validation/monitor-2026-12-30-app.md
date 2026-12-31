# Prova dell'app vera su un monitor da PC, con il video originale

**Stato: regole e previsioni scritte il 2026-12-30, prima delle misure; regola del passo 3 corretta dall'autore lo stesso giorno, sempre prima. Misure fatte lo stesso giorno: vedi Esito.**

Serve a due cose: provare l'app intera, compresa la prova breve dei tempi (ADR 0058), su uno schermo vero, e capire perché il 22 dicembre l'app aveva rifiutato questo monitor (`monitor-2026-12-22.md`). **Non sostituisce la LG:** la release resta ferma fino a quella prova.

## Cosa si sa già

Monitor **Samsung S24F350**, 1920×1080, 60 Hz. Il 28 dicembre il consigliere ha fatto due catture con l'app della v0 e il **video 12 HEVC originale**. Impostazioni riferite, non rilette da Claude: Contrasto circa 75, Gamma "Modalità 2". Ricontrollate il 30 dicembre su copie identiche in `out/monitor-2026-12-28/`:

| Cattura | Gamma media | Grigi letti | Grigio al 90% / bianco | Nero / bianco |
|---|---|---|---|---|
| `gamma-1` | 2,292 | 8 su 8 | 0,788 | 0,117% |
| `gamma-2` | 2,293 | 8 su 8 | 0,790 | 0,116% |

Tutto MISURATO, dallo **script**. Riletti dal codice dell'app sul PC: stessi numeri, nessuna differenza. Sfarfallio nei bianchi 0,00–0,01%. La cattura `gamma-corretta` non si usa: lì era corretto il video, non il monitor.

Il 22 dicembre, con lo stesso video, il grigio al 90% faceva 0,948 del bianco e l'app diceva SINCRONIA_PERSA. Il Contrasto di quella sera non è stato annotato.

## Condizioni

*   Telefono Oppo Find X9 sul treppiede, fermo per tutta la prova; stanza buia; monitor acceso da almeno 30 minuti.
*   Schermo a 60 Hz, HDR e luce notturna di Windows spenti, nessuna notifica. L'autore legge nel menu **Contrasto, Gamma e Luminosità** prima di cominciare.
*   Video 12 HEVC originale (SHA-256 `bb4b8739…25818ed69`), mostrato con ffplay come il 28 dicembre: stesso filtro, solo la conversione a RGB pieno, nessuna correzione.
*   Per la prova breve lo schermo mostra fermo il fotogramma del primo bianco (secondo 34). Manda allo schermo lo stesso valore del video, 253 su 255.
*   App vera (0.9.0-beta, build di prova). Nell'app una TV a parte, **"Monitor S24F350"**, con modalità "Contrasto 75" e "Contrasto 100".

## Passi e previsioni

| Passo | Cosa | Previsione |
|---|---|---|
| 1 | **Prova i tempi**, bianco fermo, Contrasto 75 | sfarfallio molto sotto il 3%; tempi 8,33 / 33,3 / 133 ms |
| 2 | **Misura intera**, Contrasto 75 | accettata, 8 grigi su 8; gamma media vicina a 2,29 |
| 3 | **Solo il Contrasto a 100**, stessa misura con gli stessi tempi | SINCRONIA_PERSA, nessun numero |
| 4 | Contrasto rimesso al valore letto all'inizio | — |

## Regole, scritte prima

*   **"Vicina a 2,29"** vuol dire entro 0,05. È un limite solo per questa previsione, non una soglia dell'app né un'accuratezza.
*   **Numeri dell'app e dello script** sulla stessa misura devono essere uguali. Se no ci si ferma.
*   **Passo 1 fallito** (prova da ripetere): si ripete una volta. Se sceglie 10/40/120 si scrive e si continua con quei tempi.
*   **Passo 2 rifiutato:** ci si ferma, si scrive il motivo e il passo 3 non si fa.
*   **Passo 3, SINCRONIA_PERSA:** il Contrasto **da solo basta** a causare il rifiuto.
*   **È anche la causa del 22 dicembre** solo se nella misura rifiutata tornano i grigi di allora, ognuno entro 0,02: **0,948** al 90%, **0,750** all'80%, **0,565** al 70%. Se no, la causa del 22 dicembre resta NON VERIFICATA.
*   **Passo 3, qualunque altro esito:** la causa del 22 dicembre resta NON VERIFICATA.
*   **Prima di ogni cattura il menu del monitor è chiuso.** Dopo il cambio di Contrasto si ricontrolla che il telefono non si sia mosso: la mira sul bianco fermo, prima e dopo, deve essere la stessa.
*   Una misura disturbata (notifica, finestra sopra il video, telefono toccato) si rifà e si scrive perché.

## Esito

Misure del 2026-12-30. **Menu letto dall'autore:** Contrasto 75, Gamma "Modalità 2", Luminosità scritta come "1000", letta come 100; confermata dopo dall'autore (vedi in fondo). Un solo schermo in uso, 1920×1080 a 60 Hz; luce notturna spenta (letti da Windows). Tutto MISURATO.

| Passo | Previsione | Esito |
|---|---|---|
| 1. Prova i tempi, Contrasto 75 | sfarfallio molto sotto il 3%, tempi 8,33 / 33,3 / 133 ms | **come previsto:** 0,0% e quei tempi, due volte |
| 2. Misura intera, Contrasto 75 | accettata, 8 grigi su 8, gamma entro 0,05 da 2,29 | **come previsto:** OK, 8 su 8, gamma **2,295**, nessun avviso |
| 3. Solo Contrasto a 100, stessi tempi | SINCRONIA_PERSA | **come previsto:** SINCRONIA_PERSA, nessun numero |
| 4. Contrasto rimesso a 75 | — | sì, per la seconda serie |

**App e script** sulla misura a Contrasto 75: 25 numeri su 25 uguali (gamma media, rapporti, gamme, assestamenti).

Luce di ogni grigio rispetto ai bianchi vicini (`out/monitor-app/rapporti.py`):

| Misura | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Primo bianco (DN/s) |
|---|---|---|---|---|---|---|---|---|---|
| Contrasto 75, app | 0,791 | 0,600 | 0,436 | 0,311 | 0,201 | 0,121 | 0,064 | 0,025 | 15283 |
| Contrasto 100, app (rifiutata, solo INFO) | 0,938 | 0,714 | 0,520 | 0,374 | 0,240 | 0,145 | 0,075 | 0,029 | 15395 |
| 22 dicembre, `app-1` (rifiutata) | 0,948 | 0,750 | 0,565 | 0,412 | 0,278 | 0,174 | 0,096 | 0,042 | 15251 |

**Che cosa si può dire, con le regole scritte prima:**

*   **Il Contrasto da solo basta a causare il rifiuto.** È cambiato solo quello, e l'app è passata da OK a SINCRONIA_PERSA.
*   **Con queste misure la causa del 22 dicembre resta NON VERIFICATA** (vedi anche la seconda serie). Il 90% torna (0,938 contro 0,948), ma l'80% e il 70% no: 0,036 e 0,045 di differenza, il limite era 0,02.
*   INFO: a Contrasto 100 quasi tutti i grigi salgono di circa il 19–20% e il bianco resta quasi fermo, quindi i toni chiari si avvicinano al bianco. Il 22 dicembre salivano di più i grigi scuri: forse era diversa anche un'altra impostazione, per esempio la Gamma. È un'ipotesi, NON VERIFICATA.

**Il telefono non si è mosso in modo apprezzabile:** i quattro quadranti sul bianco, prima e dopo il cambio di Contrasto, coincidono entro lo 0,4%.

**Due misure a vuoto, scartate ma non cancellate:** nella prima il video non era partito per un errore dello script di Claude; nella seconda la cattura è partita con il bianco fermo, 15 secondi senza video. L'app le ha rifiutate tutte e due. Non contano per i passi 2 e 3.

**Limiti:** un solo monitor, una sola misura per ogni valore di Contrasto, una sola posizione. Non sostituisce la LG. Copie in `out/monitor-app/`, fuori da git.

## Seconda serie: Gamma Modalità 1 e correzione NVIDIA

**Regole e previsioni scritte il 2026-12-30, prima di queste misure** (richiesta dell'autore; previsioni del consigliere). Stesso telefono, stessa posizione, stesso video, stessi tempi 8,33 / 33,3 / 133 ms. Gamma del pannello NVIDIA a 1,00, tranne che nella misura c.

| Misura | Monitor | NVIDIA | Previsione |
|---|---|---|---|
| a | **Gamma Modalità 1**, Contrasto 75 | 1,00 | gamma circa 2,08, se il 22 dicembre il monitor era in Modalità 1 (ipotesi) |
| b | Modalità 1, **solo il Contrasto a 100** | 1,00 | SINCRONIA_PERSA, con i grigi del 22 dicembre |
| c | Modalità 2, Contrasto 75 | **1,04** | gamma circa 2,20 |

*   **a) "È 2,2?"** Sì solo se la gamma media è entro 0,05 da 2,2, cioè tra 2,15 e 2,25. La previsione 2,08 torna se la misura è entro 0,05 da 2,08.
*   **a) rifiutata:** si scrive il motivo, b) si salta e si passa a c).
*   **b) I grigi tornano** solo se il 90%, l'80% e il 70% sono **ognuno** entro 0,02 da 0,948, 0,750 e 0,565.
*   **a) accettata, b) rifiutata con SINCRONIA_PERSA e grigi che tornano:** Modalità 1 con Contrasto 100 **riproduce** il rifiuto del 22 dicembre. È la spiegazione più probabile, ma non è una prova: le impostazioni di quella sera non erano annotate.
*   **Qualunque altro esito di b):** la causa del 22 dicembre resta NON VERIFICATA.
*   **c)** La previsione torna se la gamma media è entro 0,05 da 2,20.
*   **App e script** sulle misure accettate devono dare gli stessi numeri. Se no ci si ferma.
*   **Prima di ogni cattura:** menu del monitor chiuso e controllo che il telefono non si sia mosso. I quattro quadranti sul bianco devono coincidere entro l'1% con la misura a Contrasto 75 della prima serie. Se no ci si ferma e si dice.
*   Una misura disturbata o a vuoto si rifà, si scrive perché e non si cancella.
*   0,05, 0,02 e 1% sono limiti solo per queste previsioni, non soglie dell'app né accuratezze.

### Esito della seconda serie

Misure del 2026-12-30. Tutto MISURATO.

| Misura | Esito dell'app | Gamma media | Previsione |
|---|---|---|---|
| a. Modalità 1, Contrasto 75 | OK, 8 grigi su 8 | **2,110** | **torna** (2,08, differenza 0,03). **Non è 2,2:** è fuori da 2,15–2,25 |
| b. Modalità 1, Contrasto 100 | SINCRONIA_PERSA | nessun numero | **torna**, grigi compresi |
| c. Modalità 2, Contrasto 75, NVIDIA 1,04 | OK, 8 grigi su 8 | **2,220** | **torna** (2,20, differenza 0,02) |

Luce di ogni grigio rispetto ai bianchi vicini:

| Misura | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 20% | Primo bianco (DN/s) |
|---|---|---|---|---|---|---|---|---|---|
| a | 0,809 | 0,631 | 0,472 | 0,348 | 0,233 | 0,146 | 0,079 | 0,033 | 15244 |
| b (rifiutata, solo INFO) | 0,937 | 0,734 | 0,550 | 0,404 | 0,272 | 0,170 | 0,090 | 0,038 | 15424 |
| 22 dicembre, `app-1` (rifiutata) | 0,948 | 0,750 | 0,565 | 0,412 | 0,278 | 0,174 | 0,096 | 0,042 | 15251 |
| c | 0,798 | 0,614 | 0,448 | 0,326 | 0,213 | 0,130 | 0,069 | 0,028 | 15349 |

*   **Modalità 1 con Contrasto 100 riproduce il rifiuto del 22 dicembre.** I tre grigi della regola differiscono di 0,011, 0,016 e 0,015 (limite 0,02). **È la spiegazione più probabile, non una prova:** le impostazioni di quella sera non erano annotate.
*   **App e script:** 25 numeri su 25 uguali, sia in a) sia in c). Nessun avviso, nessuna cattura fallita.
*   **Telefono fermo:** quadranti entro lo 0,41% dalla misura a Contrasto 75 della prima serie (limite 1%). Prima di ogni cattura si è guardata solo l'anteprima. I quadranti si leggono dalla cattura, quindi il controllo con l'1% è stato fatto subito dopo e non prima, come diceva la regola.
*   **Correzione NVIDIA:** i valori 1,00 e 1,04 sono quelli impostati dall'autore. La curva letta da Windows (`GetDeviceGammaRamp`) dice 1,00 in tutti e due i casi: **non vede questa correzione** e non vale come controllo. L'1,04 risulta salvato nelle impostazioni NVIDIA, e che agisca lo mostra la misura: da 2,295 a 2,220.
*   **Luminosità del monitor:** **100**, il valore di fabbrica, confermato dall'autore il 2026-12-30, dopo le misure. Durante queste misure aveva scritto "1000" e il menu non era stato riletto.

**Limiti:** una sola misura per ogni impostazione, un solo monitor, una sola posizione. I valori valgono per questo monitor e questa scheda video.
