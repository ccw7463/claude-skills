// HTML판 [복사] 버튼 검사: 헤드리스 Chromium(build.sh와 같은 Playwright 이미지)에서 파일로 열고
// 버튼 수, 버튼마다 클릭 후 클립보드 내용, 클립보드 API가 없을 때의 대체 복사, 인쇄 때 버튼 숨김, 화면 폭을 본다.
// 설치 없이 Node 내장 fetch·WebSocket으로 DevTools 프로토콜을 쓴다.
//
//   docker run --rm -v <HTML 폴더>:/work -v <템플릿 폴더>:/tpl:ro mcr.microsoft.com/playwright:v1.61.1-noble \
//     node /tpl/check_html.mjs /work/<문서>.html
//
// 모든 항목이 맞으면 종료 코드 0, 아니면 1. 결과는 JSON으로 출력한다.
import { spawn } from "node:child_process";
import { readdirSync } from "node:fs";

const file = process.argv[2];
if (!file) { console.error("usage: node check_html.mjs <문서.html>"); process.exit(2); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const dir = readdirSync("/ms-playwright").find((d) => /^chromium-\d+$/.test(d));
const port = 9333;
const chrome = spawn(`/ms-playwright/${dir}/chrome-linux64/chrome`, [
  "--headless", "--no-sandbox", "--disable-gpu", `--remote-debugging-port=${port}`,
  "--user-data-dir=/tmp/check-html-profile", "about:blank",
], { stdio: "ignore" });

let wsUrl;
for (let i = 0; i < 100 && !wsUrl; i++) {
  try { wsUrl = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; }
  catch { await sleep(100); }
}
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener("open", r));
let seq = 0;
const pending = new Map();
ws.addEventListener("message", (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, (m) => (m.error ? reject(new Error(`${method}: ${m.error.message}`)) : resolve(m.result)));
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});

await send("Browser.grantPermissions", { permissions: ["clipboardReadWrite", "clipboardSanitizedWrite"] });
const { targetId } = await send("Target.createTarget", { url: `file://${file}` });
const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
const run = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture: true }, sessionId);
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};
await send("Emulation.setFocusEmulationEnabled", { enabled: true }, sessionId);
for (let i = 0; i < 100 && (await run("document.readyState")) !== "complete"; i++) await sleep(100);

const result = await run(`(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const pres = [...document.querySelectorAll("pre")];
  const buttons = pres.filter((p) => p.querySelector(".copy-btn"));
  const cb = navigator.clipboard;
  const clicks = [];
  for (const pre of buttons) {
    const want = (pre.querySelector("code") || pre).textContent.replace(/\\n$/, "");
    await cb.writeText("__before__");
    pre.querySelector(".copy-btn").click();
    await sleep(150);
    clicks.push({ ok: (await cb.readText()) === want, label: pre.querySelector(".copy-btn").textContent, first: want.split("\\n")[0] });
  }
  return {
    pre: pres.length, buttons: buttons.length, outputBoxes: pres.length - buttons.length,
    bodyWidthPx: Math.round(document.body.getBoundingClientRect().width), clicks,
  };
})()`);
// 클립보드 API가 없는 브라우저: textarea + execCommand('copy')로 대체되는지. execCommand는 사용자 제스처가
// 살아 있어야 하므로(약 5초) 별도 호출로 한다.
result.fallback = await run(`(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const pre = [...document.querySelectorAll("pre")].filter((p) => p.querySelector(".copy-btn")).pop();
  if (!pre) return null;
  const cb = navigator.clipboard;
  const want = (pre.querySelector("code") || pre).textContent.replace(/\\n$/, "");
  await cb.writeText("__before__");
  Object.defineProperty(navigator, "clipboard", { value: undefined, configurable: true });
  pre.querySelector(".copy-btn").click();
  await sleep(150);
  return { ok: (await cb.readText()) === want, label: pre.querySelector(".copy-btn").textContent };
})()`);
await send("Emulation.setEmulatedMedia", { media: "print" }, sessionId);
result.printHidden = await run(`[...document.querySelectorAll(".copy-btn")].every((b) => getComputedStyle(b).display === "none")`);

ws.close();
chrome.kill();
result.pass = result.buttons > 0 && result.clicks.every((c) => c.ok) && !!result.fallback?.ok && result.printHidden
  && Math.abs(result.bodyWidthPx - 794) <= 2;  // 210mm = 793.7px
console.log(JSON.stringify(result, null, 2));
process.exit(result.pass ? 0 : 1);
