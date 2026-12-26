import { Component, type ReactNode, type ErrorInfo } from "react";
import { Link } from "react-router-dom";
import { rememberCrashRoute } from "../services/crashRecovery";

interface RouteErrorBoundaryProps {
  children?: ReactNode;
}

interface RouteErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

export default class RouteErrorBoundary extends Component<RouteErrorBoundaryProps, RouteErrorBoundaryState> {
  state: RouteErrorBoundaryState = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    if (import.meta.env.DEV) console.error("Route error:", error, info?.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center px-4">
          <div className="card max-w-md w-full text-center p-8">
            <p className="text-4xl mb-4">⚠️</p>
            <h2 className="text-xl font-bold text-text-primary mb-2">Something went wrong</h2>
            <p className="text-gray-500 text-sm mb-6">We could not load this page. Unsaved changes may not have been saved.</p>
            <div className="flex gap-3 justify-center flex-wrap">
              <button onClick={() => this.setState({ hasError: false })} className="btn-primary">Try Again</button>
              <Link to="/dashboard" className="btn-secondary">Go to Dashboard</Link>
              <a href="/crash/" onClick={() => rememberCrashRoute()} className="btn-secondary">Take a break with Byte Rescue</a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
