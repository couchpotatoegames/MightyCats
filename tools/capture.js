/**
 * Führt den echten Spiel-Code (index.html) in Node aus, ohne Browser.
 * Ein minimaler DOM-Stub sammelt die HTML-Elemente ein, das Formular-Submit
 * wird ausgelöst und das erzeugte SVG landet in out/.
 *
 * Aufruf:  node tools/capture.js
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const code = html.slice(html.indexOf("<script>") + 8, html.indexOf("</script>"));

function makeClassList() {
  const set = new Set();
  return {
    add(...xs) { xs.forEach(x => set.add(x)); },
    remove(...xs) { xs.forEach(x => set.delete(x)); },
    toggle(x, force) {
      const on = force === undefined ? !set.has(x) : !!force;
      if (on) set.add(x); else set.delete(x);
      return on;
    },
    contains(x) { return set.has(x); }
  };
}
function makeEl(id) {
  return {
    id,
    value: "",
    innerHTML: "",
    textContent: "",
    hidden: true,
    disabled: false,
    style: {},
    events: {},
    addEventListener(type, fn) { this.events[type] = fn; },
    remove() {},
    appendChild() {},
    querySelector() { return null; },
    querySelectorAll() { return []; },
    classList: makeClassList(),
    closest() { return null; },
    setAttribute() {},
    click() { if (this.events.click) this.events.click({ preventDefault() {} }); }
  };
}

const store = {};
const document = {
  querySelector: (sel) => store[sel] || (store[sel] = makeEl(sel)),
  createElement: () => makeEl("new"),
  body: makeEl("body")
};

const sandbox = { document, location: { search: "" }, setTimeout, clearTimeout, console, URLSearchParams, Math, Date, performance: { now: () => 0 } };
vm.runInNewContext(code, sandbox);

const form = store["#form"];
if (!form || !form.events.submit) {
  console.error("Formular-Handler nicht gefunden – hat sich index.html geändert?");
  process.exit(1);
}

function build(name, age, gender) {
  document.querySelector("#name").value = name;
  document.querySelector("#age").value = age;
  document.querySelector("#gender").value = gender;
  form.events.submit({ preventDefault() {} });

  let svg = store["#scene"].innerHTML;
  // Fürs Rastern feste Ausgabegröße setzen (Seitenverhältnis 320:340)
  svg = svg.replace("<svg ", '<svg width="640" height="680" ');
  return { svg, caption: store["#caption"].innerHTML };
}

const cases = [
  ["kitten", "Mimi", 0, "w"],
  ["adult", "Kruemel", 3, "m"],
  ["senior", "Oreo", 12, "d"],
  ["adult2", "Nala", 5, "w"],
  ["c5", "Flocke", 2, "w"],
  ["c6", "Zimt", 9, "m"],
  ["c7", "Puenktchen", 6, "d"]
];

const outDir = path.join(root, "out");
fs.mkdirSync(outDir, { recursive: true });

for (const [file, name, age, gender] of cases) {
  const { svg, caption } = build(name, age, gender);
  fs.writeFileSync(path.join(outDir, `cat_${file}.svg`), svg, "utf8");
  const plain = caption.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  console.log(`${file.padEnd(7)} ${String(svg.length).padStart(6)} Bytes  ${plain}`);
}

console.log(`\nSVGs liegen in ${path.relative(process.cwd(), outDir) || "."}`);
