// Test di floor-guard.mjs: per ogni regola del floor (CONSTRAINTS.md) un diff con la violazione e uno pulito.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync, mkdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { checkDiff, parseDiff } from "./floor-guard.mjs";

const SCRIPT = fileURLToPath(new URL("./floor-guard.mjs", import.meta.url));

// Un file del diff: stato A (aggiunto), M (modificato) o D (cancellato), righe aggiunte e tolte.
const f = (path, added = [], removed = [], status = "M") => ({ path, status, added, removed });
const rules = (files, messages = "") => checkDiff(files, messages).map((v) => v.rule);

test("diff pulito: nessuna violazione", () => {
  assert.deepEqual(rules([f("core/src/main/kotlin/A.kt", ["val x = 1"])]), []);
});

test("soppressioni nel codice", () => {
  for (const [path, line] of [
    ["core/src/main/kotlin/A.kt", '@Suppress("UNUSED")'],
    ["app/src/main/kotlin/B.kt", '@SuppressLint("NewApi")'],
    ["app/src/main/res/layout/a.xml", 'tools:ignore="HardcodedText"'],
    ["patterns/gen.py", "import os  # noqa: F401"],
    ["patterns/gen.py", "x = y  # type: ignore"],
  ]) {
    assert.deepEqual(rules([f(path, [line])]), ["soppressione"], line);
  }
  assert.deepEqual(rules([f("app/lint-baseline.xml", ["<issues/>"], [], "A")]), ["soppressione"]);
});

test("le soppressioni scritte nei documenti non contano", () => {
  assert.deepEqual(rules([f("CONSTRAINTS.md", ["niente `@Suppress` né `# noqa`"])]), []);
});

test("test saltati", () => {
  for (const [path, line] of [
    ["core/src/test/kotlin/ATest.kt", "@Ignore"],
    ["core/src/test/kotlin/ATest.kt", "@Disabled"],
    ["core/src/test/kotlin/ATest.kt", "assumeTrue(x)"],
    ["patterns/test_manifest.py", "@pytest.mark.skip"],
    ["patterns/test_manifest.py", "@pytest.mark.xfail"],
    [".github/workflows/ci.yml", "run: ./gradlew build -x test"],
    ["core/build.gradle.kts", 'tasks.test { exclude("**/SlowTest*") }'],
  ]) {
    assert.deepEqual(rules([f(path, [line])]), ["test-saltato"], line);
  }
  assert.deepEqual(rules([f("core/build.gradle.kts", ['implementation(libs.x) { exclude(group = "a") }'])]).includes("test-saltato"), false);
  const testDep = 'testImplementation("org.junit:junit:4.13") { exclude(group = "org.hamcrest") }';
  assert.equal(rules([f("core/build.gradle.kts", [testDep])]).includes("test-saltato"), false);
  assert.deepEqual(rules([f("core/build.gradle", ["test { exclude '**/SlowTest*' }"])]), ["test-saltato"]);
});

test("test cancellato senza motivo nel commit", () => {
  const del = [f("core/src/test/kotlin/PqTest.kt", [], ["class PqTest"], "D")];
  assert.deepEqual(rules(del), ["test-cancellato"]);
  assert.deepEqual(rules(del, "Tolto PqTest\n\nTest-removal-reason: sostituito da PqGoldenTest"), []);
});

test("asserzioni tolte senza motivo nel commit", () => {
  const less = [f("core/src/test/kotlin/PqTest.kt", ["assertEquals(1, x)"], ["assertEquals(1, x)", "assertTrue(y)"])];
  assert.deepEqual(rules(less), ["asserzioni-tolte"]);
  assert.deepEqual(rules(less, "Test-removal-reason: y era duplicata"), []);
  const py = [f("scripts/test_honesty_check.py", [], ["    assert bad_lines(x) == []"])];
  assert.deepEqual(rules(py), ["asserzioni-tolte"]);
  const same = [f("core/src/test/kotlin/PqTest.kt", ["assertEquals(2, x)"], ["assertEquals(1, x)"])];
  assert.deepEqual(rules(same), []);
});

test("lavoro lasciato a metà", () => {
  for (const [path, line] of [
    ["core/src/main/kotlin/A.kt", "fun f(): Int = TODO()"],
    ["patterns/gen.py", "raise NotImplementedError"],
    ["core/src/main/kotlin/A.kt", "} catch (e: IOException) {}"],
    ["patterns/gen.py", "except OSError: pass"],
    ["patterns/gen.py", "    pass  # stub"],
  ]) {
    assert.deepEqual(rules([f(path, [line])]), ["lavoro-a-meta"], line);
  }
});

