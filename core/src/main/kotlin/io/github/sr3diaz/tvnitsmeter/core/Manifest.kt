package io.github.sr3diaz.tvnitsmeter.core

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** Sequenze dei video (patterns/manifest.json, copiato nell'app in fase di build). Sezione 7 del design. */
@Serializable
data class Manifest(
    val schemaVersion: Int,
    val fps: Int,
    val leadS: Double,
    val gapS: Double,
    val preamble: Preamble,
    val sequences: List<Sequence>,
) {
    @Serializable
    data class Preamble(
        val startS: Double,
        val bit0S: Double,
        val bit1S: Double,
        val pauseS: Double,
        val idBits: Int,
        val versionBits: Int,
    )

    /**
     * [surround]: presente solo nei video con lo sfondo al posto del nero tra le patch (ADR 0026), che si riconoscono
     * dai fronti. [masterDisplay], [maxCll] e [maxFall]: metadati HDR, da mostrare con la curva PQ (ADR 0025).
     */
    @Serializable
    data class Sequence(
        val id: Int,
        val version: Int,
        val transfer: String,
        val segments: List<Segment>,
        val surround: Surround? = null,
        val masterDisplay: String? = null,
        val maxCll: Int? = null,
        val maxFall: Int? = null,
    ) {
        /** Massimo del mastering in nits; null se il video non lo dichiara. In x265 L(massimo,minimo) è in 0,0001 nits. */
        val masteringMaxNits: Double?
            get() = masterDisplay?.substringAfter("L(")?.substringBefore(',')?.toDoubleOrNull()?.div(10_000)
    }

    /** APL di prova in luce lineare e gamma nominale con cui gen.py calcola lo sfondo di ogni segmento. */
    @Serializable
    data class Surround(val aplLight: Double, val gamma: Double)

    /** [nits] è null nel video SDR, dove il codice 940 è il bianco e non ha nits assoluti. */
    @Serializable
    data class Segment(
        val role: String,
        val code: Int,
        val nits: Double?,
        val windowPct: Int,
        val durationS: Double,
        val sustained: Boolean,
    )

    /** Prima versione del video [id]. */
    fun sequence(id: Int): Sequence? = sequences.find { it.id == id }

    /** Versione esatta letta dal preambolo: il video 12 ne ha due, HEVC a 10 bit e H.264 a 8 bit (ADR 0042). */
    fun sequence(id: Int, version: Int): Sequence? = sequences.find { it.id == id && it.version == version }

    companion object {
        /** Impronta del manifest nell'intestazione dei CSV: dice con quali video è stata fatta la cattura. */
        fun sha256(text: String): String =
            java.security.MessageDigest.getInstance("SHA-256").digest(text.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }

        // Campi che servono solo a gen.py e verify.py (codifica, codice dello sfondo) restano fuori.
        private val json = Json { ignoreUnknownKeys = true }

        fun parse(text: String): Manifest =
            json.decodeFromString<Manifest>(text).also {
                require(it.schemaVersion == 1) { "manifest con schemaVersion ${it.schemaVersion}, l'app legge solo la 1" }
            }
    }
}
