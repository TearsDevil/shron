import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles/tactile.css";
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
import "./styles/living.css";
import "./styles/survival.css";

import "./styles/gate.css";

import "./styles/physical.css";

import "./styles/lifecycle136.css";
import "./styles/ui218.css";
import "./styles/ui219.css";
import "./styles/ui257.css";
if(import.meta.env.VITE_SHRON219_PRIVATE_ART==="1")document.documentElement.dataset.ui219Art="true";
if(import.meta.env.VITE_SHRON220_PRIVATE_ART==="1")document.documentElement.dataset.ui220Art="true";
if(import.meta.env.VITE_SHRON221_PRIVATE_ART==="1")document.documentElement.dataset.ui221Art="true";
if(import.meta.env.VITE_SHRON256_PRIVATE_ART==="1")document.documentElement.dataset.ui257Art="true";


// No pilot worker is registered by the normal Render build. If the pilot is
// disabled later, remove only its own registration, never another app's worker.
if(!import.meta.env.DEV&&"serviceWorker" in navigator){
 const sw=navigator.serviceWorker;
 const sync=async()=>{
  if(document.documentElement.dataset.assetEdge147==="on"){
   await sw.register("/asset-delivery147.js",{updateViaCache:"none"});
  }else if(sw.controller?.scriptURL===location.origin+"/asset-delivery147.js"){
   const previous=await sw.getRegistration("/");
   if(previous?.active?.scriptURL===sw.controller?.scriptURL)await previous.unregister();
  }
 };
 if(document.readyState==="complete")void sync().catch(()=>{});
 else addEventListener("load",()=>void sync().catch(()=>{}),{once:true});
}

// Only signed test launches pay for the extra module, API request and registration.
const assetPilot150 = new URLSearchParams(location.search).get("asset150");
if (!import.meta.env.DEV && assetPilot150 && /^[0-9]{10}\.[0-9a-f]{64}$/.test(assetPilot150)) {
  const open = () => void import("./assetPilot150").then(m => m.startAssetPilot150(assetPilot150)).catch(() => {});
  if(document.readyState === "complete") open();
  else addEventListener("load", open, {once:true});
}
