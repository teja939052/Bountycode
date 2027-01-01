// Source-backed quantitative break-even model. This is a deterministic
// teaching recipe, not a financial recommendation or assessment grader.
function whole(value,label,min,max){
  if(typeof value==='string'&&!value.trim())throw Error(`Enter ${label}.`);
  const result=Number(value);
  if(!Number.isSafeInteger(result)||result<min||result>max)throw Error(`${label} must be a whole number from ${min} to ${max}.`);
  return result;
}

function plan(input,suffix,label){
  const fixed=whole(input[`fixed${suffix}`],`${label} fixed cost`,0,1000000);
  const variable=whole(input[`variable${suffix}`],`${label} variable cost per unit`,0,100000);
  const price=whole(input[`price${suffix}`],`${label} price per unit`,0,100000);
  const contribution=price-variable;
  const units=fixed===0?0:contribution>0?Math.ceil(fixed/contribution):null;
  return {label,fixedCost:fixed,variableCost:variable,price,contributionPerUnit:contribution,breakEvenUnits:units};
}

function frame(title,detail,plans,stage){
  return {title,detail,cells:[],stage,headers:['Plan','Fixed cost','Price / unit','Variable / unit','Contribution / unit','Break-even units'],rows:plans.map(p=>[
    p.label,p.fixedCost,p.price,p.variableCost,p.contributionPerUnit,p.breakEvenUnits===null?'No finite positive volume':p.breakEvenUnits,
  ])};
}

export const breakEvenModels={
  breakEven(input){
    const first=plan(input,'A','Plan A'),second=plan(input,'B','Plan B'),plans=[first,second],frames=[];
    frames.push(frame('Set each plan’s per-unit contribution',
      'Contribution is price minus variable cost. Fixed cost must be covered by total contribution.',plans,'contribution'));
    for(const current of plans){
      const detail=current.fixedCost===0
        ?'No fixed cost remains to recover, so zero sales are the break-even point.'
        :current.contributionPerUnit<=0
          ?'Contribution is not positive. With positive fixed cost, no finite positive sales count reaches break-even.'
          :`Divide fixed cost by contribution (${current.fixedCost} ÷ ${current.contributionPerUnit}) and round up to a whole unit.`;
      frames.push(frame(`Calculate ${current.label} break-even units`,detail,[current],current.breakEvenUnits===null?'unreachable':'break-even'));
    }
    const finite=plans.filter(p=>p.breakEvenUnits!==null);
    const lower=finite.length===0?'neither':finite.length===1?finite[0].label:
      finite[0].breakEvenUnits===finite[1].breakEvenUnits?'same':
      finite[0].breakEvenUnits<finite[1].breakEvenUnits?finite[0].label:finite[1].label;
    const comparisonDetail=lower==='neither'
      ?'Neither plan reaches break-even at a finite positive sales count with the current inputs.'
      :lower==='same'?`Both plans reach break-even at ${finite[0].breakEvenUnits} unit(s).`
        :finite.length===1?`${lower} is the only plan with a finite break-even volume (${finite[0].breakEvenUnits} unit(s)).`
          :`${lower} reaches break-even at a lower sales volume than the other plan.`;
    frames.push(frame('Compare the plans',comparisonDetail,plans,'comparison'));
    return {frames,result:{plans,lowerBreakEvenPlan:lower}};
  },
};