test("catch ed except vuoti scritti su più righe", () => {
  for (const [path, lines] of [
    ["core/src/main/kotlin/A.kt", ["} catch (e: IOException) {", "}"]],
    ["core/src/main/kotlin/A.kt", ["} catch (e: IOException) {", "    // ignora", "}"]],
    ["patterns/gen.py", ["except OSError:", "    pass"]],
    ["patterns/gen.py", ["except OSError:  # file mancante", "    pass"]],
  ]) {
    assert.deepEqual(rules([f(path, lines)]), ["lavoro-a-meta"], lines.join(" / "));
  }
  assert.deepEqual(rules([f("core/src/main/kotlin/A.kt", ["} catch (e: IOException) {", "    log(e)", "}"])]), []);
  assert.deepEqual(rules([f("patterns/gen.py", ["except OSError:", "    return None"])]), []);
});

test("file di segreti aggiunti", () => {
  for (const path of ["key.pem", "app/release.jks", "x.keystore", "local.properties"]) {
    assert.deepEqual(rules([f(path, ["x"], [], "A")]), ["segreto"], path);
  }
});

test("dipendenze proprietarie", () => {
  for (const line of [
    'implementation("com.google.android.gms:play-services-base:18.0.0")',
    'implementation("com.google.firebase:firebase-analytics:22.0.0")',
    'implementation("com.google.mlkit:barcode-scanning:17.0.0")',
  ]) {
    assert.ok(rules([f("app/build.gradle.kts", [line])]).includes("dipendenza-proprietaria"), line);
  }
});

test("permesso INTERNET nel manifest", () => {
  const line = '<uses-permission android:name="android.permission.INTERNET" />';
  assert.deepEqual(rules([f("app/src/main/AndroidManifest.xml", [line])]), ["permesso-internet"]);
});

test("nuova dipendenza senza ADR nuovo", () => {
  const dep = [f("core/build.gradle.kts", ["implementation(libs.kotlinx.serialization.json)"])];
  assert.deepEqual(rules(dep), ["senza-adr"]);
  assert.deepEqual(rules([...dep, f("docs/adr/0004-serializzazione.md", ["# 0004"], [], "A")]), []);
  const py = [f("patterns/requirements-dev.txt", ["colour-science==0.4.6"], [], "A")];
  assert.deepEqual(rules(py), ["senza-adr"]);
  const bump = [f("patterns/requirements-dev.txt", ["pytest==9.3.0"], ["pytest==9.2.0"])];
  assert.deepEqual(rules(bump), []);
  assert.deepEqual(rules([f("patterns/requirements-dev.txt", ["# commento", ""])]), []);
});

test("nuovo plugin Gradle o nuova voce del catalogo senza ADR nuovo", () => {
  const plugin = [f("core/build.gradle.kts", ["    alias(libs.plugins.kotlin.serialization)"])];
  assert.deepEqual(rules(plugin), ["senza-adr"]);
  assert.deepEqual(rules([...plugin, f("docs/adr/0004-serializzazione.md", ["# 0004"], [], "A")]), []);
  assert.deepEqual(rules([f("build.gradle.kts", ['    id("com.example.plugin") version "1.0"'])]), ["senza-adr"]);
  assert.deepEqual(rules([f("app/build.gradle.kts", ['    kotlin("android")'])]), ["senza-adr"]);
  const lib = 'kotlinx-serialization-json = { module = "org.jetbrains.kotlinx:kotlinx-serialization-json", version = "1.0" }';
  assert.deepEqual(rules([f("gradle/libs.versions.toml", [lib])]), ["senza-adr"]);
  assert.deepEqual(rules([f("gradle/libs.versions.toml", ['detekt = { id = "io.gitlab.arturbosch.detekt", version = "1.0" }'])]), ["senza-adr"]);
  assert.deepEqual(rules([f("gradle/libs.versions.toml", ['okio = "com.squareup.okio:okio:3.0.0"'])]), ["senza-adr"]);
  // casi puliti: aggiornare una versione, cambiare una voce che c'era già, spostare un plugin
  assert.deepEqual(rules([f("gradle/libs.versions.toml", ['kotlin = "2.5.1"'], ['kotlin = "2.5.0"'])]), []);
  const old = 'junit-bom = { module = "org.junit:junit-bom", version.ref = "junit" }';
  assert.deepEqual(rules([f("gradle/libs.versions.toml", [old.replace("junit\" }", "junit6\" }")], [old])]), []);
  assert.deepEqual(rules([f("core/build.gradle.kts", ["alias(libs.plugins.kover)"], ["    alias(libs.plugins.kover)"])]), []);
});

