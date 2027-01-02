import React from "react";
import {createRoot} from "react-dom/client";
import ConceptExperiment from "../src/components/learning/ConceptExperiment";
import "../src/index.css";

const id=new URLSearchParams(window.location.search).get("lesson") ?? "";
createRoot(document.getElementById("root")!).render(
  <main className="mx-auto max-w-4xl p-4"><h1>Window learning fixture</h1>
    <ConceptExperiment skill="dsa.sliding_window" lessonId={id}/>
  </main>
);
