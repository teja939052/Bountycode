import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});

it("shows saved and restored registers across a process context switch",async()=>{
 render(<ConceptExperiment skill="os.process_scheduling" lessonId="kinetic.os.003.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict restored program counter"),{target:{value:"120"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Restored registers")).toBeInTheDocument();
 expect(screen.getByText("SP=900, R1=4")).toBeInTheDocument();
});

it("binds CPU-only waiting time and keeps it distinct from turnaround",async()=>{
 render(<ConceptExperiment skill="os.cpu_scheduling_algorithms" lessonId="kinetic.os.009.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict ready-queue waiting time"),{target:{value:"4"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Waiting time: 4");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Waiting")).toBeInTheDocument();
});

it("binds the existing nonpreemptive SJF foundation to a completion trace",async()=>{
 render(<ConceptExperiment skill="os.cpu_scheduling_algorithms" lessonId="kinetic.os.006.v2"/>);
 fireEvent.change(await screen.findByLabelText("Ready jobs and CPU bursts"),{target:{value:"A:6,B:2,C:4"}});
 fireEvent.change(screen.getByLabelText("Predict nonpreemptive job order"),{target:{value:"B, C, A"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent("Execution order: B, C, A");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Completion")).toBeInTheDocument();
});

it("binds the existing round-robin source to editable queue rotation and a prediction",async()=>{
 render(<ConceptExperiment skill="os.cpu_scheduling_algorithms" lessonId="kinetic.os.007.v2"/>);
 fireEvent.change(await screen.findByLabelText("Ready jobs and CPU bursts"),{target:{value:"A:5,B:3"}});
 fireEvent.change(screen.getByLabelText("Time quantum"),{target:{value:"2"}});
 fireEvent.change(screen.getByLabelText("Predict CPU slice sequence"),{target:{value:"A(2), B(2), A(2), B(1), A(1)"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent("CPU slice order: A(2), B(2), A(2), B(1), A(1)");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Ready before")).toBeInTheDocument();
});
