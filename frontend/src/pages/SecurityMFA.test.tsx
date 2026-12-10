// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, cleanup } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import SecurityMFA from "./SecurityMFA";

const mfa = vi.hoisted(() => ({
  list: vi.fn(),
  enroll: vi.fn(),
  revoke: vi.fn(),
  verify: vi.fn(),
}));

vi.mock("../services/auth/supabaseClient", () => ({
  isSupabaseGoogle: true,
  hasSupabaseSession: () => true,
  sessionMfaLevelForDisplay: () => "aal1",
  listTotpFactors: mfa.list,
  enrollTotpFactor: mfa.enroll,
  removeUnverifiedTotpFactor: mfa.revoke,
  verifyTotpFactor: mfa.verify,
}));

const oldId = "00000000-0000-4000-8000-000000000001";
const freshId = "00000000-0000-4000-8000-000000000002";
const freshQr = "data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3C%2Fsvg%3E";

function mount() {
  return render(<MemoryRouter><SecurityMFA /></MemoryRouter>);
}

describe("BountyCode authenticator enrollment recovery UI", () => {
  beforeEach(() => {
    mfa.list.mockResolvedValue([{ id: oldId, type: "totp", status: "unverified" }]);
    mfa.revoke.mockResolvedValue(undefined);
    mfa.enroll.mockResolvedValue({
      id: freshId, qrCode: freshQr, secret: "FAKE_TEST_SETUP_KEY",
    });
    mfa.verify.mockResolvedValue(undefined);
  });
  afterEach(() => { cleanup(); vi.clearAllMocks(); });

  it("revokes the abandoned factor, shows a new QR, and hides the manual key by default", async () => {
    mount();
    fireEvent.click(await screen.findByRole("button", { name: /discard old setup and start fresh/i }));
    await waitFor(() => expect(mfa.revoke).toHaveBeenCalledWith(oldId));
    await waitFor(() => expect(mfa.enroll).toHaveBeenCalledOnce());
    const qr = await screen.findByRole("img", { name: /new bountycode authenticator setup qr code/i });
    expect(qr.getAttribute("src")).toBe(freshQr);
    expect(screen.queryByText("FAKE_TEST_SETUP_KEY")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /show manual setup key/i }));
    expect(screen.getByText("FAKE_TEST_SETUP_KEY")).toBeTruthy();
  });

  it("offers a new setup even while an unfinished QR is being shown", async () => {
    mount();
    fireEvent.click(await screen.findByRole("button", { name: /discard old setup and start fresh/i }));
    const restart = await screen.findByRole("button", { name: /discard this setup and generate another qr/i });
    fireEvent.click(restart);
    await waitFor(() => expect(mfa.revoke).toHaveBeenCalledTimes(2));
    expect(mfa.revoke).toHaveBeenNthCalledWith(2, freshId);
    await waitFor(() => expect(mfa.enroll).toHaveBeenCalledTimes(2));
  });

  it("clearly separates the setup key from the phone's changing six-digit code", async () => {
    mount();
    fireEvent.click(await screen.findByRole("button", { name: /discard old setup and start fresh/i }));
    const input = await screen.findByLabelText(/authenticator's current six-digit code/i);
    fireEvent.change(input, { target: { value: "12 3456 999" } });
    fireEvent.click(screen.getByRole("button", { name: /verify six-digit code/i }));
    await waitFor(() => expect(mfa.verify).toHaveBeenCalledWith(freshId, "123456"));
  });
});
