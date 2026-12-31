import {describe,expect,it,vi} from "vitest";
import {render,screen,fireEvent} from "@testing-library/react";
import PercentageScene from "./PercentageScene";
const nodes=[{id:"a",label:"Original",value:"100",scale:1},{id:"b",label:"After increase",value:"120",scale:1},{id:"c",label:"After decrease",value:"96",scale:.8}];
const edges=[{from:0,to:1,base:"100",rate:"20",delta:"20"},{from:1,to:2,base:"120",rate:"-20",delta:"-24"}];
describe("percentage changing-base scene",()=>{
 it("reveals each exact server state sequentially and resets",()=>{render(<PercentageScene nodes={nodes} edges={edges}/>);expect(screen.queryByText("120")).toBeNull();fireEvent.click(screen.getByRole("button",{name:"Next change"}));expect(screen.getByText("After increase")).toBeVisible();fireEvent.click(screen.getByRole("button",{name:"Next change"}));expect(screen.getAllByText("120").length).toBeGreaterThan(0);expect(screen.getByText("-24")).toBeVisible();fireEvent.click(screen.getByRole("button",{name:"Reset"}));expect(screen.queryByText("-24")).toBeNull();});
 it("respects reduced motion while keeping manual controls",()=>{const media=window.matchMedia;window.matchMedia=vi.fn().mockReturnValue({matches:true,addEventListener:vi.fn(),removeEventListener:vi.fn()});render(<PercentageScene nodes={nodes} edges={edges}/>);expect(screen.queryByRole("button",{name:"Play"})).toBeNull();expect(screen.getByRole("button",{name:"Next change"})).toBeEnabled();window.matchMedia=media;});
});
