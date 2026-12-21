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