test("un ADR modificato non basta: serve un file nuovo", () => {
  const dep = [f("core/build.gradle.kts", ["implementation(libs.x)"]), f("docs/adr/0005-dipendenze.md", ["riga"])];
  assert.deepEqual(rules(dep), ["senza-adr"]);
});

test("Thresholds.kt, disable di Lint e tabelle di CONSTRAINTS.md senza ADR", () => {
  assert.deepEqual(rules([f("core/src/main/kotlin/io/x/core/Thresholds.kt", ["const val A = 0.03"], ["const val A = 0.02"])]), ["senza-adr"]);
  assert.deepEqual(rules([f("app/build.gradle.kts", ['disable += "NewerVersionAvailable"'])]), ["senza-adr"]);
  assert.deepEqual(rules([f("CONSTRAINTS.md", ["| Copertura | ≥ 80% |"], ["| Copertura | ≥ 90% |"])]), ["senza-adr"]);
  assert.deepEqual(rules([f("CONSTRAINTS.md", ["Testo fuori dalle tabelle."])]), []);
});

test("il floor-guard non segnala i propri file", () => {
  assert.deepEqual(rules([f("scripts/floor-guard.mjs", ['"@Suppress"', "TODO()"]), f("scripts/floor-guard.test.mjs", ["@Ignore"])]), []);
});

test("i test del floor-guard non si cancellano né si svuotano senza motivo", () => {
  assert.deepEqual(rules([f("scripts/floor-guard.test.mjs", [], ["assert.equal(1, 1)"], "D")]), ["test-cancellato"]);
  assert.deepEqual(rules([f("scripts/floor-guard.test.mjs", [], ["  assert.deepEqual(rules(x), [])"])]), ["asserzioni-tolte"]);
});

test("parseDiff legge stato, righe aggiunte e tolte", () => {
  const text = [
    "diff --git a/a.kt b/a.kt",
    "--- a/a.kt",
    "+++ b/a.kt",
    "@@ -1 +1,2 @@",
    "-old",
    "+new",
    "+@Suppress",
    "diff --git a/k.pem b/k.pem",
    "new file mode 100644",
    "--- /dev/null",
    "+++ b/k.pem",
    "@@ -0,0 +1 @@",
    "+x",
    "diff --git a/t.kt b/t.kt",
    "deleted file mode 100644",
    "--- a/t.kt",
    "+++ /dev/null",
    "@@ -1 +0,0 @@",
    "-assertTrue(x)",
  ].join("\n");
  assert.deepEqual(parseDiff(text), [
    { path: "a.kt", status: "M", added: ["new", "@Suppress"], removed: ["old"] },
    { path: "k.pem", status: "A", added: ["x"], removed: [] },
    { path: "t.kt", status: "D", added: [], removed: ["assertTrue(x)"] },
  ]);
});

// Prova con un repository git vero: codici di uscita 0, 1 e 2.
function repo() {
  const dir = mkdtempSync(join(tmpdir(), "floor-guard-"));
  const git = (...a) => execFileSync("git", ["-c", "core.autocrlf=false", "-c", "user.name=t", "-c", "user.email=t@example.invalid", ...a], { cwd: dir });
  git("init", "-q", "-b", "main");
  writeFileSync(join(dir, "a.kt"), "val x = 1\n");
  git("add", ".");
  git("commit", "-q", "-m", "base");
  return { dir, git };
}
const run = (dir, ...args) => spawnSync(process.execPath, [SCRIPT, ...args], { cwd: dir, encoding: "utf8" });

test("CLI: 0 pulito, 1 violazione (anche in un file non ancora aggiunto), 2 base mancante", () => {
  const { dir, git } = repo();
  try {
    assert.equal(run(dir, "--base", "HEAD").status, 0);
    mkdirSync(join(dir, "core"));
    writeFileSync(join(dir, "core", "B.kt"), '@Suppress("X")\nval y = 2\n');
    const r = run(dir, "--base", "HEAD");
    assert.equal(r.status, 1);
    assert.match(r.stdout, /soppressione: core\/B\.kt/);
    git("add", ".");
    git("commit", "-q", "-m", "violazione");
    assert.equal(run(dir, "--base", "HEAD~1").status, 1);
    assert.equal(run(dir, "--base", "0000000000000000000000000000000000000000").status, 1);
    assert.equal(run(dir, "--base", "non-esiste").status, 2);
    assert.equal(run(dir).status, 2);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
