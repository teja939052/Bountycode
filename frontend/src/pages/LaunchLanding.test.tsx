// @vitest-environment jsdom
import {afterEach,describe,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
vi.mock("../store/authStore",()=>({default:(selector:(s:{user:null})=>unknown)=>selector({user:null})}));
vi.mock("../components/landing/GoogleOneTap",()=>({default:()=>null}));
vi.mock("gsap",()=>({gsap:{registerPlugin:vi.fn(),matchMedia:()=>({add:vi.fn(),revert:vi.fn()})}}));
vi.mock("gsap/ScrollTrigger",()=>({ScrollTrigger:{}}));
vi.mock("gsap/ScrollSmoother",()=>({ScrollSmoother:{}}));
import LaunchLanding from "./LaunchLanding";
afterEach(cleanup);
describe("public campaign",()=>{
 it("leads with placement preparation and a working registration route",()=>{
  render(<MemoryRouter><LaunchLanding/></MemoryRouter>);
  expect(screen.getByRole("heading",{level:1}).textContent).toContain("Build it.");
  expect(screen.getAllByRole("link",{name:"Start for free"}).every(link=>link.getAttribute("href")==="/register")).toBe(true);
  expect(screen.getByRole("main").querySelector("input, select, textarea")).toBeNull();
  expect(screen.queryByRole("button",{name:"Left half"})).toBeNull();
  expect(screen.getByRole("region",{name:"The BountyCode experience"}).querySelectorAll("article")).toHaveLength(3);
  const film=screen.getByRole("region",{name:"From campus to career"});
  expect(film.querySelectorAll(".bcx-scene")).toHaveLength(3);
  expect(within(film).getByRole("link",{name:"Explore BountyCode"}).getAttribute("href")).toBe("#journey");
  expect(screen.getByText("Preparation targets, not hiring partners or placement guarantees.")).toBeTruthy();
 });
 it("preserves sign-in and pricing navigation and accessible menu state",()=>{
  render(<MemoryRouter><LaunchLanding/></MemoryRouter>);
  const nav=screen.getByRole("navigation",{name:"Main navigation"});
  expect(within(nav).getAllByText("Sign in").every(link=>link.getAttribute("href")==="/login")).toBe(true);
  expect(within(nav).getByText("Pricing").getAttribute("href")).toBe("/pricing");
  const menu=within(nav).getByRole("button",{name:"Open navigation"});
  fireEvent.click(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  fireEvent.keyDown(window,{key:"Escape"});
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  const toggle=within(nav).getByRole("button",{name:"Pause decorative motion"});
  fireEvent.click(toggle);
  expect(toggle.getAttribute("aria-pressed")).toBe("true");
  expect(toggle.getAttribute("aria-label")).toBe("Enable decorative motion");
 });
});
