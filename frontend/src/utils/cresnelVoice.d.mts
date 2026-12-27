export function pickVoice<T extends {localService:boolean;lang:string;voiceURI:string}>(voices:T[],preferred:string):T|null;
export function narrationRate(speed:number):number;
export function createSpeechOwner(synth:Pick<SpeechSynthesis,"speak"|"cancel">):{start(owner:object,utterance:SpeechSynthesisUtterance & {__interrupted?:()=>void}):void;stop(owner:object):boolean;owns(owner:object,utterance:SpeechSynthesisUtterance):boolean;finish(owner:object,utterance:SpeechSynthesisUtterance):boolean};
