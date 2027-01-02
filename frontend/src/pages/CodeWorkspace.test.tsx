import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { MemoryRouter, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import CodeWorkspace from "./CodeWorkspace";

function CanonicalCompilerPath() {
  const location=useLocation(),navigate=useNavigate();
  return <><span>{location.pathname}</span><button onClick={()=>navigate(-1)}>Back</button></>;
}
describe("legacy authenticated code workspace",()=>{
 afterEach(cleanup);
 it("replaces the duplicate execution route with the single canonical compiler",()=>{
  render(<MemoryRouter initialEntries={["/learn","/learn/code-workspace"]} initialIndex={1}>
   <Routes>
    <Route path="/learn" element={<span>Learning home</span>}/>
    <Route path="/learn/code-workspace" element={<CodeWorkspace/>}/>
    <Route path="/compiler/:language" element={<CanonicalCompilerPath/>}/>
   </Routes>
  </MemoryRouter>);
  expect(screen.getByText("/compiler/python")).toBeInTheDocument();
  expect(screen.queryByText(/mark step complete/i)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button",{name:"Back"}));
  expect(screen.getByText("Learning home")).toBeInTheDocument();
 });
});
