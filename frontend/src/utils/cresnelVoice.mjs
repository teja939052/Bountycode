// Local-only speech preference and ownership. No audio recording or uploads.
export function pickVoice(voices,preferred){
 const local=Array.isArray(voices)?voices.filter(v=>v&&v.localService===true&&typeof v.lang==="string"&&/^en(?:-|$)/i.test(v.lang)):[];
 return local.find(v=>v.voiceURI===preferred)??local.find(v=>v.lang.toLowerCase()==="en-in")??local[0]??null;
}
export function narrationRate(speed){
 return Number.isFinite(speed)?Math.min(1.65,Math.max(.65,speed)):1.25;
}
export function createSpeechOwner(synth){
 let active=null;
 return {
  start(owner,utterance){
   if(active){const previous=active;active=null;previous.utterance.onend=null;previous.utterance.onerror=null;synth.cancel();previous.interrupted?.();}
   active={owner,utterance,interrupted:utterance.__interrupted};
   try{synth.speak(utterance)}catch(e){active=null;throw e;}
  },
  stop(owner){
   if(active?.owner!==owner)return false;
   const previous=active;active=null;previous.utterance.onend=null;previous.utterance.onerror=null;synth.cancel();return true;
  },
  owns(owner,utterance){return active?.owner===owner&&active.utterance===utterance;},
  finish(owner,utterance){if(active?.owner!==owner||active.utterance!==utterance)return false;active=null;return true;}
 };
}
