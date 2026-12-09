import {describe,expect,it} from 'vitest';
import {searchDecision,prefixRange} from './ConceptExperiment';
import {emblemKind} from './experience/BadgeEmblem';
describe('concept experiments',()=>{
 it('narrows a sorted range using actual values',()=>{
   const a=[2,5,8,12,16,23,38,45];
   expect(searchDecision(a,0,7,23)).toEqual({mid:3,decision:'right'});
   expect(searchDecision(a,4,7,23)).toEqual({mid:5,decision:'found'});
   expect(searchDecision(a,4,7,13)).toEqual({mid:5,decision:'left'});
   expect(searchDecision(a,5,4,19)).toBeNull();
 });
 it('calculates inclusive range sums with negative values',()=>{
   expect(prefixRange([4,-2,7,3,-1,5],1,4)).toEqual({prefix:[0,4,2,9,12,11,16],sum:7});
   expect(prefixRange([4,-2,7],1,1).sum).toBe(-2);
 });
 it('uses six distinct named insignia and a safe unknown-badge fallback',()=>{
   expect(new Set(['first_day','streak_3','streak_7','streak_30','active_30','active_100'].map(emblemKind)).size).toBe(6);
   expect(emblemKind('unknown')).toBe('legacy');
 });
});
