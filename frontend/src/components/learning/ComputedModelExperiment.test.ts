import {expect,it} from "vitest";
import {firstChangedState} from "./ComputedModelExperiment";

it("finds the first visual state change even when the text cells are unchanged",()=>{
 const first={title:"Move",detail:"",cells:[],coordinate:{x:0,y:0}};
 const next={...first,coordinate:{x:2,y:0}};
 expect(firstChangedState([first],[next])).toMatchObject({index:0,label:"Coordinates",before:'{"x":0,"y":0}',after:'{"x":2,"y":0}'});
 expect(firstChangedState([first],[first])).toBeNull();
});


it("reports a changed active window even when its values stay equal",()=>{
 const before={title:"Window",detail:"",cells:[{label:"0",value:"1",active:true}]};
 const after={...before,cells:[{label:"0",value:"1",active:false}]};
 expect(firstChangedState([before],[after])).toEqual({index:0,label:"0 active state",before:"Active",after:"Inactive"});
});
