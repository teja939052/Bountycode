import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
const orderedRows={key:"rows",label:"Group, ordering key and value",initial:"A:1:20,A:2:35,A:3:25",help:"Use group:key:value rows separated by commas, up to 12. Input position breaks tied ordering keys."};
export const sqlExperiments:Readonly<Record<string,TeachingCapabilityProfile>>={
  "kinetic.expansion01.sql.001.v1":{
    engine:"sqlLag",title:"Track the predecessor in each partition",predictionLabel:"Predict the inspected row's change",resultLabel:"Inspected change",
    fields:[orderedRows,{key:"inspect",label:"Inspect sorted result row",initial:"3",help:"Choose a row from 1 to the number of input rows. Predict NULL for a row without a predecessor."}],
  },
  "kinetic.expansion01.sql.002.v1":{
    engine:"sqlWindowFrame",title:"Compare ROWS with RANGE peers",predictionLabel:"Predict the inspected running total",resultLabel:"Inspected total",
    fields:[{...orderedRows,initial:"A:10:2,A:10:3,A:20:4"},{key:"mode",label:"Window frame",initial:"RANGE",help:"Enter ROWS or RANGE. ROWS orders by key and input position. RANGE orders by key."},{key:"inspect",label:"Inspect sorted result row",initial:"1",help:"Choose a result row from 1 to the number of input rows."}],
  },
  "kinetic.expansion01.sql.003.v1":{
    engine:"sqlTopN",title:"Choose people or salary levels",predictionLabel:"Predict the number of selected people",resultLabel:"Selected people",
    fields:[{key:"rows",label:"Group, name and salary",initial:"X:Ada:100,X:Ben:100,X:Chen:80",help:"Use group:name:salary rows separated by commas, up to 12."},{key:"mode",label:"Ranking function",initial:"ROW_NUMBER",help:"Enter ROW_NUMBER for distinct positions or DENSE_RANK for salary levels."},{key:"n",label:"Top N",initial:"1",help:"Choose 1–12. Ranking restarts in every group."}],
  },
  "kinetic.expansion01.sql.004.v1":{
    engine:"sqlRecursiveNumbers",title:"Stop the recursive member",predictionLabel:"Predict the number of emitted rows",resultLabel:"Emitted rows",
    fields:[{key:"start",label:"Anchor value",initial:"1",help:"Choose a whole number from −32 to 32."},{key:"limit",label:"Recursive upper limit",initial:"4",help:"Each row with n < limit emits n + 1. The anchor always appears once. Choose −32 to 32."}],
  },

  "kinetic.sql.extension.046.v3":{
    engine:"sqlJoin",
    title:"Match the complete order-line key",
    predictionLabel:'Predict matched order/line keys (JSON list such as ["1:2","2:1"])',
    predictionProjection:"composite-join-keys",
    resultLabel:"Composite order-line matches",
    fields:[
      {key:"left",label:"Order ID and line number in table A",initial:"1:1,1:2,2:1",help:"Enter order-id:line-number keys separated by commas."},
      {key:"right",label:"Order ID and line number in table B",initial:"1:2,1:3,2:1",help:"Enter order-id:line-number keys separated by commas."},
      {key:"keyMode",label:"Join key",initial:"composite",help:"Match both order ID and line number. A partial order-ID match is not a complete key match."},
      {key:"mode",label:"Join type",initial:"INNER",help:"Use INNER, LEFT, RIGHT, FULL or CROSS."},
    ],
  },

  "kinetic.sql.extension.047.v3":{
    engine:"sqlJoin",
    title:"Trace one-to-many join rows",
    predictionLabel:"Predict the number of joined rows",
    predictionProjection:"join-row-count",
    resultLabel:"Joined row count",
    fields:[
      {key:"left",label:"Customer IDs in the parent table",initial:"1,2,3",help:"Enter one customer ID per parent row."},
      {key:"right",label:"Customer IDs in order rows",initial:"1,1,1,2",help:"Enter one customer ID per order row. Duplicate IDs are separate child rows."},
      {key:"mode",label:"Join type",initial:"INNER",help:"Use INNER to show one result for every matching parent/child pair."},
    ],
  },

  "kinetic.sql.extension.048.v3":{
    engine:"sqlJoin",
    title:"Place scores in half-open bands",
    predictionLabel:"Predict scores that match a band (e.g. [50, 59, 60])",
    predictionProjection:"group-keys",
    resultLabel:"Scores matched to bands",
    fields:[
      {key:"left",label:"Scores to match",initial:"49,50,59,60,75",help:"Enter scores separated by commas. A score can match more than one overlapping range."},
      {key:"right",label:"Band lower and upper bounds",initial:"50:60,60:75",help:"Enter low:high bands. Each band includes low and excludes high."},
      {key:"predicate",label:"Match condition",initial:"range",help:"Use low <= score < high for each band."},
      {key:"mode",label:"Join type",initial:"INNER",help:"Use INNER to show only scores that match a band."},
    ],
  },

  "kinetic.sql.extension.049.v3":{
    engine:"sqlJoin",
    title:"Use the customer relationship predicate",
    predictionLabel:"Predict joined row count",
    predictionProjection:"join-row-count",
    resultLabel:"Joined row count",
    fields:[
      {key:"left",label:"Customer IDs in customer table",initial:"1,2,3",help:"Enter one customer ID per customer row."},
      {key:"right",label:"Customer IDs in order table",initial:"1,1,3,4",help:"Enter the customer ID for each order. Repeated IDs are separate orders."},
      {key:"mode",label:"Join type",initial:"INNER",help:"INNER matches customer ID = order customer ID. CROSS pairs every customer with every order."},
    ],
  },

  "kinetic.sql.extension.050.v3":{
    engine:"sqlJoin",
    title:"Retain unmatched customers",
    predictionLabel:"Predict the number of customer rows retained",
    predictionProjection:"join-row-count",
    resultLabel:"Customer rows retained",
    fields:[
      {key:"left",label:"Customer IDs in the customer table",initial:"1,2,3",help:"Enter every customer ID; LEFT JOIN keeps all of these rows."},
      {key:"right",label:"Customer IDs in order rows",initial:"1,1,3",help:"Enter the customer ID for each order. Repeated IDs are distinct orders."},
      {key:"mode",label:"Join type",initial:"LEFT",help:"LEFT keeps each customer. A missing order appears as NULL on the right."},
    ],
  },

  "kinetic.sql.extension.051.v3":{
    engine:"sqlJoin",
    title:"Filter order matches while retaining customers",
    predictionLabel:"Predict the number of customer rows retained",
    predictionProjection:"join-row-count",
    resultLabel:"Customer rows retained",
    fields:[
      {key:"left",label:"Customer IDs",initial:"1,2,3,4",help:"Every customer row remains in a LEFT JOIN."},
      {key:"right",label:"Order customer, amount and status",initial:"1:80:paid,1:NULL:pending,2:20:paid,4:80:paid",help:"Enter customer:amount:status rows. Amount can be NULL."},
      {key:"onStatus",label:"Required order status in ON",initial:"paid",help:"Only orders with this status can match; customers without one remain."},
      {key:"minimumRightAmount",label:"Minimum order amount in ON",initial:"50",help:"Only orders with amount at least this value can match. NULL amount is not TRUE."},
      {key:"mode",label:"Join type",initial:"LEFT",help:"LEFT keeps customers with no qualifying order and shows NULL for the right side."},
    ],
  },

  "kinetic.sql.extension.052.v3":{
    engine:"sqlJoin",
    title:"See WHERE reject unmatched left rows",
    predictionLabel:"Predict customer rows after the WHERE filter",
    predictionProjection:"join-row-count",
    resultLabel:"Customer rows after WHERE",
    fields:[
      {key:"left",label:"Customer IDs",initial:"1,2,3,4",help:"Start with every customer in a LEFT JOIN."},
      {key:"right",label:"Order customer, amount and status",initial:"1:80:paid,1:NULL:pending,2:20:paid,4:80:paid",help:"Enter customer:amount:status rows. Amount can be NULL."},
      {key:"onStatus",label:"Required order status",initial:"paid",help:"The WHERE filter requires this status after the join."},
      {key:"minimumRightAmount",label:"Minimum order amount",initial:"50",help:"The WHERE filter requires amount at least this value. NULL is not TRUE."},
      {key:"filterPlacement",label:"Predicate placement",initial:"WHERE",help:"WHERE removes NULL-extended left rows after the join. ON preserves them."},
      {key:"mode",label:"Join type",initial:"LEFT",help:"LEFT first keeps every customer, then WHERE can remove unmatched rows."},
    ],
  },

  "kinetic.sql.extension.053.v3":{
    engine:"sqlJoin",
    title:"Find customers without orders",
    predictionLabel:"Predict customer IDs with no order (e.g. [3])",
    predictionProjection:"group-keys",
    resultLabel:"Customers without orders",
    fields:[
      {key:"left",label:"Customer IDs",initial:"1,2,3,4",help:"Every customer starts in the LEFT JOIN."},
      {key:"right",label:"Customer IDs in order rows",initial:"1,1,2,4",help:"Enter the non-null customer key from each order row."},
      {key:"mode",label:"Join type",initial:"LEFT",help:"LEFT JOIN creates a NULL right key for customers with no matching order."},
      {key:"filterPlacement",label:"Filter placement",initial:"WHERE",help:"Apply the anti-join condition after the LEFT JOIN."},
      {key:"whereRightIsNull",label:"Keep unmatched rows",initial:"true",help:"WHERE right-key IS NULL keeps only rows with no order match."},
    ],
  },

  "kinetic.sql.extension.054.v3":{
    engine:"sqlJoin",
    title:"Match employees with their managers",
    predictionLabel:"Predict employee IDs that have a manager (e.g. [2, 3])",
    predictionProjection:"self-join-reporting-ids",
    resultLabel:"Employees with a manager",
    fields:[
      {key:"employees",label:"Employee ID, manager ID and name",initial:"1:NULL:Asha,2:1:Ben,3:1:Chen,4:NULL:Dev",help:"Enter employee-id:manager-id-or-NULL:name rows. Manager IDs refer to employee IDs in this same table."},
      {key:"mode",label:"Join type",initial:"LEFT",help:"LEFT keeps employees whose manager ID is NULL or does not match an employee."},
    ],
  },

  "kinetic.sql.extension.055.v3":{
    engine:"sqlJoin",
    title:"Build the color and size catalog",
    predictionLabel:"Predict the number of color/size pairs",
    predictionProjection:"join-row-count",
    resultLabel:"Catalog combinations",
    fields:[
      {key:"left",label:"Colors",initial:"red,blue,green",help:"Three colors, one per input row."},
      {key:"right",label:"Sizes",initial:"S,M,L,XL",help:"Four sizes, one per input row."},
      {key:"mode",label:"Join type",initial:"CROSS",help:"CROSS pairs every color with every size."},
    ],
  },

  "kinetic.sql.extension.090.v3":{
    engine:"sqlActiveUsersView",
    title:"Read a reusable active users view",
    predictionLabel:"Predict the number of IDs exposed by the view",
    resultLabel:"Number of active user IDs",
    fields:[
      {key:"rows",label:"User ID:active rows",initial:"1:1,2:0,3:NULL,4:1",help:"Edit base rows using 1, 0 or NULL for active. The normal view filters active = 1 and exposes only ID."},
    ],
  },
  "kinetic.sql.extension.089.v3":{
    engine:"sqlWindowFrame",
    title:"Trace a running total by order ID",
    predictionLabel:"Predict the running total at the selected row",
    resultLabel:"Running total",
    fields:[
      {key:"rows",label:"Group:order ID:amount rows",initial:"A:10:80,A:12:20,A:13:80",help:"The WHERE clause excludes order 11 because its amount is NULL. The remaining rows share one window and are ordered by ID."},
      {key:"mode",label:"Window frame",initial:"ROWS",help:"ROWS from unbounded preceding through the current row includes every earlier row and the current row."},
      {key:"inspect",label:"Inspect sorted result row",initial:"3",help:"Choose the position in ID order. The source fixture has running totals 80, 100 and 180."},
    ],
  },
  "kinetic.sql.extension.088.v3":{
    engine:"sqlRankPeers",
    title:"Number tied orders deterministically",
    predictionLabel:"Predict ROW_NUMBER for the selected order ID",
    predictionProjection:"rank-peer-position",
    resultLabel:"Selected row number",
    fields:[
      {key:"rows",label:"Order ID:amount rows",initial:"10:80,11:NULL,12:20,13:80",help:"NULL amounts are excluded. Rows order by amount ascending, then ID to break ties."},
      {key:"inspectId",label:"Order ID to inspect",initial:"13",help:"The output list is shown by ID after row numbers are assigned."},
      {key:"mode",label:"Ranking function",initial:"ROW_NUMBER",help:"ROW_NUMBER gives each row a distinct position; the order ID makes equal-amount ties deterministic."},
    ],
  },
  "kinetic.sql.extension.087.v3":{
    engine:"sqlRankPeers",
    title:"Rank distinct order amounts without gaps",
    predictionLabel:"Predict DENSE_RANK for the selected order ID",
    predictionProjection:"rank-peer-position",
    resultLabel:"Selected order rank",
    fields:[
      {key:"rows",label:"Order ID:amount rows",initial:"10:80,11:NULL,12:20,13:80",help:"DENSE_RANK orders non-NULL amounts descending; equal amounts share rank and each new amount advances it by one."},
      {key:"inspectId",label:"Order ID to inspect",initial:"12",help:"Output rows are displayed by ID after ranks are calculated by amount."},
      {key:"mode",label:"Ranking rule",initial:"DENSE_RANK",help:"Compare DENSE_RANK, which has no gaps, with RANK, which skips positions after ties."},
    ],
  },
  "kinetic.sql.extension.086.v3":{
    engine:"sqlRankPeers",
    title:"Rank tied order amounts with gaps",
    predictionLabel:"Predict RANK for the selected order ID",
    predictionProjection:"rank-peer-position",
    resultLabel:"Selected order rank",
    fields:[
      {key:"rows",label:"Order ID:amount rows",initial:"10:80,11:NULL,12:20,13:80",help:"RANK orders non-NULL amounts descending; equal amounts share rank and later ranks skip occupied positions."},
      {key:"inspectId",label:"Order ID to inspect",initial:"12",help:"Output rows are displayed by ID after ranks are calculated by amount."},
    ],
  },
  "kinetic.sql.extension.085.v3":{
    engine:"sqlSargableRange",
    title:"Compare direct and wrapped timestamp filters",
    predictionLabel:"Predict the predicate shape",
    predictionProjection:"sargable-range-shape",
    resultLabel:"Timestamp filter shape",
    fields:[
      {key:"column",label:"Indexed timestamp column",initial:"created_at",help:"Enter the simple name of the timestamp column. This model compares predicate shape and does not run a database query."},
      {key:"shape",label:"Predicate shape",initial:"DIRECT RANGE",help:"Compare ts >= start AND ts < end with DATE(ts) = day where the time-zone/day boundaries are equivalent. Actual index use depends on the optimizer."},
    ],
  },

  "kinetic.sql.extension.084.v3":{
    engine:"sqlExplainSemantics",
    title:"Inspect a database execution plan",
    predictionLabel:"Predict EXPLAIN behavior",
    predictionProjection:"explain-mode",
    resultLabel:"Plan inspection mode",
    fields:[
      {key:"command",label:"Plan inspection command",initial:"EXPLAIN",help:"EXPLAIN requests a plan; EXPLAIN ANALYZE executes the statement in supporting DBMSs. Actual plan details require a live DBMS and differ by dialect."},
    ],
  },

  "kinetic.sql.extension.083.v3":{
    engine:"sqlIndexMaintenance",
    title:"Trace index storage and write work",
    predictionLabel:"Predict secondary indexes maintained",
    predictionProjection:"index-maintenance-count",
    resultLabel:"Indexes maintained by this mutation",
    fields:[
      {key:"indexCount",label:"Secondary index count",initial:"3",help:"This counts structures, not bytes or query cost."},
      {key:"operation",label:"Mutation scenario",initial:"INSERT",help:"INSERT/DELETE maintain all indexes; this example UPDATE changes one indexed column or a non-indexed column."},
    ],
  },

  "kinetic.sql.extension.082.v3":{
    engine:"sqlIndexPrefix",
    title:"Trace a composite B-tree prefix",
    predictionLabel:"Predict the usable leading key prefix length",
    predictionProjection:"index-prefix-length",
    resultLabel:"Structurally constrained key positions",
    fields:[
      {key:"keys",label:"Composite index key order",initial:"tenant_id,created_at",help:"List index columns from left to right; the leading key determines which following prefix positions can participate."},
      {key:"predicate",label:"Predicate shape",initial:"leading-and-next-range",help:"Compare leading equality plus next-key range, leading equality alone, or a predicate on only the second key."},
    ],
  },

  "kinetic.sql.extension.081.v3":{
    engine:"sqlTransactionDecision",
    title:"Keep related writes atomic",
    predictionLabel:"Predict the transaction decision",
    predictionProjection:"transaction-decision",
    resultLabel:"Transaction decision",
    fields:[
      {key:"accounts",label:"Account:balance rows",initial:"A:100,B:50",help:"Use comma-separated account:balance pairs. Every named account must be unique and balances must be whole numbers."},
      {key:"from",label:"Debit account",initial:"A",help:"Choose the account whose balance is reduced by the transfer."},
      {key:"to",label:"Credit account",initial:"B",help:"Choose the account receiving the transferred amount."},
      {key:"amount",label:"Transfer amount",initial:"20",help:"Enter a positive whole-number amount that the debit account can cover."},
      {key:"decision",label:"Successful transaction decision",initial:"COMMIT",help:"Both debit and credit belong to one transaction."},
      {key:"failAfterDebit",label:"Simulate credit write failure",initial:"false",help:"When true, the staged debit is rolled back so there is no partial committed transfer."},
    ],
  },

  "kinetic.sql.extension.080.v3":{
    engine:"sqlSavepoint",
    title:"Undo only work after a savepoint",
    predictionLabel:"Predict the savepoint outcome",
    predictionProjection:"savepoint-result",
    resultLabel:"Savepoint outcome",
    fields:[
      {key:"accounts",label:"Account:balance rows",initial:"A:100,B:50,C:20",help:"Use comma-separated account:balance pairs. Every named account must be unique and balances must be whole numbers."},
      {key:"firstFrom",label:"Earlier debit account",initial:"A",help:"Choose the debit account for the transfer completed before the savepoint."},
      {key:"firstTo",label:"Earlier credit account",initial:"B",help:"Choose the account that receives the earlier transfer."},
      {key:"firstAmount",label:"Earlier transfer amount",initial:"10",help:"Enter the positive whole-number amount for the earlier transfer."},
      {key:"optionalFrom",label:"Later debit account",initial:"B",help:"Choose the debit account for the later transfer that will be undone."},
      {key:"optionalTo",label:"Later credit account",initial:"C",help:"Choose the destination account for the later transfer."},
      {key:"optionalAmount",label:"Later transfer amount",initial:"15",help:"Enter the positive whole-number amount for the optional later transfer."},
    ],
  },

  "kinetic.sql.extension.079.v3":{
    engine:"sqlTransactionDecision",
    title:"Roll back an unsuccessful transfer",
    predictionLabel:"Predict the transaction decision",
    predictionProjection:"transaction-decision",
    resultLabel:"Transaction decision",
    fields:[
      {key:"accounts",label:"Account:balance rows",initial:"A:100,B:50",help:"Use comma-separated account:balance pairs. Every named account must be unique and balances must be whole numbers."},
      {key:"from",label:"Debit account",initial:"A",help:"Choose the account whose balance is reduced by the transfer."},
      {key:"to",label:"Credit account",initial:"B",help:"Choose the account receiving the transferred amount."},
      {key:"amount",label:"Transfer amount",initial:"20",help:"Enter a positive whole-number amount that the debit account can cover."},
      {key:"decision",label:"Transaction decision",initial:"ROLLBACK",help:"ROLLBACK discards the staged debit and credit; the opening balances remain in this teaching-state model."},
    ],
  },

  "kinetic.sql.extension.078.v3":{
    engine:"sqlTransactionDecision",
    title:"Commit a completed transfer",
    predictionLabel:"Predict the transaction decision",
    predictionProjection:"transaction-decision",
    resultLabel:"Transaction decision",
    fields:[
      {key:"accounts",label:"Account:balance rows",initial:"A:100,B:50",help:"Use comma-separated account:balance pairs. Every named account must be unique and balances must be whole numbers."},
      {key:"from",label:"Debit account",initial:"A",help:"Choose the account whose balance is reduced by the transfer."},
      {key:"to",label:"Credit account",initial:"B",help:"Choose the account receiving the transferred amount."},
      {key:"amount",label:"Transfer amount",initial:"20",help:"Enter a positive whole-number amount that the debit account can cover."},
      {key:"decision",label:"Transaction decision",initial:"COMMIT",help:"COMMIT finalizes the successful debit and credit in this teaching-state model."},
    ],
  },

  "kinetic.sql.extension.077.v3":{
    engine:"sqlCreateTable",
    title:"Define an empty relation",
    predictionLabel:"Predict rows immediately after CREATE TABLE",
    predictionProjection:"created-table-row-count",
    resultLabel:"Rows in the new table",
    fields:[
      {key:"tableName",label:"Table name",initial:"items",help:"Use a simple SQL identifier for the relation being defined."},
      {key:"columns",label:"Column:type:constraint declarations",initial:"id:INTEGER:PRIMARY KEY,name:VARCHAR(50):NOT NULL",help:"Declare each column's type and constraint. CREATE TABLE defines schema but inserts no rows."},
    ],
  },

  "kinetic.sql.extension.076.v3":{
    engine:"sqlDelete",
    title:"Delete rows selected by WHERE",
    predictionLabel:"Predict rows removed by DELETE",
    predictionProjection:"deleted-row-count",
    resultLabel:"Rows removed",
    fields:[
      {key:"rows",label:"Current ID:value rows",initial:"1:expired,2:active,3:cancelled",help:"Use comma-separated ID:value rows; DELETE removes rows selected by the WHERE input."},
      {key:"whereId",label:"WHERE ID (or ALL for no WHERE)",initial:"1",help:"A numeric ID targets matching rows; ALL represents a DELETE with no WHERE and removes every row."},
    ],
  },

  "kinetic.sql.extension.075.v3":{
    engine:"sqlUpdate",
    title:"Update rows selected by WHERE",
    predictionLabel:"Predict rows changed by UPDATE",
    predictionProjection:"updated-row-count",
    resultLabel:"Rows changed",
    fields:[
      {key:"rows",label:"Current ID:price rows",initial:"1:10,2:15,3:20",help:"Use comma-separated ID:price rows; UPDATE changes only rows selected by the WHERE input."},
      {key:"whereId",label:"WHERE ID (or ALL for no WHERE)",initial:"1",help:"A numeric ID targets matching rows; ALL represents an UPDATE with no WHERE and targets every row."},
      {key:"newPrice",label:"New price",initial:"25",help:"Enter the replacement price assigned to rows selected by WHERE."},
    ],
  },

  "kinetic.sql.extension.074.v3":{
    engine:"sqlInsertExplicit",
    title:"Map INSERT values to explicit columns",
    predictionLabel:"Predict inserted row count",
    predictionProjection:"insert-row-count",
    resultLabel:"Rows inserted by the teaching model",
    fields:[
      {key:"schemaColumns",label:"Table column order",initial:"id,name,price",help:"Change table order to see that the explicit INSERT column list still controls value mapping."},
      {key:"columns",label:"Explicit INSERT columns",initial:"name,id,price",help:"The VALUES list follows this named column list, not the table's physical column order."},
      {key:"values",label:"VALUES in explicit column order",initial:"Pen,1,4",help:"Provide one value per explicit INSERT column, in the same order as that column list."},
    ],
  },

  "kinetic.sql.extension.073.v3":{
    engine:"sqlCheckConstraint",
    title:"Check the price domain",
    predictionLabel:"Predict accepted rows under CHECK",
    predictionProjection:"check-accepted-count",
    resultLabel:"Accepted CHECK rows",
    fields:[
      {key:"rows",label:"Row ID:price values",initial:"a:-1,b:0,c:5,d:NULL",help:"CHECK(price >= 0) rejects negative prices. A NULL comparison is UNKNOWN."},
      {key:"mode",label:"Constraint",initial:"CHECK",help:"CHECK accepts UNKNOWN; add NOT NULL to reject NULL prices."},
    ],
  },

  "kinetic.sql.extension.072.v3":{
    engine:"sqlUniqueConstraint",
    title:"Enforce alternate key uniqueness",
    predictionLabel:"Predict accepted rows under UNIQUE",
    predictionProjection:"unique-accepted-count",
    resultLabel:"Accepted UNIQUE rows",
    fields:[
      {key:"rows",label:"Row ID:unique value attempts",initial:"a:a@x,b:b@x,c:a@x,d:NULL,e:NULL",help:"Duplicate non-NULL values are rejected. Choose a NULL policy because implementations differ."},
      {key:"nullPolicy",label:"NULL uniqueness policy",initial:"NULLS DISTINCT",help:"NULLS DISTINCT permits multiple NULLs; NULLS NOT DISTINCT treats NULLs as duplicates. This is a semantics comparison, not a dialect execution claim."},
    ],
  },

  "kinetic.sql.extension.071.v3":{
    engine:"sqlForeignKey",
    title:"Validate child references",
    predictionLabel:"Predict accepted child rows",
    predictionProjection:"foreign-key-accepted-count",
    resultLabel:"Accepted child rows",
    fields:[
      {key:"parents",label:"Existing parent primary keys",initial:"1,2,3",help:"Referenced parent keys are unique and non-NULL."},
      {key:"children",label:"Child ID:parent key rows",initial:"a:1,b:NULL,c:4,d:2",help:"A NULL foreign key requires no parent match; every non-NULL key must exist in the parent set."},
    ],
  },

  "kinetic.sql.extension.070.v3":{
    engine:"sqlPrimaryKey",
    title:"Enforce primary key identity",
    predictionLabel:"Predict accepted rows under the primary key",
    predictionProjection:"primary-key-accepted-count",
    resultLabel:"Accepted primary-key rows",
    fields:[
      {key:"rows",label:"Key:value insert attempts",initial:"1:orderA,2:orderB,2:duplicate,NULL:missing,3:orderC",help:"Each row is a separate insert attempt. Primary keys must be non-NULL and unique."},
    ],
  },

  "kinetic.sql.extension.069.v3":{
    engine:"sqlSetUnion",
    title:"Keep rows found only on the left",
    predictionLabel:"Predict the number of EXCEPT rows",
    predictionProjection:"union-row-count",
    resultLabel:"Distinct left-only rows",
    fields:[
      {key:"left",label:"First query values",initial:"1,2,2,NULL,4",help:"Enter comma-separated compatible result values. EXCEPT keeps distinct left values absent from the right input; NULL is treated as a result value in this model."},
      {key:"right",label:"Second query values",initial:"2,3,NULL",help:"Enter comma-separated compatible result values. EXCEPT keeps distinct left values absent from the right input; NULL is treated as a result value in this model."},
      {key:"mode",label:"Set operation",initial:"EXCEPT",help:"EXCEPT removes every distinct left value present on the right and removes duplicates from the output."},
    ],
  },

  "kinetic.sql.extension.068.v3":{
    engine:"sqlSetUnion",
    title:"Find shared distinct result rows",
    predictionLabel:"Predict the number of distinct shared rows",
    predictionProjection:"union-row-count",
    resultLabel:"Shared INTERSECT rows",
    fields:[
      {key:"left",label:"First query values",initial:"1,2,2,NULL",help:"Enter comma-separated compatible result values. INTERSECT returns distinct values present in both inputs; NULL is treated as a result value in this model."},
      {key:"right",label:"Second query values",initial:"2,3,2,NULL,NULL",help:"Enter comma-separated compatible result values. INTERSECT returns distinct values present in both inputs; NULL is treated as a result value in this model."},
      {key:"mode",label:"Set operation",initial:"INTERSECT",help:"INTERSECT returns distinct values present in both compatible results. Output order is not guaranteed without ORDER BY."},
    ],
  },

  "kinetic.sql.extension.067.v3":{
    engine:"sqlSetUnion",
    title:"Append set rows and preserve duplicates",
    predictionLabel:"Predict the number of rows after UNION ALL",
    predictionProjection:"union-row-count",
    resultLabel:"Rows preserved by UNION ALL",
    fields:[
      {key:"left",label:"First query values",initial:"1,2,2",help:"Enter comma-separated compatible result values. UNION ALL keeps every input row, including duplicates; NULL is treated as a result value in this model."},
      {key:"right",label:"Second query values",initial:"2,3",help:"Enter comma-separated compatible result values. UNION ALL keeps every input row, including duplicates; NULL is treated as a result value in this model."},
      {key:"mode",label:"Set operation",initial:"UNION ALL",help:"UNION ALL appends every row, including duplicates across either input."},
    ],
  },

  "kinetic.sql.extension.066.v3":{
    engine:"sqlSetUnion",
    title:"Combine sets and remove duplicates",
    predictionLabel:"Predict the number of rows after UNION",
    predictionProjection:"union-row-count",
    resultLabel:"Distinct UNION rows",
    fields:[
      {key:"left",label:"First query values",initial:"1,2,2,4",help:"Enter comma-separated compatible result values. UNION deduplicates matching values across both inputs; NULL is treated as a result value in this model."},
      {key:"right",label:"Second query values",initial:"2,3,3,4",help:"Enter comma-separated compatible result values. UNION deduplicates matching values across both inputs; NULL is treated as a result value in this model."},
      {key:"mode",label:"Set operation",initial:"UNION",help:"UNION removes duplicate result rows; it does not promise a display order without ORDER BY."},
    ],
  },

  "kinetic.sql.extension.065.v3":{
    engine:"sqlAll",
    title:"Compare a value with ALL subquery values",
    predictionLabel:"Predict the ALL comparison (TRUE, FALSE, or UNKNOWN)",
    predictionProjection:"all-comparison-truth",
    resultLabel:"ALL comparison truth",
    fields:[
      {key:"candidate",label:"Candidate value",initial:"10",help:"The comparison is candidate > ALL (subquery values). Use an integer or NULL."},
      {key:"values",label:"Values returned by the subquery",initial:"2,5,9",help:"Use comma-separated integers and/or NULL, or leave empty to model an empty subquery."},
    ],
  },

  "kinetic.sql.extension.064.v3":{
    engine:"sqlCorrelatedMean",
    title:"Compare each employee with their department mean",
    predictionLabel:"Predict employee IDs above their own department mean",
    predictionProjection:"correlated-mean-ids",
    resultLabel:"Employees above department mean",
    fields:[
      {key:"employees",label:"Employee:department:salary rows",initial:"e1:A:100,e2:A:200,e3:B:50,e4:B:150,e5:C:NULL,e6:C:NULL",help:"Each employee is compared with AVG(salary) from that employee's department. NULL salaries are ignored by AVG; an all-NULL department produces NULL."},
    ],
  },

  "kinetic.sql.extension.063.v3":{
    engine:"sqlExists",
    title:"Find customers with no paid order",
    predictionLabel:"Predict customer IDs with no paid order",
    predictionProjection:"exists-customer-ids",
    resultLabel:"Customers with no paid order",
    fields:[
      {key:"customers",label:"Customer IDs",initial:"1,2,3,4",help:"The outer query returns each customer for whom the correlated subquery has no paid row."},
      {key:"orders",label:"Order ID:customer ID:amount:status rows",initial:"10:1:80:paid,11:1:NULL:pending,12:2:20:paid,13:4:80:paid,14:NULL:10:paid",help:"Use order-id:customer-id-or-NULL:amount-or-NULL:status. A NULL customer ID cannot equal an outer customer ID."},
      {key:"selectValue",label:"Subquery select-list expression",initial:"1",help:"NOT EXISTS checks only whether the correlated query returns rows."},
      {key:"mode",label:"Existence test",initial:"NOT EXISTS",help:"NOT EXISTS is true only when this customer has no matching paid order."},
    ],
  },

  "kinetic.sql.extension.062.v3":{
    engine:"sqlExists",
    title:"Keep customers with a paid order",
    predictionLabel:"Predict customer IDs with a paid order",
    predictionProjection:"exists-customer-ids",
    resultLabel:"Customers with a paid order",
    fields:[
      {key:"customers",label:"Customer IDs",initial:"1,2,3,4",help:"The outer query returns each qualifying customer at most once."},
      {key:"orders",label:"Order ID:customer ID:amount:status rows",initial:"10:1:80:paid,11:1:NULL:pending,12:2:20:paid,13:4:80:paid",help:"Use order-id:customer-id:amount-or-NULL:status rows. EXISTS checks qualifying row presence, not the projected value."},
      {key:"selectValue",label:"Subquery select-list expression",initial:"1",help:"Try 1, NULL, or amount. EXISTS returns the same Boolean result for the same rows."},
    ],
  },

  "kinetic.sql.extension.061.v3":{
    engine:"sqlNamedCte",
    title:"Name and read grouped totals",
    predictionLabel:"Predict rows in the named totals relation",
    predictionProjection:"cte-row-count",
    resultLabel:"Rows selected from the CTE",
    fields:[
      {key:"rows",label:"Customer:amount order rows",initial:"1:120,2:40,1:30,3:80",help:"The WITH query groups orders by customer and sums amounts into a named totals relation."},
      {key:"name",label:"CTE name",initial:"totals",help:"The outer SELECT reads this statement-scoped name."},
    ],
  },

  "kinetic.sql.extension.060.v3":{
    engine:"sqlDerivedTable",
    title:"Filter a derived department table",
    predictionLabel:"Predict groups kept by the outer query",
    predictionProjection:"derived-table-group-count",
    resultLabel:"Groups kept by the outer query",
    fields:[
      {key:"rows",label:"Department:employee rows",initial:"East:e1,East:e2,West:w1,North:n1,North:n2,North:n3",help:"The inner GROUP BY counts employees per department before the outer filter runs."},
      {key:"alias",label:"Derived table alias",initial:"d",help:"The parenthesized FROM query is named d for the outer query."},
      {key:"minCount",label:"Minimum count in outer WHERE",initial:"2",help:"Keep derived rows where d.n is at least this count."},
    ],
  },

  "kinetic.sql.extension.059.v3":{
    engine:"sqlInSubquery",
    title:"Trace IN subquery membership",
    predictionLabel:"Predict the IN result (TRUE, FALSE, or UNKNOWN)",
    predictionProjection:"in-subquery-truth",
    resultLabel:"IN membership truth",
    fields:[
      {key:"candidate",label:"Candidate department ID",initial:"7",help:"Use an integer or NULL."},
      {key:"values",label:"IDs returned by the subquery",initial:"2,7,NULL",help:"Use comma-separated integer IDs, NULL, or no values. A nonmatch with a NULL result is UNKNOWN, so WHERE does not keep it."},
    ],
  },

  "kinetic.sql.extension.058.v3":{
    engine:"sqlScalarSubquery",
    title:"Check scalar subquery cardinality",
    predictionLabel:"Predict the scalar result (number, NULL, or ERROR)",
    predictionProjection:"scalar-subquery-result",
    resultLabel:"Scalar subquery result",
    fields:[
      {key:"values",label:"One-column subquery result rows",initial:"42",help:"Use zero, one, or multiple comma-separated values to inspect scalar cardinality. An ungrouped AVG still returns one row, whose value is NULL when its input is empty."},
    ],
  },

  "kinetic.sql.extension.057.v3":{
    engine:"sqlJoin",
    title:"Keep every customer",
    predictionLabel:"Predict rows after keeping all customers",
    predictionProjection:"join-row-count",
    resultLabel:"Right-preserved order/customer rows",
    fields:[
      {key:"left",label:"Order customer IDs",initial:"1,1,3",help:"Two orders match customer 1, one matches customer 3; order 5 has no customer in this input."},
      {key:"right",label:"Customer IDs",initial:"1,2,3,4",help:"RIGHT preserves all four customer rows; customers 2 and 4 receive NULL on the order side."},
      {key:"mode",label:"Join type",initial:"RIGHT",help:"Every right-side customer remains, with NULL on the left when no order matches. Without ORDER BY, SQL does not guarantee row order."},
    ],
  },

  "kinetic.sql.extension.056.v3":{
    engine:"sqlJoin",
    title:"Reconcile both catalogs",
    predictionLabel:"Predict rows in the full reconciliation",
    predictionProjection:"join-row-count",
    resultLabel:"Reconciliation rows",
    fields:[
      {key:"left",label:"Inventory item IDs",initial:"A,B,C",help:"Every item appears in the FULL OUTER result."},
      {key:"right",label:"Shipment item IDs",initial:"B,C,D",help:"Matched item IDs appear once; unmatched shipment IDs remain too."},
      {key:"mode",label:"Join type",initial:"FULL",help:"FULL preserves matched rows and unmatched rows from both sides; the missing side is NULL."},
    ],
  },
};
export function sqlProfile(lessonId:string){return sqlExperiments[lessonId as keyof typeof sqlExperiments]}
