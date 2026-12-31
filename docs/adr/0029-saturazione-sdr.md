# ADR 0029 — Saturazione SDR: Gioco confrontato con Film, fuori dall'app

*   **Stato:** accettato (autore, 2026-12-19), con quattro correzioni: minimo della parabola, S1 e canali deboli, luminosità del bianco, bianco senza pausa
*   **Data:** 2026-12-19
*   **Richiesta dell'autore:** portare i colori di Gioco SDR vicini a quelli di Film SDR (Colore 25) sul QN90A, con l'app di cattura della v0 e uno script. Niente `core`, niente app.
*   **Fonte:** `docs/design-m5b.md`, sezione 8 (metodo completo); catture del passo 2b e della v0; ADR 0011, 0012, 0024, 0026

> **Nota del 2026-12-23: riferimento del bianco IN DUBBIO, causa NON VERIFICATA.** Molto probabile che il 19 dicembre Film SDR avesse un bilanciamento diverso da 0; dichiarazione dell'autore, coerente con i RAW, valori non noti. L'autore l'ha rimesso a 0 il 2026-12-22, dopo le misure. Il guadagno di Gioco R0 V−11 B−13 potrebbe copiare una regolazione fatta a mano. I valori scelti con questo metodo restano come sono stati misurati. Prova e regole: ADR 0045.

## Contesto

In Gioco i colori sembrano troppo accesi e la modalità solo RGB non c'è, quindi il comando Colore non si regola col filtro blu. Film invece è già regolato così. Il telefono non può dire se un colore è giusto, ma può dire se è uguale a quello di Film: TV, pannello, sensore e posizione sono gli stessi.

Nel preambolo restano tre ID dopo il 12 (13–15) e servono anche per il video 203 e la misura rapida.

## Decisione

1.  **Il video della saturazione sta in un manifest a parte**, `tools/v0/saturazione.json`, con **ID 0**. Il numero 0 sta nei 4 bit del preambolo e non è mai stato usato.
    *   `patterns/manifest.json` non cambia, quindi nemmeno la sua impronta nei CSV. 13 va al video 203, 14 alla misura rapida, 15 resta libero.
    *   L'ID 0 resta riservato ai video di laboratorio e non entra mai nel manifest dell'app. L'app lo rifiuta da sola: un ID che non conosce dà `VIDEO_NON_VALIDO`.
    *   È l'unica eccezione a "`manifest.json` è l'unica fonte delle sequenze". Il video non si pubblica.
2.  **Grandezza confrontata:** per ogni patch e per ogni canale RAW, S della patch diviso S del bianco al 75% della stessa cattura. La distanza tra due catture, **E**, è in frazione del bianco (formula nella sezione 8.2).
3.  **Sotto il 3% del fondo scala** (ADR 0011) un canale debole, per esempio il blu di una patch rossa, si legge lo stesso a 133 ms. Vale **solo** in questo script e solo perché E è una differenza assoluta: un errore del 5% su un segnale così piccolo sposta meno dello 0,5% del bianco (STIMATO). Un canale così non entra nel controllo di linearità S1 e non fa scartare la patch; il report lo elenca.
4.  **Fronti su tutti e tre i canali.** Un cambio del 10% in almeno un canale è un fronte; le costanti dell'ADR 0026 non cambiano. Con il solo verde il passaggio dal bianco al giallo o al ciano può restare sotto il 10%.
5.  **Soglie S1–S6** nella sezione 8.4, scritte prima della misura. Dopo aver visto i dati si cambiano solo con un altro ADR (ADR 0015). Se S3 non passa, il metodo non vale e non si sceglie nessun valore di Colore.

## Precisazioni (2026-12-19, scrivendo lo script e prima di ogni misura)

Non cambiano le soglie S1–S6.

*   **Canale coperto da un altro canale saturo.** In una patch gialla il verde può essere già tagliato a 133 ms mentre il blu è ancora sotto il 3% a 33 ms. Anche quel blu si legge a 133 ms, se sta sotto il 60% del fondo scala. Nelle catture del video 12, rosso e blu a 133 e 33 ms stanno entro lo 0,6% fino a quel livello, anche col verde tagliato (MISURATO).
*   **Fronti: cambio minimo.** Oltre al 10% relativo, un fronte deve valere almeno il 10% della luce del preambolo in quel canale, cioè circa il 4% del bianco al 75% (STIMATO). Senza, il poco blu di una patch rossa che si assesta con il local dimming sembrerebbe un cambio di patch.
*   **Salti del lettore.** I canali accesi di ogni colore devono essere più luminosi di quelli spenti; se no la cattura si rifà.
*   **ffmpeg e i colori.** Senza dichiarare la matrice in ingresso ffmpeg converte Cb e Cr, e il rosso usciva al codice 192 invece di 204. L'ha trovato `verify.py`. Il filtro `setparams` lo evita e si usa solo nei video con patch colorate: nei video 1–12 cambierebbe i byte del file.

## Conseguenze

*   Il risultato dice "uguale a Film", mai "colore giusto". Se Film è sbagliato, Gioco copia l'errore.
*   Vale per questa TV, con il local dimming Basso e con la catena Xbox + VLC. Per i giochi è solo probabile.
*   `gen.py` e `verify.py` imparano le finestre colorate (Cb e Cr). I video 1–12 devono restare identici byte per byte: si controlla con `m5b-video.sha256`.

## Alternative

*   **ID 13 nel manifest dell'app:** respinta. Userebbe un ID su tre per un video che non entra nell'app, e cambierebbe l'impronta una volta in più.
*   **Usare i 4 bit della versione per avere altri ID:** respinta, cambierebbe il significato del preambolo in `core` senza bisogno.
*   **Saturazione come 1 − min/max, o matrice M⁻¹ dei primari di Film:** respinte. La prima può restare ferma se la TV taglia i canali a zero; la seconda non serve per sapere quanto due catture sono diverse.
