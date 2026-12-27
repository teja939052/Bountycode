// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { BrandIdentity } from "./BrandIdentity";

afterEach(cleanup);
describe("shared BountyCode brand", () => {
 it("uses the uploaded knot and accessible home link", () => {
  const {container}=render(<MemoryRouter><BrandIdentity/></MemoryRouter>);
  const link=screen.getByRole("link",{name:"BountyCode home"});
  expect(link.getAttribute("href")).toBe("/");
  expect(container.querySelector("img")?.getAttribute("src")).toBe("/bountycode-knot.png");
  expect(Array.from(container.querySelectorAll(".bci-word b")).map(el=>el.textContent)).toEqual(["Bo","Co"]);
 });
 it("supports compact workspace navigation", () => {
  render(<MemoryRouter><BrandIdentity to="/dashboard" compact/></MemoryRouter>);
  const link=screen.getByRole("link",{name:"BountyCode home"});
  expect(link.getAttribute("href")).toBe("/dashboard");
  expect(link.classList.contains("bci-compact")).toBe(true);
 });
});
