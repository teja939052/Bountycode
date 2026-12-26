import {describe,it,expect} from "vitest";
import {networkProtocolLabs,networkProtocolBindings} from "./networkProtocolLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(id:string,v:Record<string,number>)=>{const f=networkProtocolLabs.find(d=>d.id==="cn-protocol-"+id)!.trace(v);return f[f.length-1].output};
describe("Network protocol learning labs",()=>{
 it("binds 29 exact concepts",()=>{expect(Object.keys(networkProtocolBindings)).toHaveLength(29);expect(new Set(networkProtocolLabs.map(d=>d.id)).size).toBe(29);for(const [slug,id] of Object.entries(networkProtocolBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles bounded inputs",()=>{for(const d of networkProtocolLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(2);expect(f[f.length-1].output).toBeDefined();return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("checks switching, DNS, HTTP and TLS boundaries",()=>{expect(out("unknown-flood",{ingress:1,option:0})).toBe("2");expect(out("vlan",{source:3,option:0})).toBe("4");expect(out("dns-ttl",{ttl:30,elapsed:30})).toBe("refresh");expect(out("dns-mx",{a:10,b:20,option:0})).toBe("B");expect(out("dhcp-ack",{option:0})).toBe("not bound");expect(out("http-get",{count:4})).toBe("2");expect(out("http-put",{count:4,value:6})).toBe("6");expect(out("http-post",{count:4})).toBe("6");expect(out("http-patch",{count:2,value:3,option:1})).toBe("8");expect(out("http-unauthenticated",{option:0})).toBe("401");expect(out("http-forbidden",{option:0})).toBe("403");expect(out("tls-certificate",{option:1,time:1,host:0})).toBe("rejected");expect(out("tls-forward",{option:1,secret:1})).toBe("not protected")});
});
