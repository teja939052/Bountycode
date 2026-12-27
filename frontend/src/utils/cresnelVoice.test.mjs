import test from "node:test";
import assert from "node:assert/strict";
import {pickVoice,narrationRate,createSpeechOwner} from "./cresnelVoice.mjs";
test("only local English voices are selectable",()=>{
 const a={voiceURI:"remote",lang:"en-IN",localService:false},b={voiceURI:"us",lang:"en-US",localService:true},c={voiceURI:"india",lang:"en-IN",localService:true};
 assert.equal(pickVoice([a,b,c],"remote"),c);assert.equal(pickVoice([a,b,c],"us"),b);assert.equal(pickVoice([a],"remote"),null);
 assert.equal(narrationRate(2),1.65);assert.equal(narrationRate(.5),.65);assert.equal(narrationRate(NaN),1.25);
});
test("old owners cannot cancel new narration",()=>{
 let calls=[],interrupted=0;
 const o=createSpeechOwner({speak:u=>calls.push(u),cancel:()=>calls.push("cancel")});
 const a={},b={},u={__interrupted:()=>interrupted++},v={};
 o.start(a,u);o.start(b,v);assert.equal(interrupted,1);
 assert.equal(o.stop(a),false);assert.equal(o.stop(b),true);
 assert.deepEqual(calls,[u,"cancel",v,"cancel"]);
});
test("stale finish does not remove new utterance ownership",()=>{
 const o=createSpeechOwner({speak:()=>{},cancel:()=>{}}),owner={},a={},b={};
 o.start(owner,a);o.start(owner,b);o.finish(owner,a);assert.equal(o.stop(owner),true);
});

test("only the active utterance can complete or report speech state",()=>{
 const o=createSpeechOwner({speak:()=>{},cancel:()=>{}}),owner={},first={},second={};
 o.start(owner,first);assert.equal(o.owns(owner,first),true);
 o.start(owner,second);assert.equal(o.owns(owner,first),false);assert.equal(o.finish(owner,first),false);
 assert.equal(o.owns(owner,second),true);assert.equal(o.finish(owner,second),true);assert.equal(o.finish(owner,second),false);
});
