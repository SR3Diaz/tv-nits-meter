package io.github.sr3diaz.tvnitsmeter.core

/**
 * Tutte le soglie della misura (CONSTRAINTS.md): si cambiano solo con un ADR nello stesso commit.
 * "v0" = confermata o misurata sul Find X9 e sul QN90A (docs/validation/v0.md); "provvisoria" = non ancora provata.
 */
object Thresholds {
    // Zona valida, frazione del fondo scala (bianco − nero). v0: 3% dall'ADR 0011 (zona larga 21×); 80% pixel per pixel.
    const val VALID_LOW = 0.03
    const val VALID_HIGH = 0.80

    // Frame saturo se più dello 0,1% dei pixel della zona supera l'80% (sezione 5). v0.
    const val SAT_MAX_FRACTION = 0.001

    // Linearità A1: mediana dei rapporti tra frame consecutivi di gradini vicini entro 1 ± 2%. v0 (ADR 0012).
    const val LINEARITY_TOL = 0.02

    // Sfarfallio: CV delle differenze relative tra frame validi consecutivi dello stesso gradino. v0: massimo 1,18%.
    const val CV_MAX = 0.03

    // Profilo per righe per il banding (solo mostrato, ADR 0012): righe mediate a gruppi di 8, ombreggiatura tolta
    // con un polinomio di grado 4 (con una retta restava un banding finto del 28%). v0.
    const val ROW_BIN = 8
    const val SHADING_DEGREE = 4

    // Riempimento (ADR 0013): forma dei quadranti della patch rispetto a quella della patch a 203 della sessione;
    // oltre il 3% NON_RIEMPITA. Provvisoria. v0: finestre buone 0,06–0,5%, all'1% centrata 2,2%, al 2% fuori centro 4,3%.
    const val FILL_MAX = 0.03

    // Gradino pieno: almeno il 90% dei suoi frame validi, sennò entrano solo i frame dal lato giusto del bordo
    // (+1,3% su S nella v0). ADR 0012, S1.
    const val FULL_STEP = 0.90

    // S parte 1 s dopo l'inizio della patch: prima ci sono rampa e lampo di accensione (fino a +46%). ADR 0012, S2.
    const val SETTLE_S = 1.0

    // Scala di esposizioni: 4 tempi in progressione ×4 (escursione 64×), almeno 2 gradini validi per avere un numero.
    const val LADDER_STEPS = 4
    const val LADDER_RATIO = 4.0
    const val MIN_VALID_STEPS = 2

    // Sfalsamento delle durate del frame, solo verso l'alto, contro l'aggancio al PWM. Provvisoria: il Find X9 ignora la
    // durata chiesta (15 RAW al secondo fissi), quindi lì non ha effetto.
    const val STAGGER_MAX = 0.03

    // Centratura della calibrazione (D1): il tempo centrale porta 203,7 nits al 20% del fondo scala. Senza k si stima
    // con t = K · N² / (L · ISO) (ISO 2720, K = 12,5) moltiplicato per il fattore misurato nella v0: 11,2–11,6 col
    // supporto fermo (STIMATO, serve solo a scegliere i tempi, mai ai nits).
    const val CAL_CENTER_FRACTION = 0.20
    const val METER_K = 12.5
    const val NOMINAL_FACTOR = 11.4

    // Misura (A2): il gradino più lungo porta 150 nits al 50% del fondo scala; copertura dichiarata circa 36–3840 nits.
    const val MEASURE_LONGEST_NITS = 150.0
    const val MEASURE_LONGEST_FRACTION = 0.50

    // Frame "acceso" sopra circa 10 nits (sezione 7), convertiti in segnale con k o con la stima nominale.
    // v0, 10 catture: nero tra le patch sotto 3 nits nel 99% dei frame (massimo circa 5), tratto vero più debole
    // (impulsi del preambolo HDR) con picco da 126 nits in su; durate dei tratti uguali a quelle col 19 dello script.
    // Il 19 lascerebbe poco margine agli impulsi SDR (circa il 20% del bianco SDR della TV).
    const val ON_NITS = 10.0

    // Durata di ogni tratto entro ±10% di quella del manifest, sennò SINCRONIA_PERSA (sezione 7). Provvisoria.
    const val SYNC_TOL = 0.10

    // Calibrazione: rapporti 203/100 e 400/203 entro il 5% di 2,039 e 1,971, sennò FORMA_PQ. v0: −2,7%…+0,4%.
    const val PQ_RATIO_TOL = 0.05

    // Picco: media più alta su 3 frame validi consecutivi nei primi 3 s; almeno 10 frame validi in quei 3 s, sennò
    // POCHI_FRAME (v0: minimo 22). Sustained: media degli ultimi 5 s di una patch da 32 s.
    const val PEAK_FRAMES = 3
    const val PEAK_WINDOW_S = 3.0
    const val MIN_FRAMES_PEAK_WINDOW = 10
    const val SUSTAINED_LAST_S = 5.0

    // Avvisi che non tolgono il numero: c spostato oltre il 5% a parità di modalità (C_CAMBIATO); R/G o B/G oltre il 5%
    // da quelli della calibrazione (SPETTRO_DIVERSO). Provvisorie.
    const val C_CHANGE_MAX = 0.05
    const val SPECTRUM_TOL = 0.05

    // Ripetibilità: dispersione dei rapporti solo con almeno 3 misure in sessioni diverse (G4).
    const val MIN_REPEATS = 3

    // Gamma SDR, solo video con lo sfondo (ADR 0024): scala lenta fissa di 1, 4 e 16 periodi di 1/120 s, e un numero già
    // con un gradino valido se ogni coppia di gradini attraversata è lineare nella stessa cattura. Provvisorie; passo 2b:
    // CV massimo 0,35%, A1 massimo 0,77%.
    val GAMMA_STEPS_S = listOf(1, 4, 16).map { it / 120.0 }
    const val GAMMA_MIN_VALID_STEPS = 1

    // Seconda scala, 1, 4 e 12 periodi di 1/100 s, scelta dalla prova breve se con la prima lo sfarfallio supera CV_MAX
    // (ADR 0058; LG 42LA620S: 5,6-5,7% con la prima, sotto il 2% con questa). SCALE_TOL: quanto i tempi usati dalla
    // camera possono allontanarsi da quelli chiesti per riconoscere la scala.
    val GAMMA_STEPS_100_S = listOf(1, 4, 12).map { it / 100.0 }
    const val SCALE_TOL = 0.01

    // Gamma: frame che entrano nella media, dal secondo 1 alla fine della patch; sotto, POCHI_FRAME (ADR 0027).
    const val GAMMA_MIN_FRAMES = 10

    // Fronti tra le patch senza nero in mezzo (ADR 0026): cambio di S di almeno il 10% tra le mediane di 3 frame utili
    // prima e dopo. Un frame è utile per i fronti, mai per i numeri, da 0,2% del fondo scala. Gli ultimi 0,2 s prima di
    // un fronte non entrano nei numeri: la TV sta già cambiando. Confermate al passo 2b (docs/validation/m5b.md).
    const val EDGE_MIN_CHANGE = 0.10
    const val EDGE_MIN_FRAC = 0.002
    const val EDGE_FRAMES = 3
    const val EDGE_GUARD_S = 0.2

    // Segnalazione: oltre 6000 caratteri l'URL della issue si apre col solo titolo e il corpo va negli appunti (sezione 10).
    const val ISSUE_URL_MAX = 6000
}
