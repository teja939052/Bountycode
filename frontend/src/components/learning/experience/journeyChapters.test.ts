import {describe,expect,it} from 'vitest';
import {chapterFor,chapterGroups} from './journeyChapters';
describe('expedition chapters',()=>{
 it('maps subject aliases consistently',()=>{
  expect(chapterFor('Computational Thinking').id).toBe('foundations');
  expect(chapterFor('dsa').id).toBe('algorithms');
  for(const d of ['ct','pseudo','shared_programming','absolute_beginner','architecture'])expect(chapterFor(d).id).toBe('foundations');
  expect(chapterFor('git_se').id).toBe('systems');
  expect(chapterFor('computer networks').id).toBe('systems');
  expect(chapterFor('logical-reasoning').id).toBe('placement');
 });
 it('preserves every item exactly once, including unclassified curriculum',()=>{
  const items=['python','dsa','sql','aptitude','unknown'];
  const grouped=chapterGroups(items,x=>x);
  expect(grouped.flatMap(g=>g.items)).toEqual(items);
  expect(grouped.at(-1)?.chapter.id).toBe('other');
 });
});
