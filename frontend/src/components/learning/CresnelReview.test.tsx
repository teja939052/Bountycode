import {describe,it,expect} from "vitest";
import {fireEvent,render,screen} from "@testing-library/react";
import {CresnelStory} from "./CresnelReview";

const story={
 lesson_id:"example.01",version:1,title:"Sample",objective:"Understand an example",theme:"iris",
 scenes:["feel","discover","predict","build","break","transfer","return"].map(phase=>({phase,narration:"Scene "+phase,prompt:null})),
 prediction:{prompt:"Which value?",options:["1","2"],correct_index:1,hints:["Read the value"],explanation:"Two is correct"},
 example:{language:"python",code:"print(2)",expected:"2"},
 transfer:{prompt:"Try another",expected:"3"},visual_lab_available:false,review_only:true as const
};
describe("Cresnel review story",()=>{
 it("requires a formative prediction or explanation before revealing the result and resets",()=>{
  render(<CresnelStory story={story} preferredLanguage="python"/>);
  const next=()=>screen.getByRole("button",{name:"Continue"}) as HTMLButtonElement;
  fireEvent.click(next());fireEvent.click(next());
  expect(next().disabled).toBe(true);
  expect(screen.queryByText("Authored expected result")).toBeNull();
  fireEvent.click(screen.getByRole("radio",{name:"1"}));
  fireEvent.click(screen.getByRole("button",{name:"Check prediction"}));
  expect(next().disabled).toBe(true);
  fireEvent.click(screen.getByRole("button",{name:"Reveal next hint"}));
  expect(screen.getByText("Read the value")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Show explanation"}));
  expect(next().disabled).toBe(false);
  fireEvent.click(next());
  expect(screen.getByText("Authored expected result")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Reset"}));
  expect(screen.queryByText("Authored expected result")).toBeNull();
  expect(screen.getByText("Scene feel")).toBeTruthy();
 });
});
