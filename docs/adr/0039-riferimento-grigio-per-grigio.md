# ADR 0039 — Riferimento a scelta (2,2, 2,4 o sRGB), confrontato grigio per grigio

*   **Stato:** accettato (autore, 2026-12-22). Le parole "troppo chiaro" / "troppo scuro" sono cambiate con l'ADR 0044; la regola no.
*   **Data:** 2026-12-22

## Contesto

Con la sola gamma media una curva sRGB si scambia per una 2,2. Sui nostri otto grigi sRGB dà **2,16** con la retta pesata dell'app (2,22 con la media semplice). I singoli grigi invece sono diversi: al 20% sRGB è più chiara di 2,2 del 14%, al 60% è più scura del 2%.

## Decisione

1.  **Riferimenti:** 2,2, 2,4 e sRGB (formula di IEC 61966-2-1, con il tratto dritto vicino al nero). Si scelgono guardando il risultato: non cambiano la misura e non stanno nel CSV.
2.  **Per ogni grigio** si dà lo scarto di luce dal riferimento, in percento: positivo se il grigio è più chiaro.
3.  **Accanto c'è sempre l'intervallo dei quattro quadranti** della zona, cioè lo scarto più basso e quello più alto. Se mancano i quadranti, lo scarto non si mostra.
4.  **Esito, senza tolleranze scelte da noi:**
    *   tutti e quattro i quadranti sopra il riferimento: "troppo chiaro";
    *   tutti e quattro sotto: "troppo scuro";
    *   riferimento dentro l'intervallo: **"non si distingue dal riferimento"**. Mai "giusto": un intervallo largo vuol dire lettura poco precisa, non TV a posto.
5.  **È solo la curva della luce, mai i colori.** Una TV può seguire 2,2 e avere colori sbagliati: si scrive accanto al risultato.
6.  Finché mancano i dati della LG, tutto questo è **INFO**.

## Limite

I quadranti mostrano quanto cambia la lettura da una parte all'altra della patch, non tutti gli errori. Un errore uguale in tutti e quattro, come la luce parassita della stanza, non allarga l'intervallo. Quanto sia grande è NON VERIFICATO.

Nemmeno le differenze tra due serate allargano l'intervallo. Per Gioco 13 / 38 (MISURATO, due serate) il grigio al 90% è passato da +0,4% a +1,0% rispetto a 2,2, con quadranti larghi circa 0,1 punti: "troppo chiaro" può voler dire uno scarto che un'altra sera non si ripete. L'app lo scrive sotto la tabella.
