package io.github.sr3diaz.tvnitsmeter.core

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test
import java.io.File

class PqTest {
    // Tabella dorata da colour-science (patterns/pq_golden.csv), indipendente da Pq.kt. Gradle esegue i test da core/.
    private val golden = File("../patterns/pq_golden.csv").readLines().drop(1).map { row ->
        val (code, nits) = row.split(",")
        code.toInt() to nits.toDouble()
    }

    @Test
    fun `i nits di tutti i codici da 64 a 940 coincidono con la tabella dorata`() {
        assertEquals((64..940).toList(), golden.map { it.first })
        for ((code, nits) in golden) {
            // tolleranza relativa 1e-12: solo l'ultima cifra dei calcoli in virgola mobile può cambiare
            assertEquals(nits, Pq.nits(code), nits * 1e-12, "codice $code")
        }
    }

    @Test
    fun `dai nits di ogni codice si torna allo stesso codice`() {
        for (code in 64..940) assertEquals(code, Pq.code(Pq.nits(code)), "codice $code")
    }

    @Test
    fun `codici della tabella del design`() {
        val table = mapOf(0.0 to 64, 100.0 to 509, 203.0 to 573, 400.0 to 636, 1000.0 to 723, 4000.0 to 855, 10000.0 to 940)
        for ((nits, code) in table) assertEquals(code, Pq.code(nits), "$nits nits")
    }

    @Test
    fun `fuori dal range limitato a 10 bit si rifiuta`() {
        for (code in listOf(63, 941)) assertThrows(IllegalArgumentException::class.java) { Pq.nits(code) }
        for (nits in listOf(-0.001, 10000.001, Double.NaN)) assertThrows(IllegalArgumentException::class.java) { Pq.code(nits) }
    }
}
