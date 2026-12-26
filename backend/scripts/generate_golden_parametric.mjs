import {generate} from "./golden_parametric.mjs";
import {mkdirSync,writeFileSync} from "node:fs";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL("../app/data/intake/cresnel_v1/parametric/",import.meta.url));
mkdirSync(root,{recursive:true});
for(const batch of generate()){
 const path=resolve(root,"batch_"+String(batch.batch).padStart(2,"0")+".json");
 writeFileSync(path,JSON.stringify(batch,null,2)+"\n",{flag:"wx"});
}
