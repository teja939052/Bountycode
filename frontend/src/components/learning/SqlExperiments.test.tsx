import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);

it.each([
  ["001","Predict the inspected row's change","-10","Inspected change: -10"],
  ["002","Predict the inspected running total","5","Inspected total: 5"],
  ["003","Predict the number of selected people","1","Selected people: 1"],
  ["004","Predict the number of emitted rows","4","Emitted rows: 4"],
])("binds SQL module %s to its computed query model",async(id,label,prediction,result)=>{
  render(<ConceptExperiment skill="sql.queries" lessonId={`kinetic.expansion01.sql.${id}.v1`}/>);
  fireEvent.change(await screen.findByLabelText(label,{}, {timeout:5000}),{target:{value:prediction}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("status")).toHaveTextContent(result);
});

it("keeps the first predecessor NULL and recomputes after changing the inspected row",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.expansion01.sql.001.v1"/>);
  const inspect=await screen.findByLabelText("Inspect sorted result row");
  fireEvent.change(inspect,{target:{value:"1"}});
  fireEvent.change(screen.getByLabelText("Predict the inspected row's change"),{target:{value:"NULL"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Inspected change: NULL");
  fireEvent.change(inspect,{target:{value:"2"}});
  expect(screen.queryByRole("region",{name:"Track the predecessor in each partition"})).toBeNull();
  expect(screen.getByLabelText("Predict the inspected row's change")).toHaveValue("");
});

it("renders the SQL window relation rows through the shared teaching player",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.expansion01.sql.001.v1"/>);
  fireEvent.change(await screen.findByLabelText("Predict the inspected row's change",{}, {timeout:5000}),{target:{value:"15"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  const table=screen.getByRole("table",{name:"Track the predecessor in each partition"});
  expect(within(table).getByRole("columnheader",{name:"Previous value"})).toBeTruthy();
  expect(within(table).getAllByText("NULL")).toHaveLength(2);
  expect(within(table).getByText("15")).toBeTruthy();
});

it("contrasts a peer-group RANGE total with deterministic ROWS",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.expansion01.sql.002.v1"/>);
  const mode=await screen.findByLabelText("Window frame");
  fireEvent.change(screen.getByLabelText("Predict the inspected running total"),{target:{value:"5"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Inspected total: 5");
  fireEvent.change(mode,{target:{value:"ROWS"}});
  fireEvent.change(screen.getByLabelText("Predict the inspected running total"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Inspected total: 2");
});

it("preserves a query input error for correction without showing stale rows",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.expansion01.sql.003.v1"/>);
  fireEvent.change(await screen.findByLabelText("Ranking function"),{target:{value:"RANK"}});
  fireEvent.change(screen.getByLabelText("Predict the number of selected people"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("alert")).toHaveTextContent("Choose ROW_NUMBER or DENSE_RANK");
  expect(screen.queryByRole("region",{name:"Choose people or salary levels"})).toBeNull();
  fireEvent.change(screen.getByLabelText("Ranking function"),{target:{value:"DENSE_RANK"}});
  fireEvent.change(screen.getByLabelText("Predict the number of selected people"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Selected people: 2");
});


it("matches composite SQL join keys as complete order-line pairs",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.046.v3"/>);
  const prediction=await screen.findByLabelText('Predict matched order/line keys (JSON list such as ["1:2","2:1"])');
  fireEvent.change(prediction,{target:{value:'["1:2","2:1"]'}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("region",{name:"Match the complete order-line key"})).toBeTruthy();
});


it("shows every child match in a one-to-many SQL join",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.047.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of joined rows"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Joined row count: 4");
  expect(screen.getByRole("region",{name:"Trace one-to-many join rows"})).toBeTruthy();
});


it("teaches half-open range joins at both interval boundaries",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.048.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict scores that match a band (e.g. [50, 59, 60])"),{target:{value:"[50,59,60]"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Scores matched to bands: [50,59,60]");
  expect(screen.getByRole("region",{name:"Place scores in half-open bands"})).toBeTruthy();
});


it("contrasts a relationship join with the accidental Cartesian product",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.049.v3"/>);
  const prediction=await screen.findByLabelText("Predict joined row count");
  fireEvent.change(prediction,{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Joined row count: 3");
  fireEvent.change(screen.getByLabelText("Join type"),{target:{value:"CROSS"}});
  fireEvent.change(screen.getByLabelText("Predict joined row count"),{target:{value:"12"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Joined row count: 12");
});


it("shows unmatched left rows with NULL on the right",async()=>{
  render(<ConceptExperiment skill="sql.left_join" lessonId="kinetic.sql.extension.050.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of customer rows retained"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customer rows retained: 4");
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByRole("table",{name:"Retain unmatched customers"})).toBeTruthy();
  expect(screen.getAllByText("NULL").length).toBeGreaterThan(0);
});


it("retains customers without qualifying ON matches and shows NULL",async()=>{
  render(<ConceptExperiment skill="sql.left_join" lessonId="kinetic.sql.extension.051.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of customer rows retained"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customer rows retained: 4");
  expect(screen.getAllByText("NULL").length).toBeGreaterThan(0);
});


it("shows WHERE removing NULL-extended rows after a LEFT JOIN",async()=>{
  render(<ConceptExperiment skill="sql.left_join" lessonId="kinetic.sql.extension.052.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict customer rows after the WHERE filter"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customer rows after WHERE: 2");
});


it("reveals only customers with no matching order in an anti-join",async()=>{
  render(<ConceptExperiment skill="sql.left_join" lessonId="kinetic.sql.extension.053.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict customer IDs with no order (e.g. [3])"),{target:{value:"[3]"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customers without orders: [3]");
});


it("renders employee and manager roles from one table",async()=>{
  render(<ConceptExperiment skill="sql.self_join" lessonId="kinetic.sql.extension.054.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict employee IDs that have a manager (e.g. [2, 3])"),{target:{value:"[2,3]"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Employees with a manager: [2,3]");
  expect(screen.getByRole("region",{name:"Match employees with their managers"})).toBeTruthy();
});


it("renders all color-size combinations in a CROSS JOIN",async()=>{
  render(<ConceptExperiment skill="sql.self_join" lessonId="kinetic.sql.extension.055.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of color/size pairs"),{target:{value:"12"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Catalog combinations: 12");
  expect(screen.getByRole("region",{name:"Build the color and size catalog"})).toBeTruthy();
});


it("shows matched and either-side-only records in a FULL JOIN",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.056.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows in the full reconciliation"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Reconciliation rows: 4");
  expect(screen.getByRole("region",{name:"Reconcile both catalogs"})).toBeTruthy();
});


it("shows unmatched customers retained by a RIGHT JOIN",async()=>{
  render(<ConceptExperiment skill="sql.inner_join" lessonId="kinetic.sql.extension.057.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows after keeping all customers"),{target:{value:"5"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Right-preserved order/customer rows: 5");
  expect(screen.getByRole("region",{name:"Keep every customer"})).toBeTruthy();
});


it("renders the scalar subquery cardinality experiment",async()=>{
  render(<ConceptExperiment skill="sql.subqueries" lessonId="kinetic.sql.extension.058.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the scalar result (number, NULL, or ERROR)"),{target:{value:"42"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Scalar subquery result: 42");
  expect(screen.getByRole("region",{name:"Check scalar subquery cardinality"})).toBeTruthy();
});


it("renders IN subquery membership with SQL NULL truth",async()=>{
  render(<ConceptExperiment skill="sql.subqueries" lessonId="kinetic.sql.extension.059.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the IN result (TRUE, FALSE, or UNKNOWN)"),{target:{value:"TRUE"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. IN membership truth: TRUE");
  expect(screen.getByRole("region",{name:"Trace IN subquery membership"})).toBeTruthy();
});


it("renders the derived table and its outer filter",async()=>{
  render(<ConceptExperiment skill="sql.subqueries" lessonId="kinetic.sql.extension.060.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict groups kept by the outer query"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Groups kept by the outer query: 2");
  expect(screen.getByRole("region",{name:"Filter a derived department table"})).toBeTruthy();
});


it("renders grouped totals from a named CTE",async()=>{
  render(<ConceptExperiment skill="sql.subqueries" lessonId="kinetic.sql.extension.061.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows in the named totals relation"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows selected from the CTE: 3");
  expect(screen.getByRole("region",{name:"Name and read grouped totals"})).toBeTruthy();
});


it("renders EXISTS as one result per customer, independent of projection",async()=>{
  render(<ConceptExperiment skill="sql.exists_clause" lessonId="kinetic.sql.extension.062.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict customer IDs with a paid order"),{target:{value:"[1,2,4]"}});
  fireEvent.change(screen.getByLabelText("Subquery select-list expression"),{target:{value:"NULL"}});
  fireEvent.change(screen.getByLabelText("Predict customer IDs with a paid order"),{target:{value:"[1,2,4]"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customers with a paid order: [1,2,4]");
  expect(screen.getByRole("region",{name:"Keep customers with a paid order"})).toBeTruthy();
});


it("renders correlated NOT EXISTS with a NULL child key",async()=>{
  render(<ConceptExperiment skill="sql.exists_clause" lessonId="kinetic.sql.extension.063.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict customer IDs with no paid order"),{target:{value:"[3]"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Customers with no paid order: [3]");
  expect(screen.getByRole("region",{name:"Find customers with no paid order"})).toBeTruthy();
});


it("renders the per-row correlated department mean",async()=>{
  render(<ConceptExperiment skill="sql.exists_clause" lessonId="kinetic.sql.extension.064.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict employee IDs above their own department mean"),{target:{value:'["e2","e4"]'}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent('Prediction matched. Employees above department mean: ["e2","e4"]');
  expect(screen.getByRole("region",{name:"Compare each employee with their department mean"})).toBeTruthy();
});


it("renders quantified ALL comparison truth",async()=>{
  render(<ConceptExperiment skill="sql.exists_clause" lessonId="kinetic.sql.extension.065.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the ALL comparison (TRUE, FALSE, or UNKNOWN)"),{target:{value:"TRUE"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. ALL comparison truth: TRUE");
  expect(screen.getByRole("region",{name:"Compare a value with ALL subquery values"})).toBeTruthy();
});


it("renders duplicate removal across UNION inputs",async()=>{
  render(<ConceptExperiment skill="sql.union_operations" lessonId="kinetic.sql.extension.066.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of rows after UNION"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Distinct UNION rows: 4");
  expect(screen.getByRole("region",{name:"Combine sets and remove duplicates"})).toBeTruthy();
});


it("renders UNION ALL with duplicate rows intact",async()=>{
  render(<ConceptExperiment skill="sql.union_operations" lessonId="kinetic.sql.extension.067.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of rows after UNION ALL"),{target:{value:"5"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows preserved by UNION ALL: 5");
  expect(screen.getByRole("region",{name:"Append set rows and preserve duplicates"})).toBeTruthy();
});


it("renders distinct rows shared by INTERSECT inputs",async()=>{
  render(<ConceptExperiment skill="sql.union_operations" lessonId="kinetic.sql.extension.068.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of distinct shared rows"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Shared INTERSECT rows: 2");
  expect(screen.getByRole("region",{name:"Find shared distinct result rows"})).toBeTruthy();
});


it("renders distinct rows remaining after EXCEPT",async()=>{
  render(<ConceptExperiment skill="sql.union_operations" lessonId="kinetic.sql.extension.069.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of EXCEPT rows"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Distinct left-only rows: 2");
  expect(screen.getByRole("region",{name:"Keep rows found only on the left"})).toBeTruthy();
});


it("renders primary key acceptance and rejection attempts",async()=>{
  render(<ConceptExperiment skill="sql.constraints" lessonId="kinetic.sql.extension.070.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict accepted rows under the primary key"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Accepted primary-key rows: 3");
  expect(screen.getByRole("region",{name:"Enforce primary key identity"})).toBeTruthy();
});


it("renders parent reference checks and nullable foreign keys",async()=>{
  render(<ConceptExperiment skill="sql.constraints" lessonId="kinetic.sql.extension.071.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict accepted child rows"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Accepted child rows: 3");
  expect(screen.getByRole("region",{name:"Validate child references"})).toBeTruthy();
});


it("renders UNIQUE duplicate checks with explicit NULL policy",async()=>{
  render(<ConceptExperiment skill="sql.constraints" lessonId="kinetic.sql.extension.072.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict accepted rows under UNIQUE"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Accepted UNIQUE rows: 4");
  expect(screen.getByRole("region",{name:"Enforce alternate key uniqueness"})).toBeTruthy();
});


it("renders CHECK and NULL constraint behavior",async()=>{
  render(<ConceptExperiment skill="sql.constraints" lessonId="kinetic.sql.extension.073.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict accepted rows under CHECK"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Accepted CHECK rows: 3");
  expect(screen.getByRole("region",{name:"Check the price domain"})).toBeTruthy();
});


it("renders explicit INSERT column mapping",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.074.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict inserted row count"),{target:{value:"1"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows inserted by the teaching model: 1");
  expect(screen.getByRole("region",{name:"Map INSERT values to explicit columns"})).toBeTruthy();
});


it("renders targeted UPDATE behavior",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.075.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows changed by UPDATE"),{target:{value:"1"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows changed: 1");
  expect(screen.getByRole("region",{name:"Update rows selected by WHERE"})).toBeTruthy();
});


it("renders targeted DELETE behavior",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.076.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows removed by DELETE"),{target:{value:"1"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows removed: 1");
  expect(screen.getByRole("region",{name:"Delete rows selected by WHERE"})).toBeTruthy();
});


it("renders CREATE TABLE as schema definition without row data",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.077.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict rows immediately after CREATE TABLE"),{target:{value:"0"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Rows in the new table: 0");
  expect(screen.getByRole("region",{name:"Define an empty relation"})).toBeTruthy();
});


it("renders commit after both transfer writes are staged",async()=>{
  render(<ConceptExperiment skill="sql.acid_transactions" lessonId="kinetic.sql.extension.078.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the transaction decision"),{target:{value:"COMMIT"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Transaction decision: COMMIT");
  expect(screen.getByRole("region",{name:"Commit a completed transfer"})).toBeTruthy();
});


it("renders rollback restoring the opening transfer balances",async()=>{
  render(<ConceptExperiment skill="sql.acid_transactions" lessonId="kinetic.sql.extension.079.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the transaction decision"),{target:{value:"ROLLBACK"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Transaction decision: ROLLBACK");
  expect(screen.getByRole("region",{name:"Roll back an unsuccessful transfer"})).toBeTruthy();
});


it("renders partial rollback to a savepoint",async()=>{
  render(<ConceptExperiment skill="sql.acid_transactions" lessonId="kinetic.sql.extension.080.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the savepoint outcome"),{target:{value:"ROLLED BACK TO SAVEPOINT"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Savepoint outcome: ROLLED BACK TO SAVEPOINT");
  expect(screen.getByRole("region",{name:"Undo only work after a savepoint"})).toBeTruthy();
});


it("renders an atomic multi-write transaction",async()=>{
  render(<ConceptExperiment skill="sql.acid_transactions" lessonId="kinetic.sql.extension.081.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the transaction decision"),{target:{value:"COMMIT"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Transaction decision: COMMIT");
  expect(screen.getByRole("region",{name:"Keep related writes atomic"})).toBeTruthy();
});


it("renders leading-key prefix reasoning for a composite index",async()=>{
  render(<ConceptExperiment skill="sql.indexes" lessonId="kinetic.sql.extension.082.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the usable leading key prefix length"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Structurally constrained key positions: 2");
  expect(screen.getByRole("region",{name:"Trace a composite B-tree prefix"})).toBeTruthy();
});


it("renders additional index maintenance for writes",async()=>{
  render(<ConceptExperiment skill="sql.indexes" lessonId="kinetic.sql.extension.083.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict secondary indexes maintained"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Indexes maintained by this mutation: 3");
  expect(screen.getByRole("region",{name:"Trace index storage and write work"})).toBeTruthy();
});


it("renders EXPLAIN without claiming a real plan",async()=>{
  render(<ConceptExperiment skill="sql.indexes" lessonId="kinetic.sql.extension.084.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict EXPLAIN behavior"),{target:{value:"PLANNED STRATEGY ONLY"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Plan inspection mode: PLANNED STRATEGY ONLY");
  expect(screen.getByRole("region",{name:"Inspect a database execution plan"})).toBeTruthy();
});


it("renders direct range predicate guidance without claiming index use",async()=>{
  render(<ConceptExperiment skill="sql.indexes" lessonId="kinetic.sql.extension.085.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the predicate shape"),{target:{value:"DIRECT RANGE SHAPE"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Timestamp filter shape: DIRECT RANGE SHAPE");
  expect(screen.getByRole("region",{name:"Compare direct and wrapped timestamp filters"})).toBeTruthy();
});

it("renders RANK ties and the skipped position",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.086.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict RANK for the selected order ID"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Selected order rank: 3");
  expect(screen.getByRole("region",{name:"Rank tied order amounts with gaps"})).toBeTruthy();
});

it("renders DENSE_RANK without skipped positions",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.087.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict DENSE_RANK for the selected order ID"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Selected order rank: 2");
  expect(screen.getByRole("region",{name:"Rank distinct order amounts without gaps"})).toBeTruthy();
});

it("renders deterministic ROW_NUMBER values for tied amounts",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.088.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict ROW_NUMBER for the selected order ID"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Selected row number: 3");
  expect(screen.getByRole("region",{name:"Number tied orders deterministically"})).toBeTruthy();
});

it("renders a running total in ID order after NULL exclusion",async()=>{
  render(<ConceptExperiment skill="sql.queries" lessonId="kinetic.sql.extension.089.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the running total at the selected row"),{target:{value:"180"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Running total: 180");
  expect(screen.getByRole("region",{name:"Trace a running total by order ID"})).toBeTruthy();
});

it("renders an ordinary view projection from current base rows",async()=>{
  render(<ConceptExperiment skill="sql.views" lessonId="kinetic.sql.extension.090.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict the number of IDs exposed by the view"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Number of active user IDs: 2");
  expect(screen.getByRole("region",{name:"Read a reusable active users view"})).toBeTruthy();
});
