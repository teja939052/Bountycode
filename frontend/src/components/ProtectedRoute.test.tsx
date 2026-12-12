import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route, useLocation, useNavigationType } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";
import useAuthStore from "../store/authStore";

vi.mock("../store/authStore");

function LoginProbe() {
  const location = useLocation();
  const navigation = useNavigationType();
  return <div><h1>Sign in</h1><output data-testid="login-path">{location.pathname}</output><output data-testid="return-to">{location.state?.returnTo}</output><output data-testid="navigation-type">{navigation}</output></div>;
}

function renderWithRouter(ui: React.ReactElement) {
  // Mount the guard only on the protected route, never on its login destination.
  return render(<MemoryRouter initialEntries={["/dashboard?tab=practice#today"]}>
    <Routes><Route path="/dashboard" element={ui}/><Route path="/login" element={<LoginProbe/>}/></Routes>
  </MemoryRouter>);
}

describe("ProtectedRoute", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows spinner while loading", () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: null,
      loading: true,
      setAuth: vi.fn(),
      logout: vi.fn(),
      loadUser: vi.fn(),
      refreshToken: vi.fn(),
    });

    renderWithRouter(<ProtectedRoute><div>Protected</div></ProtectedRoute>);
    expect(screen.queryByText("Protected")).not.toBeInTheDocument();
    const spinner = document.querySelector('.animate-spin');
    expect(spinner).toBeInTheDocument();
  });

  it("redirects to /login when no user", () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: null,
      loading: false,
      setAuth: vi.fn(),
      logout: vi.fn(),
      loadUser: vi.fn(),
      refreshToken: vi.fn(),
    });

    renderWithRouter(<ProtectedRoute><div>Protected</div></ProtectedRoute>);
    expect(screen.queryByText("Protected")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", {name:"Sign in"})).toBeInTheDocument();
    expect(screen.getByTestId("login-path")).toHaveTextContent("/login");
    expect(screen.getByTestId("return-to")).toHaveTextContent("/dashboard?tab=practice#today");
    expect(screen.getByTestId("navigation-type")).toHaveTextContent("REPLACE");
  });

  it("renders children when authenticated", () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: { id: "1", email: "test@test.com", name: "Test", plan: "free" },
      loading: false,
      setAuth: vi.fn(),
      logout: vi.fn(),
      loadUser: vi.fn(),
      refreshToken: vi.fn(),
    });

    renderWithRouter(<ProtectedRoute><div>Protected Content</div></ProtectedRoute>);
    expect(screen.getByText("Protected Content")).toBeInTheDocument();
  });

  it("renders nothing when no children", () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: { id: "1", email: "test@test.com", name: "Test", plan: "free" },
      loading: false,
      setAuth: vi.fn(),
      logout: vi.fn(),
      loadUser: vi.fn(),
      refreshToken: vi.fn(),
    });

    const { container } = renderWithRouter(<ProtectedRoute />);
    expect(container.innerHTML).toBe("");
  });
});
