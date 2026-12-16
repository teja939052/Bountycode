// Tiny first-paint entry: cinematic playback does not wait for the React graph.
import { startConvergence } from "./components/brand/convergence";
try { startConvergence(); } catch (error) { console.warn("Cinematic intro skipped:", error); }
void import("./main").catch(error => {
  console.error("BountyCode boot failed:", error);
  const status = document.querySelector("#root [role=status]");
  if (status) status.textContent = "BountyCode could not load. Please reload to try again.";
});
