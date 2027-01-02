import { Navigate } from "react-router-dom";

/** Compatibility entry point for /learn/code-workspace. The route is protected
 * by App; the canonical compiler uses the signed-in account's draft namespace,
 * single browser runtime, actual output, cancellation and trace studio.
 * Practice execution is not an independent assessment or lesson completion.
 */
export default function CodeWorkspace() {
  return <Navigate to="/compiler/python" replace />;
}
