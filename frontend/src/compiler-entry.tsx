// Direct visits to public compiler pages need only the existing workspace.
// In-app navigation continues to render that same component via App.tsx.
import {createRoot} from "react-dom/client";
import {BrowserRouter} from "react-router-dom";
import PublicCompiler from "./pages/PublicCompiler";
import {useAuthSession} from "./hooks/useAuthSession";

function CompilerEntry() {
  useAuthSession();
  return <BrowserRouter><PublicCompiler /></BrowserRouter>;
}

createRoot(document.getElementById("root")!).render(
  <CompilerEntry />
);
