import React from "react";
import {createRoot} from "react-dom/client";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import CresnelLessonLab from "../src/pages/CresnelLessonLab";
import "../src/index.css";
const slug="kinetic.dsa.pattern.sliding-window.02.v3";
createRoot(document.getElementById("root")!).render(
 <MemoryRouter initialEntries={["/lab/"+slug]}><Routes><Route path="/lab/:slug" element={<CresnelLessonLab/>}/></Routes></MemoryRouter>
);
