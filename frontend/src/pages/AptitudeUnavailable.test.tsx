import {it,expect} from "vitest";
import {render,screen} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import AptitudeUnavailable from "./AptitudeUnavailable";

it("explains unavailable aptitude tests and points to available practice",()=>{
 render(<MemoryRouter><AptitudeUnavailable/></MemoryRouter>);
 expect(screen.getByRole("heading",{name:"Aptitude tests are unavailable"})).toBeInTheDocument();
 expect(screen.getByRole("link",{name:"Browse practice"})).toHaveAttribute("href","/prepare?area=practice");
});
