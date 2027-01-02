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

it.each([
 ["kinetic.cn.006.v2","networking.ip_addressing","Predict IPv4 address width in bits","32","Address width: 32"],
 ["kinetic.cn.007.v2","networking.subnetting","Predict total addresses in the block","64","Block size: 64"],
 ["kinetic.cn.010.v2","networking.routing","Predict selected next hop","specific","Next hop: specific"],
] as const)("binds foundation source %s to the exact calculation",async(lessonId,skill,label,prediction,result)=>{
 render(<ConceptExperiment skill={skill} lessonId={lessonId}/>);
 fireEvent.change(await screen.findByLabelText(label),{target:{value:prediction}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent(result);
});

it("teaches ARP resolving the gateway MAC for a remote IP packet",async()=>{
 render(<ConceptExperiment skill="networking.ip_addressing" lessonId="kinetic.cn.005.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict resolved next-hop MAC"),{target:{value:"02:00:00:00:00:01"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Resolved MAC: 02:00:00:00:00:01");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/resolve the gateway's local interface/)).toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("IP destination")).toBeInTheDocument();
 expect(screen.getByText("203.0.113.9")).toBeInTheDocument();
});

it("shows IPv6 group expansion and a normalized compressed address",async()=>{
 render(<ConceptExperiment skill="networking.ip_addressing" lessonId="kinetic.cn.009.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict IPv6 address width in bits"),{target:{value:"128"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Address width: 128");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("2001:db8::1")).toBeInTheDocument();
});

it("forwards a known Ethernet unicast toward port 3 without flooding",async()=>{
 render(<ConceptExperiment skill="networking.switching" lessonId="kinetic.cn.011.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict egress port"),{target:{value:"3"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Forwarded port: 3");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/known unicast is sent toward the recorded port/)).toBeInTheDocument();
});
