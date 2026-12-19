import React, { lazy, Suspense } from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles/tactile.css";
// Both the build and the visitor must opt into the loopback-only QA route.
const sparkQA = import.meta.env.VITE_SHRON_SPARKS092 === "1"
  && ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname)
  && (location.pathname === "/experiments/five-sparks"
    || (location.pathname === "/" && new URLSearchParams(location.search).get("experiment") === "five-sparks"));
const Sparks092 = sparkQA ? lazy(() => import("./sparks092/Sparks092")) : null;
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    {Sparks092 ? <Suspense fallback={<div role="status">Зажигаем лучину…</div>}><Sparks092 /></Suspense> : <App />}
  </React.StrictMode>
);
import "./styles/living.css";
import "./styles/survival.css";

import "./styles/gate.css";

import "./styles/physical.css";
