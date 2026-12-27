// Opens a page of the skills in a headless Chrome or Edge, does something in it and says whether the picture changed:
//   node page-look.cjs BROWSER PAGE SHOT.png SCRIPT [WIDTH HEIGHT]
// SCRIPT is an expression that runs in the page (a promise is waited for). Prints one line of JSON:
// {errors, ready, wider: points the page is wider than its window, changed}. Needs nothing but Node 22 (it has WebSocket).
"use strict";
const { spawn } = require("node:child_process");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const [browser, page, shot, script, width = "900", height = "700"] = process.argv.slice(2);
const home = fs.mkdtempSync(path.join(os.tmpdir(), "page-look-"));
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const until = async (what, look, ms) => {
  for (const end = Date.now() + ms; Date.now() < end; await wait(60)) {
    const found = await look();
    if (found) return found;
  }
  throw new Error(`waited ${ms} ms for ${what}`);
};

async function main() {
  const program = spawn(browser, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${home}`, "--no-first-run", "--no-default-browser-check",
    "--disable-extensions", "--mute-audio", "--hide-scrollbars", "--enable-unsafe-swiftshader", `--window-size=${width},${height}`, "about:blank"], { stdio: "ignore" });
  const gone = new Promise((done) => program.once("exit", done));
  const errors = [];
  let call = null;
  try {
    const note = path.join(home, "DevToolsActivePort");
    const port = await until("the browser", () => fs.existsSync(note) && fs.readFileSync(note, "utf8").split("\n")[0].trim(), 20000);
    const tab = await until("a tab", async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === "page"), 10000);
    const wire = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((done, fail) => { wire.onopen = done; wire.onerror = () => fail(new Error("no connection to the tab")); });
    const open = new Map();
    let count = 0;
    wire.onmessage = (event) => {
      const said = JSON.parse(event.data);
      if (said.id && open.has(said.id)) {
        const [done, fail] = open.get(said.id);
        open.delete(said.id);
        said.error ? fail(new Error(said.error.message)) : done(said.result);
      } else if (said.method === "Runtime.exceptionThrown") {
        const what = said.params.exceptionDetails;
        errors.push(what.exception?.description || what.text);
      } else if (said.method === "Runtime.consoleAPICalled" && said.params.type === "error") {
        errors.push(said.params.args.map((a) => a.value ?? a.description).join(" "));
      }
    };
    call = (method, params = {}) => new Promise((done, fail) => {
      open.set(++count, [done, fail]);
      wire.send(JSON.stringify({ id: count, method, params }));
    });
    const say = async (expression) => {
      const said = await call("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (said.exceptionDetails) throw new Error(said.exceptionDetails.exception?.description || said.exceptionDetails.text);
      return said.result.value;
    };
    await call("Page.enable");
    await call("Runtime.enable");
    await call("Emulation.setDeviceMetricsOverride", { width: +width, height: +height, deviceScaleFactor: 1, mobile: false });
    await call("Page.navigate", { url: pathToFileURL(path.resolve(page)).href });
    const ready = await until("the page", () => say("document.documentElement.dataset.ready || ''"), 30000);
    const look = async () => Buffer.from((await call("Page.captureScreenshot", { format: "png" })).data, "base64");
    const before = await look();
    await say(script);
    await wait(250);
    const after = await look();
    fs.writeFileSync(shot, after);
    const wider = await say("document.documentElement.scrollWidth - document.documentElement.clientWidth");
    const print = (bytes) => createHash("sha256").update(bytes).digest("hex");
    console.log(JSON.stringify({ errors, ready, wider, changed: print(before) !== print(after) }));
  } finally {
    if (call) call("Browser.close").catch(() => {});
    await Promise.race([gone, wait(5000)]);
    if (program.exitCode === null) program.kill();
    for (let turn = 0; turn < 20; turn += 1) {
      try { fs.rmSync(home, { recursive: true, force: true }); break; } catch { await wait(150); }
    }
  }
}

main().then(() => process.exit(0), (error) => { console.error(String(error?.stack || error)); process.exit(1); });
