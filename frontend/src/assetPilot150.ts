type Mode = "cdn" | "render";
type Sample = {name:string; source:string; ms:number; size:number; shared:boolean; reason?:string};
const script = "/asset-pilot150.js";

function workerSync(mode: Mode | "off"): Promise<boolean> {
  const worker = navigator.serviceWorker.controller;
  if (worker?.scriptURL !== location.origin + script) return Promise.resolve(false);
  return new Promise(resolve => {
    const channel = new MessageChannel();
    const settle = (ok: boolean) => {clearTimeout(timer);channel.port1.close();resolve(ok);};
    const timer = setTimeout(() => settle(false), 800);
    channel.port1.onmessage = e => settle(e.data === true);
    try {worker.postMessage({type:"shron-pilot150",mode}, [channel.port2]);}
    catch {settle(false);}
  });
}

export async function startAssetPilot150(claim: string) {
  const initData = (window as Window & {Telegram?: {WebApp?: {initData?:string}}}).Telegram?.WebApp?.initData;
  if (!initData) return;
  const authorization = await fetch("/api/telegram/asset-pilot150", {
    method:"POST", headers:{"Content-Type":"application/json"}, cache:"no-store",
    body:JSON.stringify({claim, init_data:initData}),
  });
  if (!authorization.ok || (await authorization.json()).allowed !== true) return;

  let mode: Mode = "cdn";
  let active = false;
  const samples: Sample[] = [];
  const counts = {Railway:0, Render:0, cache:0};
  let fallbacks = 0;
  const box = document.createElement("aside");
  box.ariaLabel = "Тест загрузки графики";
  box.style.cssText = "position:fixed;z-index:2147483640;right:max(8px,env(safe-area-inset-right));bottom:calc(max(8px,env(safe-area-inset-bottom),var(--tg-content-safe-area-inset-bottom,0px)) + 68px);font:13px system-ui;color:#fff;max-width:min(330px,90vw);text-align:left";
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.textContent = "CDN-тест";
  toggle.setAttribute("aria-expanded", "false");
  const section = document.createElement("section");
  section.style.cssText = "margin-top:5px;padding:10px;background:#1e1917;border:1px solid #fff5;border-radius:8px;max-height:44vh;overflow:auto;line-height:1.45";
  section.hidden = true;
  const status = document.createElement("p"), details = document.createElement("div");
  const change = document.createElement("button");
  change.type = "button";
  const style = "min-height:44px;background:#29211c;color:#fff;border:1px solid #e6ca94;border-radius:6px;padding:4px 10px;font:inherit";
  toggle.style.cssText = change.style.cssText = style;
  box.append(toggle, section);
  section.append(status, change, details);
  document.body.append(box);

  const update = () => {
    status.textContent = active
      ? (mode === "cdn" ? "Графика: Railway с резервом Render" : "Графика: только Render")
      : "Тест не активен. Графика остаётся на Render.";
    change.textContent = mode === "cdn" ? "Использовать Render" : "Использовать Railway";
    change.hidden = !active;
    if (section.hidden) return;
    details.textContent = `Railway: ${counts.Railway} · Render: ${counts.Render} · кэш: ${counts.cache} · резерв: ${fallbacks}`;
    for (const sample of samples) {
      const row = document.createElement("div");
      const source = sample.source === "cache" ? "кэш" : sample.source;
      row.textContent = `${sample.name}: ${source}, ${sample.ms} мс, ${Math.round(sample.size / 1024)} КиБ` +
        (sample.reason ? ` (${sample.reason})` : sample.shared ? " (общий запрос)" : "");
      details.append(row);
    }
  };
  toggle.onclick = () => {section.hidden = !section.hidden;toggle.setAttribute("aria-expanded", String(!section.hidden));update();};
  update();
  if (!("serviceWorker" in navigator)) return;

  const sync = async () => {
    active = await workerSync(document.hidden ? "off" : mode).catch(() => false) && !document.hidden;
    update();
  };
  change.onclick = async () => {mode = mode === "cdn" ? "render" : "cdn";await sync();};
  navigator.serviceWorker.addEventListener("message", e => {
    if (e.source !== navigator.serviceWorker.controller || e.data?.type !== "shron-pilot150-sample") return;
    const sample: Sample = e.data;
    const source = sample.source;
    if (source !== "Railway" && source !== "Render" && source !== "cache") return;
    if (!sample.shared) {
      counts[source]++;
      if (sample.reason) fallbacks++;
    }
    samples.unshift(sample);samples.length = Math.min(samples.length, 5);
    update();
  });
  navigator.serviceWorker.addEventListener("controllerchange", () => void sync());
  document.addEventListener("visibilitychange", () => void sync());
  addEventListener("pageshow", () => void sync());
  addEventListener("pagehide", () => void workerSync("off"));
  try {
    await navigator.serviceWorker.register(script,{updateViaCache:"none"});
    await sync();
    setInterval(() => {if (!document.hidden) void sync();}, 12000);
  } catch {update();}
}
