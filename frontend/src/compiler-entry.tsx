// Direct visits to public compiler pages need only the existing workspace.
// In-app navigation continues to render that same component via App.tsx.
import {createRoot} from "react-dom/client";
import {BrowserRouter} from "react-router-dom";
import PublicCompiler from "./pages/PublicCompiler";

createRoot(document.getElementById("root")!).render(
  <BrowserRouter><PublicCompiler /></BrowserRouter>
);
