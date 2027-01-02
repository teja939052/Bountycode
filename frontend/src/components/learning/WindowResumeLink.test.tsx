// @vitest-environment jsdom
import {afterEach,expect,it} from "vitest";
import {cleanup,render,screen} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import WindowResumeLink from "./WindowResumeLink";
afterEach(cleanup);
it("offers the existing runtime for an exact WINDOW source",()=>{
 const id="kinetic.dsa.pattern.sliding-window.02.v3";
 render(<MemoryRouter><WindowResumeLink lessonId={id} skillId="dsa.sliding_window"/></MemoryRouter>);
 expect(screen.getByRole("link",{name:"Open guided lesson"})).toHaveAttribute("href","/lab/"+id);
 expect(screen.getByText(/Experiment inputs and replay position reset/)).toBeTruthy();
});
it("does not offer a guessed runtime for an unsupported lesson or skill",()=>{
 const {rerender}=render(<MemoryRouter><WindowResumeLink lessonId="unknown" skillId="dsa.sliding_window"/></MemoryRouter>);
 expect(screen.queryByRole("link")).toBeNull();
 rerender(<MemoryRouter><WindowResumeLink lessonId="kinetic.dsa.pattern.sliding-window.02.v3" skillId="coding.loops"/></MemoryRouter>);
 expect(screen.queryByRole("link")).toBeNull();
});
