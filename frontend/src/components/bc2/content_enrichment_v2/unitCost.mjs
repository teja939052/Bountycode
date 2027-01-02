// Constant-cost formative model. Currency is parsed as integral paise and
// results retain exact rational rupees-per-unit rather than floating arithmetic.
function money(raw,label,max) {
  if(typeof raw!=='string' && typeof raw!=='number')throw Error(`Enter ${label}.`);
  const match=String(raw).trim().match(/^(\d{1,7})(?:\.(\d{1,2}))?$/);
  if(!match)throw Error(`Enter ${label} in rupees with at most two decimal places.`);
  const amount=BigInt(match[1])*100n+BigInt((match[2]??'').padEnd(2,'0'));
  if(amount>BigInt(max)*100n)throw Error(`${label} must not exceed ₹${max}.`);
  return amount;
}
function volume(raw,label) {
  if((typeof raw!=='string'&&typeof raw!=='number')||!/^\d{1,6}$/.test(String(raw).trim()))throw Error(`Enter ${label} as positive whole units.`);
  const value=Number(raw);
  if(value<1||value>100000)throw Error(`${label} must be 1–100000: unit cost is undefined at zero output.`);
  return BigInt(value);
}
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a;}
function paiseText(p) {
  const whole=p/100n, remainder=p%100n;
  return remainder===0n?String(whole):`${whole}.${String(remainder).padStart(2,'0').replace(/0$/,'')}`;
}
function exactRupees(paise,units) {
  // Convert paise/unit to a reduced rupee rational. Prefer an exact decimal
  // only if it is representable to the nearest paise without any rounding.
  if(paise%units===0n)return paiseText(paise/units);
  const denominator=100n*units, common=gcd(paise,denominator);
  return `${paise/common}/${denominator/common}`;
}
function roundedRupees(paise,units) {
  // Nonnegative money; explicitly round half a paise upwards.
  const rounded=paise/units+((paise%units)*2n>=units?1n:0n);
  return `${rounded/100n}.${String(rounded%100n).padStart(2,'0')}`;
}
const headers=['Output (units)','Fixed total (₹)','Variable total (₹)','Fixed / unit (₹)','Variable / unit (₹)','Average / unit (exact ₹)','Average / unit (rounded ₹)'];
export const unitCostModels={
  unitCostSensitivity(input){
    const fixed=money(input.fixed,'fixed cost',1000000), variable=money(input.variable,'variable cost per unit',100000);
    const volumes=['volumeA','volumeB','volumeC'].map((key,index)=>volume(input[key],`volume ${'ABC'[index]}`));
    const scenarios=volumes.map((units,index)=>{
      const variableTotal=variable*units,total=fixed+variableTotal;
      const row=[String(units),paiseText(fixed),paiseText(variableTotal),exactRupees(fixed,units),paiseText(variable),exactRupees(total,units),roundedRupees(total,units)];
      return {id:'ABC'[index],units,total,row};
    });
    const frames=[{
      title:'Separate fixed cost and variable cost',
      detail:`Assume fixed cost ₹${paiseText(fixed)} and variable cost ₹${paiseText(variable)} per unit remain unchanged across all three volumes. Total cost = fixed cost + variable cost × output.`,
      stage:'assumptions',cells:[{label:'Fixed total (₹)',value:paiseText(fixed)},{label:'Variable / unit (₹)',value:paiseText(variable)}],
    }];
    for(const scenario of scenarios){
      const [units,,,,,average,rounded]=scenario.row;
      frames.push({
        title:`Spread fixed cost across volume ${scenario.id}`,
        detail:`At ${units} units, total cost ₹${paiseText(scenario.total)} ÷ ${units} gives ₹${average} per unit (₹${rounded} rounded to a paise). Variable cost per unit remains unchanged.`,
        stage:'divide-total',headers,rows:[scenario.row],rowIds:[scenario.id],
        cells:[{label:'Fixed / unit (₹)',value:scenario.row[3],active:true},{label:'Variable / unit (₹)',value:scenario.row[4]},{label:'Average / unit (₹)',value:average}],
      });
    }
    frames.push({
      title:'Compare average cost at the three volumes',
      detail:fixed===0n?'With no fixed cost, every positive volume has the same average cost.':
        'Higher output reduces the fixed cost per unit, not the variable cost per unit. Compare exact values before rounding; if variable cost or fixed cost changes, recompute rather than extrapolate.',
      stage:'comparison',headers,rows:scenarios.map(s=>s.row),rowIds:scenarios.map(s=>s.id),cells:[],
    });
    return {frames,result:scenarios.map(s=>s.row[5])};
  },
};
