package io.github.sr3diaz.tvnitsmeter.core

import kotlinx.serialization.SerializationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.util.UUID

/**
 * Elenco delle TV (sezione 8, ADR 0010): l'unico file JSON dell'app, nella sua cartella privata. [Tv.id] lega i CSV
 * della stessa TV per la ripetibilità (G4); [Tv.brand] sceglie la lista di controllo.
 */
@Serializable
data class TvList(val schemaVersion: Int, val tvs: List<Tv>) {
    @Serializable
    data class Tv(val id: String, val label: String, val brand: String)

    fun add(label: String, brand: String): TvList {
        require(label.isNotBlank()) { "nome della TV vuoto" }
        return copy(tvs = tvs + Tv(UUID.randomUUID().toString(), label.trim(), brand))
    }

    fun encode(): String = Json.encodeToString(serializer(), this)

    companion object {
        val EMPTY = TvList(1, emptyList())

        /** null se lo schema è sconosciuto o il file è rovinato: l'app allora non lo legge e non lo sovrascrive. */
        fun parse(text: String): TvList? = try {
            Json.decodeFromString(serializer(), text).takeIf { it.schemaVersion == 1 }
        } catch (_: SerializationException) {
            null
        } catch (_: IllegalArgumentException) {
            null
        }
    }
}
