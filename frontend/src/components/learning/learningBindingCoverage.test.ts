import {batch12BContrast,batch12BTransfer} from "./batch12BBindings";
import {batch12AContrast,batch12ATransfer} from "./batch12ABindings";
import {describe,it,expect} from "vitest";
import {contrastBindings} from "./contrastBindings";
import {transferBindings} from "./transferBindings";
import {reasoningBindings} from "./reasoningBindings";
import {eliminationBindings} from "./eliminationBindings";
import {contrastAllowed} from "./contrastModel";
import {batch11ProgrammingContrast,batch11ProgrammingTransfer} from "./batch11ProgrammingBindings";
import {batch11CoreTransfer} from "./batch11CoreBindings";
import {sqlOperationBindings} from "./foundation-labs/sqlOperationLabs";
import {systemsNetworkBindings} from "./foundation-labs/systemsNetworkLabs";
import {quantClosureBindings} from "./foundation-labs/quantClosureLabs";
import {dbmsBindings} from "./foundation-labs/dbmsLabs";
import {oopBindings} from "./foundation-labs/oopLabs";
import {sqlRelationalBindings} from "./foundation-labs/sqlRelationalLabs";
import {osStateBindings} from "./foundation-labs/osStateLabs";
import {networkProtocolBindings} from "./foundation-labs/networkProtocolLabs";
import {gitWorkflowBindings} from "./foundation-labs/gitWorkflowLabs";
describe("Batches 6–12 distinct learning bindings",()=>{
 it("counts exactly 300 new Batch 11 slugs",()=>{
 const added=[...Object.keys(batch11ProgrammingContrast),...Object.keys(batch11ProgrammingTransfer),...Object.keys(batch11CoreTransfer)];
 expect(added).toHaveLength(300);expect(new Set(added).size).toBe(300);
 for(const slug of Object.keys(batch11ProgrammingContrast))expect(contrastBindings[slug]).toEqual(batch11ProgrammingContrast[slug]);
 for(const bindings of [batch11ProgrammingTransfer,batch11CoreTransfer])for(const slug of Object.keys(bindings))expect(transferBindings[slug]).toEqual(bindings[slug]);
 });
 it("contains 66 new Batch 12A identities",()=>{const added=[...Object.keys(batch12AContrast),...Object.keys(batch12ATransfer)];expect(added).toHaveLength(66);expect(new Set(added).size).toBe(66);for(const slug of Object.keys(batch12AContrast))expect(contrastBindings[slug]).toEqual(batch12AContrast[slug]);for(const slug of Object.keys(batch12ATransfer))expect(transferBindings[slug]).toEqual(batch12ATransfer[slug]);});
 it("contains 134 new Batch 12B identities",()=>{const added=[...Object.keys(batch12BContrast),...Object.keys(batch12BTransfer)];expect(added).toHaveLength(134);expect(new Set(added).size).toBe(134);for(const slug of Object.keys(batch12BContrast))expect(contrastBindings[slug]).toEqual(batch12BContrast[slug]);for(const slug of Object.keys(batch12BTransfer))expect(transferBindings[slug]).toEqual(batch12BTransfer[slug]);});
 it("counts distinct slugs across the actual simulation maps and formative manifests",()=>{
 const bindings=[sqlOperationBindings,systemsNetworkBindings,quantClosureBindings,dbmsBindings,oopBindings,sqlRelationalBindings,osStateBindings,networkProtocolBindings,gitWorkflowBindings,contrastBindings,transferBindings,reasoningBindings,eliminationBindings];
 const slugs=bindings.flatMap(b=>Object.keys(b));
 expect(slugs).toHaveLength(2050);expect(new Set(slugs).size).toBe(2050);
 });
 it("requires exact version, skill, flag and learn phase for code contrast",()=>{
 const lesson={version:"1.0.0",skill_id:"dsa.test"},binding={version:"1.0.0",skillId:"dsa.test"};
 expect(contrastAllowed(true,"learn",lesson,binding)).toBe(true);
 expect(contrastAllowed(false,"learn",lesson,binding)).toBe(false);
 expect(contrastAllowed(true,"assessment",lesson,binding)).toBe(false);
 expect(contrastAllowed(true,"learn",{...lesson,version:"2"},binding)).toBe(false);
 expect(contrastAllowed(true,"learn",{...lesson,skill_id:"other"},binding)).toBe(false);
 expect(contrastAllowed(true,"learn",lesson,undefined)).toBe(false);
 });
});
