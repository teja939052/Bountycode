import {describe,it,expect} from 'vitest';
import {experimentKind,loopIndices,joinRows,profitPercent,hasWaitCycle} from './conceptModels.mjs';
describe('topic-specific formative simulations',()=>{
 it('requires the exact canonical binding',()=>{expect(experimentKind('kinetic.sql.011.v2','sql.left_join')).toBe('join');expect(experimentKind('kinetic.sql.011.v2','sql.right_join')).toBeNull();expect(experimentKind('__proto__','sql.left_join')).toBeNull()});
 it('includes the pseudocode TO bound',()=>{expect(loopIndices(3)).toEqual([0,1,2,3]);expect(loopIndices(0)).toEqual([0]);expect(()=>loopIndices(-1)).toThrow()});
 it('preserves unmatched left rows and duplicate matches',()=>{const orders=[{customer:1,id:'O1'},{customer:1,id:'O2'}];expect(joinRows([1,2],orders,'left')).toEqual([[1,'O1'],[1,'O2'],[2,null]]);expect(joinRows([1,2],orders,'inner')).toEqual([[1,'O1'],[1,'O2']]);expect(joinRows([1],[],'left')).toEqual([[1,null]])});
 it('uses cost as the percentage base',()=>{expect(profitPercent(400,460)).toBe(15);expect(profitPercent(400,340)).toBe(-15);expect(profitPercent(400,400)).toBe(0);expect(()=>profitPercent(0,40)).toThrow()});
 it('distinguishes waiting from a directed cycle',()=>{expect(hasWaitCycle([['A','B']])).toBe(false);expect(hasWaitCycle([['A','B'],['B','A']])).toBe(true);expect(hasWaitCycle([['A','B'],['B','C'],['C','A']])).toBe(true);expect(hasWaitCycle([])).toBe(false)})
});
