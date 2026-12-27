import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type V=Record<string,number>;
// Explicit mathematical formulas for the existing models, not generated answers.
export const equationRules:Readonly<Record<number,{label:string;formula:(v:V)=>string}>>={
35:{label:"ADD IN MODULAR ARITHMETIC",formula:v=>"("+v.a+" + "+v.b+") mod "+v.m},
36:{label:"MULTIPLY IN MODULAR ARITHMETIC",formula:v=>"("+v.a+" × "+v.b+") mod "+v.m},
37:{label:"LAST DIGIT CYCLE",formula:v=>v.base+"^"+v.exponent+" mod 10"},
38:{label:"DIVISIBILITY BY NINE",formula:v=>"("+v.a+" + "+v.b+" + d) mod 9 = 0"},
39:{label:"COUNT MULTIPLES IN A CLOSED INTERVAL",formula:v=>"floor("+ (v.l+v.width)+"/"+v.d+") − floor("+(v.l-1)+"/"+v.d+")"},
40:{label:"COUNT INDEPENDENT EXPONENT CHOICES",formula:v=>"("+v.a+" + 1) × ("+v.b+" + 1)"},
41:{label:"MAKE EVERY EXPONENT EVEN",formula:v=>"2^("+v.a+" mod 2) × 3^("+v.b+" mod 2) × 5^("+v.d+" mod 2)"},
42:{label:"COUNT FACTORS OF FIVE",formula:v=>"floor("+v.n+"/5) + floor("+v.n+"/25) + …"},
43:{label:"EUCLIDEAN ALGORITHM",formula:v=>"gcd("+v.a+", "+v.b+")"},
44:{label:"NEXT COMMON OCCURRENCE",formula:v=>v.a+" × "+v.b+" / gcd("+v.a+", "+v.b+")"},
46:{label:"REPEATING DECIMAL",formula:v=>"10x − x = "+v.digit+"; isolate x"},
47:{label:"REVERSE AN INCREASE",formula:v=>v.final+" / (1 + "+v.p+"/100)"},
48:{label:"RELATIVE PERCENTAGE CHANGE",formula:v=>"100 × ("+v.next+" − "+v.old+") / "+v.old},
52:{label:"REVERSE A LOSS",formula:v=>v.sale+" / (1 − "+v.p+"/100)"},
54:{label:"REVERSE A DISCOUNT AFTER PROFIT",formula:v=>v.cost+" × (100 + "+v.p+") / (100 − "+v.d+")"},
55:{label:"ISOLATE PRINCIPAL",formula:v=>"100 × "+v.interest+" / ("+v.r+" × "+v.t+")"},
56:{label:"TIME TO TARGET SIMPLE INTEREST",formula:v=>"100 × "+v.goal+" / ("+v.p+" × "+v.r+")"},
57:{label:"COMPOUND VERSUS SIMPLE INTEREST",formula:v=>v.p+" × ("+v.r+"/100)^2"},
60:{label:"MATCH THE SHARED RATIO TERM",formula:v=>"("+v.a+" × "+v.d+") : ("+v.b+" × "+v.e+")"},
61:{label:"CONSERVE TOTAL WORK",formula:v=>v.workers+" × "+v.days+" / "+v.next},
62:{label:"WEIGHT BY INVESTED DURATION",formula:v=>"("+v.a+" × "+v.x+") : ("+v.b+" × "+v.y+")"},
63:{label:"CHANGE IN A MEAN",formula:v=>v.mean+" + ("+v.next+" − "+v.old+") / "+v.n},
64:{label:"RECOVER THE MISSING OBSERVATION",formula:v=>v.n+" × mean − "+v.known},
68:{label:"SUBTRACT WORK RATES",formula:v=>v.joint+" − "+v.a+" (nonnegative required)"},
69:{label:"SOLO WORK THEN JOINT WORK",formula:v=>"("+v.job+" − "+v.a+" × "+v.days+") / ("+v.a+" + "+v.b+")"},
71:{label:"EQUAL-DISTANCE AVERAGE SPEED",formula:v=>"2 × "+v.a+" × "+v.b+" / ("+v.a+" + "+v.b+")"},
76:{label:"UPSTREAM AND DOWNSTREAM",formula:v=>"(("+v.u+" + "+v.v+") + ("+v.u+" − "+v.v+")) / 2"},
77:{label:"AGE RATIO AFTER TIME ELAPSES",formula:v=>"("+v.a+" × "+v.k+" + "+v.t+") : (("+v.a+" + "+v.gap+") × "+v.k+" + "+v.t+")"},
78:{label:"ELIMINATE Y BY ADDITION",formula:v=>"x = ("+v.sum+" + "+v.diff+") / 2"}
};
export const equationSceneIds=Object.freeze(Object.keys(equationRules).map(n=>"quant-closure-"+n));
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
function splitText(s:string,limit:number){const out:string[]=[];let row="";for(const word of s.split(" ")){if(row.length+word.length+1>limit&&row){out.push(row);row=word}else row+=(row?" ":"")+word}if(row)out.push(row);return out}
export default function EquationWorkshop({id,values,before,after,phase}:{id:string;values:V;before:Frame;after:Frame;phase:number}){
 const {ref,width}=useStageWidth(),n=Number(id.replace("quant-closure-","")),rule=equationRules[n],p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before;
 const formula=splitText(rule.formula(values),Math.max(17,Math.floor((width-42)/7.5))),base=57+formula.length*21;
 const initial=cur.title==="Read the values",rows=cur.cells,previous=before.cells;
 const cols=Math.max(1,Math.floor((width-24)/140)),cw=(width-24)/cols;
 let picture:import("react").ReactNode,height=base+Math.ceil(Math.max(1,rows.length)/cols)*53+50;
 if([35,36,37].includes(n)){
  const modulus=n===37?10:values.m,angle=(i:number)=>2*Math.PI*i/modulus-Math.PI/2,cx=width/2,cy=base+93,r=Math.min(70,(width-50)/2),raw=(f:Frame)=>Number(f.output??f.cells.at(-1)?.value),a=before.title==="Read the values"?0:raw(before),b=after.title==="Read the values"?0:raw(after),valid=(x:number)=>Number.isFinite(x)?((x%modulus)+modulus)%modulus:0,aa=valid(a),bb=valid(b);
  const theta=angle(aa+(bb-aa)*p);
  height=base+230;picture=<><circle cx={cx} cy={cy} r={r} stroke="#cbd5e1" strokeWidth="2" fill="#f8fafc"/>{Array.from({length:modulus},(_,i)=><g key={i}><circle cx={cx+r*Math.cos(angle(i))} cy={cy+r*Math.sin(angle(i))} r="9" fill={i===(done?bb:aa)?"#7c3aed":"white"} stroke="#cbd5e1"/><text x={cx+r*Math.cos(angle(i))} y={cy+r*Math.sin(angle(i))+3.5} textAnchor="middle" fontSize="9" fill={i===(done?bb:aa)?"white":"#475569"}>{i}</text></g>)}{!initial&&<g><line x1={cx} y1={cy} x2={cx+(r-14)*Math.cos(theta)} y2={cy+(r-14)*Math.sin(theta)} stroke="#7c3aed" strokeWidth="3"/><circle cx={cx} cy={cy} r="4" fill="#7c3aed"/></g>}<text x={cx} y={cy+r+31} textAnchor="middle" fontSize="12" fontWeight="700" fill="#475569">{initial?"Residues are 0 through "+(modulus-1):cur.title+" · "+(cur.output??cur.cells.at(-1)?.value??"")}</text></>;
 }else{
  // Values of unlike units must not be put on one proportional scale.
  picture=<>{rows.map((c,i)=>{const x=12+i%cols*cw,y=base+Math.floor(i/cols)*53,old=previous.find(v=>v.label===c.label),changed=old?.value!==c.value,progress=done&&changed?phaseBetween(phase,.85,1):1;return <g key={c.label+":"+i} transform={"translate("+x+" "+(y+12*(1-progress))+")"} opacity={.5+.5*progress}><rect width={cw-7} height="45" rx="8" fill={initial?"#eff6ff":c.active?"#fef3c7":"#fff"} stroke={c.active?"#d97706":"#cbd5e1"}/><text x="8" y="15" fontSize="10" fill="#475569">{short(c.label,Math.floor(cw/6)-2)}</text><text x="8" y="34" fontSize="15" fontWeight="750" fill="#0f172a">{short(c.value,Math.floor(cw/8)-1)}</text><title>{c.label+": "+c.value}</title></g>})}<text x="16" y={height-17} fontSize="11" fill="#475569">{cur.output!==undefined?"Result: "+cur.output:cur.title}</text></>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Mathematical formula and calculation stages" data-primitive="equation-workshop"><text x="16" y="22" fontSize="11" fontWeight="750" fill="#b45309">{rule.label}</text><rect x="12" y="35" width={width-24} height={formula.length*21+13} rx="8" fill="#fffbeb" stroke="#f59e0b"/>{formula.map((line,i)=><text key={i} x={width/2} y={53+i*21} textAnchor="middle" fontSize="13" fontWeight="650" fill="#92400e">{line}</text>)}{picture}</svg><p className="bc-vp-help">The expression uses the current inputs; the intermediate and final answers come from the original deterministic calculation.</p></div>
}
