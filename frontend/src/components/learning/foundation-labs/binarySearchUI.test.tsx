import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import FoundationDemo from "./FoundationDemo";
import {binarySearch} from "./binarySearch";

afterEach(cleanup);

it("lets a learner explore an empty prefix without inventing comparisons",()=>{
 render(<FoundationDemo demo={binarySearch} preferredLanguage="python"/>);
 const next=screen.getByRole("button",{name:"Next frame"}) as HTMLButtonElement;
 while(!next.disabled)fireEvent.click(next);
 fireEvent.click(screen.getByRole("button",{name:"Experiment"}));
 fireEvent.change(screen.getByRole("slider",{name:/Sorted prefix length/}),{target:{value:"0"}});
 expect(screen.getByText("Empty collection")).toBeTruthy();
 expect(screen.getByText(/no comparisons are needed/)).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Next frame"}));
 expect(screen.getByText("Output: -1")).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Show implementation and shortcut"}));
 expect(screen.getByText(/n=0 # search the first n sorted values/)).toBeTruthy();
});
