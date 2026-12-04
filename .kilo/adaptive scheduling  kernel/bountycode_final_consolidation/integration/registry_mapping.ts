// Use in the existing dispatch ONLY for explicit Studio preview engine IDs.
// All ordinary lessons must continue through their original renderer; no fallthrough to stack.
import { registry } from '@/components/learning/studio/registry.js';
export function studioFamilyFor(engineId:string|null|undefined):string|null {
 if(!engineId || !engineId.startsWith('studio_') || !engineId.endsWith('_v1'))return null;
 const family=engineId.slice(7,-3);
 return Object.prototype.hasOwnProperty.call(registry,family)?family:null;
}
