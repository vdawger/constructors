import { StrictMode } from "react";
import "../../site/src/telemetry.ts";
import { createRoot } from "react-dom/client";
import { App } from "./App.tsx";
import "./style.css";

const el = document.getElementById("root");
if (!el) throw new Error("index.html has no #root");
createRoot(el).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
