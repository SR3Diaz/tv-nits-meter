# Limiti del metodo: i numeri citati nel README e nell'app

**Solo INFO, 2026-12-30.** Nessuna soglia, nessun calcolo e nessun esito cambiano. I punti vengono dalla revisione del metodo fatta dal consigliere dell'autore. I numeri qui sotto sono stati **rifatti** con uno script a parte (`python tools/v0/limiti_metodo.py out`) e coincidono con i suoi, salvo dove è scritto.

**MISURATO:** letto dalle catture vere. **CALCOLATO:** un conto o una simulazione, con le ipotesi scritte. Nessun colorimetro.

## 1. Le parentesi e gli scarti piccoli

L'app dice "più chiaro" o "più scuro" quando tutti e quattro i quadranti sono d'accordo. I quadranti vedono solo le differenze **dentro** la zona. Un effetto uguale in tutti e quattro (scena, angolo, nero, fotocamera) non lo vedono.

*   **MISURATO:** su 63 catture del video 12 e tre riferimenti ci sono 1313 giudizi così. **161 hanno uno scarto sotto l'1% di luce e 392 sotto il 2%.** Il consigliere ne conta 172 e 413 su 1398, con 66 catture.
*   Gli effetti qui sotto possono spostare un grigio di altrettanto. Per questo app e README dicono di non prendere sul serio gli scarti sotto il 2% di luce.

## 2. Il grigio al 90%

*   **CALCOLATO:** al 90% l'1% di luce sposta la gamma di 0,094. Sulla media questo grigio pesa pochissimo.
*   **Un falso "prima / dopo", MISURATO** (QN90A, Luminosità da 25 a 30, ADR 0049):

    | Grigio al 90% | 25 | 30 | Differenza |
    |---|---|---|---|
    | Con i tempi dell'app | 2,179 | 2,226 | **+0,047**, circa lo 0,5% di luce |
    | Solo con il tempo da 8,33 ms | 2,209 | 2,212 | +0,003 |

    La TV era quasi uguale; il salto viene dai tempi di posa diversi usati per bianco e grigio. Per questo l'app dice che, nel prima / dopo, lì un cambio sotto l'1% di luce può venire dalla fotocamera.
*   **A4, HEVC contro H.264, MISURATO:**

    | | HEVC | H.264 | Ripetizione | Differenze |
    |---|---|---|---|---|
    | Con i tempi dell'app | 2,236 | 2,166 | 2,171 | −0,070 e −0,065 |
    | Solo con 8,33 ms | 2,217 | 2,166 | 2,171 | **−0,051 e −0,046** |

    Circa **0,02** viene dai tempi di posa. Il resto è senza causa. **A4 resta FAIL:** il limite (0,05) si applica alla misura dell'app e non si riapre.

## 3. Telefono poco fuori posto

**CALCOLATO:** un lato lungo della zona di misura cade fuori dal rettangolo, sullo sfondo del video 12. Gamma vera 2,2, nero della TV zero.

| Parte della zona fuori | Il controllo del riempimento (3%) | Gamma media | Grigio al 20% | Nero / bianco |
|---|---|---|---|---|
| 0,5% | passa (0,46%) | 2,186 | +3% di luce | 0,10% |
| 1% | passa (0,92%) | 2,173 | +7% | 0,20% |
| 2% | passa (1,86%) | 2,147 | +14% | 0,41% |
| 3% | passa (2,81%) | **2,121** | +21% | 0,62% |
| 3,5% | rifiutata (3,30%) | — | — | — |

*   Il controllo guarda i bianchi, dove lo sfondo pesa poco; accanto al grigio al 20% lo sfondo è molto più luminoso del grigio.
*   Quindi una misura accettata può essere più bassa **fino a circa 0,08**. È una simulazione: la prova vera è la "prova 2" sulla LG (ADR 0057). **Esito (2026-12-30, `m5b.md`): PASS.** Con il bordo appena fuori dalla zona la media cambia di 0,005; con una striscia sottile dentro, l'app rifiuta (riempimento 8,2%). Nessuna misura tra l'1% e il 3%: il caso della tabella resta una simulazione, NON VERIFICATO su una TV.

## 4. LCD con il nero alto

**CALCOLATO** con la formula ITU-R BT.1886, la stessa scritta in `colour-science`. Una TV che segue la curva **alla perfezione**, ma con questo nero, darebbe:

| Nero / bianco | Dove l'abbiamo visto | Gamma media sui nostri otto grigi |
|---|---|---|
| 0,020% | circa quello del QN90A | 2,27 |
| 0,110% | | 2,14 |
| 0,146% | patch nera della LG 42LA620S (`m5b.md`) | 2,11 |

Quindi su una LCD con il nero alto una gamma sotto 2,4 **può essere normale**, anche se l'app la dice "più chiara" di 2,4. Quanto del nero misurato sia della TV e quanto riflesso o alone non si sa. L'app non lo sottrae.

## 5. Angolo di visione, pannelli VA

A circa 2 cm la zona misurata guarda lo schermo anche di lato, pure con il telefono dritto. **CALCOLATO** da catture del QN90A con inclinazioni diverse, supponendo che la gamma cambi con il quadrato dell'angolo:

| Catture | Gamma media, a telefono dritto | Grigio al 20% |
|---|---|---|
| 28 dicembre, 6 catture | −0,027 (da −0,023 a −0,032 togliendone una) | +6,4% di luce |
| 26 dicembre, 3 catture | −0,038 | +7,5% |

*   Quindi i grigi scuri possono risultare **più chiari di come si vedono di fronte**, e l'app non può accorgersene.
*   **Limiti:** le inclinazioni vere non sono mai state misurate, le ricava il conto; le catture sono poche e sono state scelte dopo. Una terza serie, in Film, non bastava per il conto ed è stata scartata dal consigliere. Che il QN90A 50" sia un VA viene da recensioni. Sugli altri pannelli VA è NON VERIFICATO. La prova dedicata è dopo la release.
