import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});

it("binds the OSI source to seven editable layer and data-unit predictions",async()=>{
 render(<ConceptExperiment skill="networking.osi_model" lessonId="kinetic.cn.001.v2"/>);
 fireEvent.change(await screen.findByLabelText("OSI layer"),{target:{value:"network"}});
 fireEvent.change(screen.getByLabelText("Predict layer data unit"),{target:{value:"packet"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent("Data unit: packet");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/IP routers forward packets/)).toBeInTheDocument();
});

it("traces TCP encapsulation from application data through an IP packet and link frame",async()=>{
 render(<ConceptExperiment skill="networking.tcp_ip_stack" lessonId="kinetic.cn.002.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict encapsulation path"),{target:{value:"application data → segment → IP packet → link frame"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/TCP provides a byte stream/)).toBeInTheDocument();
});
