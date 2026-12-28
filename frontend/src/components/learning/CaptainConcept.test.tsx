// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,describe,expect,it,vi} from "vitest";
vi.mock("./GuideCreature",()=>({default:()=>null}));
vi.mock("./useCresnelVoice",()=>({useCresnelVoice:()=>({localVoice:null,stop:()=>{}}),CresnelVoiceSelect:()=>null}));
import CaptainConcept from "./CaptainConcept";
afterEach(cleanup);
describe("concept study marks",()=>{
 it("keeps marks while navigating sections and clears them for new content",()=>{
  const {rerender}=render(<CaptainConcept title="Variables" content={'A **name** stores a value.\n\nA value can change.'}/>);
  expect(screen.getAllByText('name')[0].tagName).toBe('STRONG');
  fireEvent.click(screen.getByRole('button',{name:'Mark section'}));
  expect(screen.getByRole('button',{name:'Unmark section'})).toHaveAttribute('aria-pressed','true');
  fireEvent.click(screen.getByRole('button',{name:'Next explanation section'}));
  expect(screen.getByRole('button',{name:'Mark section'})).toHaveAttribute('aria-pressed','false');
  fireEvent.click(screen.getByRole('button',{name:'Previous explanation section'}));
  expect(screen.getByRole('button',{name:'Unmark section'})).toBeTruthy();
  rerender(<CaptainConcept title="Arrays" content="New lesson."/>);
  expect(screen.getByRole('button',{name:'Mark section'})).toHaveAttribute('aria-pressed','false');
 });
});
