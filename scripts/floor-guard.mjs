// Floor di CONSTRAINTS.md controllato sul diff rispetto a una base.
// Uso: node scripts/floor-guard.mjs --base <ref>   (40 zeri = albero vuoto, per il primo push)
// Uscita: 0 pulito, 1 violazione, 2 impossibile eseguire.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904";
const SELF = /^scripts\/floor-guard(\.test)?\.mjs$/;
const CODE = /\.(kt|kts|java|py|mjs|js|xml|ya?ml|toml|properties|gradle)$/;
const TEST_FILE = /(^|\/)src\/test\/|(^|\/)test_[^/]*\.py$|\.test\.m?js$|Test\.kt$/;
const GRADLE = /\.gradle(\.kts)?$/;
const REMOVAL_REASON = /^Test-removal-reason:\s*\S/m;

// Regole per riga, solo sui file di codice: [nome, espressione].
const LINE_RULES = [
  ["soppressione", /@Suppress\b|@SuppressLint\b|tools:ignore=|#\s*noqa\b|#\s*type:\s*ignore\b/],
  ["test-saltato", /@Ignore\b|@Disabled\b|\bassume(True|False|That)?\s*\(|pytest\.mark\.(skip|xfail)\b|(^|\s)-x\s+\S*test/i],
  ["lavoro-a-meta", /\bTODO\(\)|\bNotImplementedError\b|\bpass\s*#\s*stub/],
  ["dipendenza-proprietaria", /com\.google\.android\.gms|com\.google\.firebase|\bfirebase\b|com\.google\.mlkit|\bmlkit\b/],
];
// Su tutte le righe aggiunte di un file insieme: un blocco vuoto può stare su più righe.
const EMPTY_HANDLER = /catch\s*\([^)]*\)\s*\{(?:\s|\/\/[^\n]*)*\}|except\b[^:\n]*:(?:\s|#[^\n]*)*pass\b/;
// I filtri dei test usano un percorso tra virgolette; le esclusioni delle dipendenze usano group =.
const GRADLE_TEST_EXCLUDE = /\bexclude\s*\(?\s*["']/;
const SECRET_FILE = /\.(pem|jks|keystore)$|(^|\/)local\.properties$/;
const GRADLE_DEP = /^\s*(implementation|api|testImplementation|testRuntimeOnly|runtimeOnly|compileOnly|androidTestImplementation|kapt|ksp)\s*\(/;
// Un plugin applicato in un file Gradle, e una libreria o un plugin nel catalogo (le versioni sono stringhe senza ":").
const GRADLE_PLUGIN = /^\s*(alias|id|kotlin)\s*\(/;
const CATALOG_ENTRY = /^\s*([\w.-]+)\s*=\s*(\{.*\b(module|id|group)\s*=|"[^"]*:[^"]*")/;
const LINT_DISABLE = /\bdisable\s*(\+=|=|\()|severity="ignore"/;
const ASSERT = /\bassert\w*\b/g;

const pyName = (line) => {
  const t = line.trim();
  if (!t || t.startsWith("#") || t.startsWith("-")) return null;
  return t.split(/[\s=<>~!;\[]/)[0].toLowerCase();
};
const countAsserts = (lines) => lines.reduce((n, l) => n + (l.match(ASSERT) || []).length, 0);

export function checkDiff(files, messages = "") {
  const out = [];
  const add = (rule, path, line = "") => out.push({ rule, path, line });
  const newAdr = files.some((f) => f.status === "A" && f.path.startsWith("docs/adr/"));
  const reason = REMOVAL_REASON.test(messages);

  for (const f of files) {
    const { path, status, added, removed } = f;
    const base = path.split("/").pop();

    if (status === "A" && SECRET_FILE.test(path)) add("segreto", path);
    if (status !== "D" && base === "lint-baseline.xml") add("soppressione", path);
    if (TEST_FILE.test(path) && !reason) {
      if (status === "D") add("test-cancellato", path);
      else if (countAsserts(removed) > countAsserts(added)) add("asserzioni-tolte", path);
    }
    if (SELF.test(path)) continue; // i propri file contengono di proposito i pattern cercati

    if (CODE.test(path)) {
      for (const line of added) {
        for (const [rule, re] of LINE_RULES) if (re.test(line)) add(rule, path, line);
        if (GRADLE.test(path) && GRADLE_TEST_EXCLUDE.test(line)) add("test-saltato", path, line);
        if (base === "AndroidManifest.xml" && line.includes("android.permission.INTERNET")) add("permesso-internet", path, line);
      }
      const empty = added.join("\n").match(EMPTY_HANDLER);
      if (empty) add("lavoro-a-meta", path, empty[0].split("\n")[0]);
    }

    if (newAdr) continue;
    // Modifiche che richiedono un file nuovo in docs/adr/ nello stesso diff.
    if (base === "Thresholds.kt" && (added.length || removed.length)) add("senza-adr", path, "Thresholds.kt cambiato");
    if (GRADLE.test(path) || base === "libs.versions.toml") {
      const old = new Set(removed.map((l) => l.trim()));
      for (const line of added) {
        if ((GRADLE_DEP.test(line) || GRADLE_PLUGIN.test(line)) && !old.has(line.trim())) add("senza-adr", path, line);
        if (LINT_DISABLE.test(line)) add("senza-adr", path, line);
      }
    }
    if (base === "libs.versions.toml") {
      const oldKeys = new Set(removed.map((l) => l.match(CATALOG_ENTRY)?.[1]).filter(Boolean));
      for (const line of added) {
        const key = line.match(CATALOG_ENTRY)?.[1];
        if (key && !oldKeys.has(key)) add("senza-adr", path, line);
      }
    }
    if (base === "lint.xml") for (const line of added) if (LINT_DISABLE.test(line)) add("senza-adr", path, line);
    if (/(^|\/)requirements[^/]*\.txt$/.test(path)) {
      const old = new Set(removed.map(pyName).filter(Boolean));
      for (const line of added) {
        const name = pyName(line);
        if (name && !old.has(name)) add("senza-adr", path, line);
      }
    }
    if (path === "CONSTRAINTS.md") {
      const table = [...added, ...removed].filter((l) => l.trim().startsWith("|"));
      if (table.length) add("senza-adr", path, table[0]);
    }
  }
  return out;
}

export function parseDiff(text) {
  const files = [];
  let cur = null;
  let inHunk = false;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/\r$/, "");
    const head = line.match(/^diff --git a\/(.+) b\/(.+)$/);
    if (head) {
      cur = { path: head[2], status: "M", added: [], removed: [] };
      files.push(cur);
      inHunk = false;
    } else if (!cur) {
      continue;
    } else if (!inHunk && line.startsWith("new file mode")) {
      cur.status = "A";
    } else if (!inHunk && line.startsWith("deleted file mode")) {
      cur.status = "D";
    } else if (line.startsWith("@@")) {
      inHunk = true;
    } else if (inHunk && line.startsWith("+")) {
      cur.added.push(line.slice(1));
    } else if (inHunk && line.startsWith("-")) {
      cur.removed.push(line.slice(1));
    }
  }
  return files;
}

function git(...args) {
  return execFileSync("git", ["-c", "core.quotepath=off", ...args], {
    encoding: "utf8",
    maxBuffer: 256 * 1024 * 1024,
    stdio: ["ignore", "pipe", "pipe"], // gli errori di git arrivano nel messaggio, non sul terminale
  });
}

function main(argv) {
  const i = argv.indexOf("--base");
  let base = i >= 0 ? argv[i + 1] : undefined;
  if (!base) {
    console.error("uso: node scripts/floor-guard.mjs --base <ref>");
    return 2;
  }
  const empty = /^0+$/.test(base);
  if (empty) base = EMPTY_TREE;
  let files;
  let messages = "";
  try {
    if (!empty) git("rev-parse", "--verify", "--quiet", `${base}^{commit}`);
    files = parseDiff(git("diff", "--no-renames", "--no-color", "--no-ext-diff", "-U0", base));
    for (const path of git("ls-files", "--others", "--exclude-standard", "-z").split("\0").filter(Boolean)) {
      files.push({ path, status: "A", added: readFileSync(path, "utf8").split(/\r?\n/), removed: [] });
    }
  } catch (err) {
    console.error(`floor-guard: impossibile leggere il diff rispetto a ${base}: ${err.message.split("\n")[0]}`);
    return 2;
  }
  try {
    messages = git("log", "--format=%B", empty ? "HEAD" : `${base}..HEAD`);
  } catch {
    messages = ""; // nessun commit ancora: nessun messaggio da leggere
  }
  const violations = checkDiff(files, messages);
  for (const v of violations) console.log(`${v.rule}: ${v.path}${v.line ? `: ${v.line.trim()}` : ""}`);
  if (violations.length) console.log(`\n${violations.length} violazioni del floor (CONSTRAINTS.md).`);
  return violations.length ? 1 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = main(process.argv.slice(2));
}
