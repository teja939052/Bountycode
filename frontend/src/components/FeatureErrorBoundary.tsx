import { Component, type ReactNode, type ErrorInfo } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { rememberCrashRoute } from "../services/crashRecovery";

interface FeatureErrorBoundaryProps {
  children?: ReactNode;
  featureName: string;
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

interface FeatureErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

export default class FeatureErrorBoundary extends Component<
  FeatureErrorBoundaryProps,
  FeatureErrorBoundaryState
> {
  state: FeatureErrorBoundaryState = {
    hasError: false,
    error: null,
    errorInfo: null,
  };

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    if (import.meta.env.DEV) console.error(`[${this.props.featureName}] ErrorBoundary caught:`, error, errorInfo);
    this.setState({ errorInfo });
    if (typeof this.props.onError === "function") {
      try {
        this.props.onError(error, errorInfo);
      } catch {}
    }
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[50vh] flex items-center justify-center px-4 py-12">
          <div className="max-w-md w-full rounded-2xl border border-red-500/20 bg-red-500/5 backdrop-blur-sm p-6 text-center">
            <div className="w-14 h-14 rounded-2xl bg-red-500/10 flex items-center justify-center mx-auto mb-4">
              <AlertTriangle className="text-red-600" size={28} />
            </div>
            <h2 className="text-lg font-display font-bold text-brand-primary mb-1">
              {this.props.featureName} crashed
            </h2>
            <p className="text-sm text-brand-secondary mb-5">
              Something went wrong in the {this.props.featureName} section.
            </p>

            <div className="flex flex-col gap-2 sm:flex-row sm:justify-center">
              <button
                onClick={this.handleReset}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-brand-primary px-5 py-2.5 text-sm font-bold text-white hover:bg-brand-primary/80 transition-colors"
              >
                <RefreshCw size={14} />
                Try again
              </button>
              <Link
                to="/dashboard"
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-brand-primary/20 bg-brand-primary/5 px-5 py-2.5 text-sm font-bold text-brand-primary hover:bg-brand-primary/10 transition-colors"
              >
                Go to dashboard
              </Link>
              <a href="/crash/" onClick={() => rememberCrashRoute()} className="inline-flex items-center justify-center rounded-xl border border-brand-primary/20 bg-white px-5 py-2.5 text-sm font-bold text-brand-primary hover:bg-brand-primary/10">
                Take a break with Byte Rescue
              </a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
