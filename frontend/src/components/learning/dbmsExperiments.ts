const relationFields=[
  {key:"rows",label:"Initial students",initial:"1:Anu,2:Dev",help:"Up to 8 id:name rows, separated by commas. Empty input means an empty relation."},
  {key:"action",label:"Data operation",initial:"insert",help:"Enter insert or delete. These change tuples, not the declared schema."},
  {key:"id",label:"Target student ID",initial:"3",help:"Whole number from 0 to 9999."},
  {key:"name",label:"Inserted name",initial:"Mira",help:"Used for insert only. Start with a letter; up to 40 simple text characters."},
];
export const dbmsExperiments={
  "kinetic.dbms.extension.022.v3":{"engine":"declaredKeys","title":"Distinguish redundant attributes from minimal keys","predictionLabel":"Predict candidate, superkey or neither","resultLabel":"Classification","fields":[{"key":"rows","label":"Student rows","initial":"1:anu@example.org:Anu,2:dev@example.org:Dev","help":"Use id:email:name."},{"key":"emailKey","label":"Declare email key","initial":"0"},{"key":"key","label":"Attributes to classify","initial":"id+name"}]},
  "kinetic.dbms.extension.023.v3":{"engine":"enrollmentKey","title":"Find the minimal enrollment key","predictionLabel":"Predict candidate or neither","resultLabel":"Classification","fields":[{"key":"rows","label":"Student:course rows","initial":"1:10,1:20,2:10,1:10","help":"A repeated full pair is rejected."},{"key":"key","label":"Attributes to classify","initial":"student+course","help":"Try student, course, or student+course."}]},
  "kinetic.dbms.extension.024.v3":{"engine":"keyChoice","title":"Separate primary and alternate keys","predictionLabel":"Predict primary or alternate","resultLabel":"Key role","fields":[{"key":"primary","label":"Selected primary key","initial":"id"},{"key":"selected","label":"Candidate key to inspect","initial":"email"}]},
  "kinetic.dbms.extension.025.v3":{"engine":"identityConstraint","title":"Keep a business constraint beside generated IDs","predictionLabel":"Predict accepted rows","resultLabel":"Accepted rows","fields":[{"key":"mode","label":"Primary key kind","initial":"surrogate"},{"key":"values","label":"Tax identifier attempts","initial":"T1,T2,T1","help":"Generated row IDs do not remove the tax ID uniqueness requirement."}]},
  "kinetic.dbms.extension.026.v3":{"engine":"enrollmentKey","title":"Enforce a composite business key","predictionLabel":"Predict candidate or neither","resultLabel":"Classification","fields":[{"key":"rows","label":"Student:course rows","initial":"1:10,1:20,2:10,1:10","help":"A repeated full pair is rejected."},{"key":"key","label":"Attributes to classify","initial":"student+course","help":"Try student, course, or student+course."}]},
  "kinetic.dbms.extension.027.v3":{"engine":"identityConstraint","title":"Enforce a natural book-edition identifier","predictionLabel":"Predict accepted rows","resultLabel":"Accepted rows","fields":[{"key":"mode","label":"Primary key kind","initial":"natural"},{"key":"values","label":"Illustrative ISBN identifiers","initial":"978-1,978-2,978-1","help":"Tokens illustrate equality only, without ISBN validation."}]},
  "kinetic.dbms.extension.028.v3":{"engine":"sqlForeignKey","title":"Check a customer reference","predictionLabel":"Predict accepted child rows","resultLabel":"Accepted rows","fields":[{"key":"parents","label":"Customer IDs","initial":"1,2"},{"key":"children","label":"Order ID:customer ID","initial":"10:1,11:3","help":"The reference target column is a declared unique key."}]},
  "kinetic.dbms.extension.029.v3":{"engine":"sqlForeignKey","title":"Allow a missing manager relationship","predictionLabel":"Predict accepted employee rows","resultLabel":"Accepted rows","fields":[{"key":"parents","label":"Existing employee IDs","initial":"1,2,3"},{"key":"children","label":"Employee ID:manager ID","initial":"1:NULL,2:1,3:9","help":"NULL is allowed for a nullable manager reference; a non-NULL manager must exist."}]},

  "kinetic.dbms.extension.016.v3":{"engine":"externalProjection","title":"Compare external employee views","predictionLabel":"Predict comma-separated visible column names","resultLabel":"Visible columns","fields":[{"key":"role","label":"External view","initial":"directory","help":"Try directory or payroll."},{"key":"person","label":"Employee name","initial":"Anu"},{"key":"salary","label":"Salary","initial":"50000"}]},
  "kinetic.dbms.extension.017.v3":{"engine":"storageAbstraction","title":"Compare physical storage organizations","predictionLabel":"Predict selected student name","resultLabel":"Logical result","fields":[{"key":"layout","label":"Illustrative organization","initial":"btree","help":"Choose heap or btree; no plan or timing is inferred."},{"key":"id","label":"Student ID","initial":"2"}]},
  "kinetic.dbms.extension.018.v3":{"engine":"logicalIndependence","title":"Preserve a view after a relation split","predictionLabel":"Predict name,department","resultLabel":"View row","fields":[{"key":"layout","label":"Logical representation","initial":"split","help":"Choose single or split."},{"key":"id","label":"Student ID","initial":"2"}]},
  "kinetic.dbms.extension.019.v3":{"engine":"storageAbstraction","title":"Change physical storage without changing SELECT","predictionLabel":"Predict selected student name","resultLabel":"Logical result","fields":[{"key":"layout","label":"Illustrative organization","initial":"heap","help":"Switch between heap and btree."},{"key":"id","label":"Student ID","initial":"2"}]},
  "kinetic.dbms.extension.020.v3":{"engine":"catalogStatistics","title":"Read a catalog estimate","predictionLabel":"Predict estimated matching rows","resultLabel":"Estimated matches","fields":[{"key":"rows","label":"Estimated table rows","initial":"1000"},{"key":"percent","label":"Estimated selectivity (%)","initial":"10","help":"A simplified estimate; actual qualifying rows are not observed."}]},
  "kinetic.dbms.extension.021.v3":{"engine":"conceptualEnrollment","title":"Connect students and courses through enrollment","predictionLabel":"Predict valid distinct enrollment count","resultLabel":"Enrollment rows","fields":[{"key":"students","label":"Student IDs","initial":"1,2"},{"key":"courses","label":"Course IDs","initial":"10,20"},{"key":"enrollments","label":"Student:course pairs","initial":"1:10,1:20,2:10,3:10","help":"Missing entity references and duplicate pairs are rejected."}]},

  "kinetic.dbms.002.v1":{engine:"declaredKeys",title:"Test declared keys against legal rows",predictionLabel:"Predict candidate, superkey or neither",resultLabel:"Key classification",fields:[
    {key:"rows",label:"Student rows",initial:"1:anu@example.org:Anu,2:dev@example.org:Dev",help:"Use id:email:name rows separated by commas. At most 8 rows."},
    {key:"emailKey",label:"Declare unique non-null email",initial:"1",help:"1 enforces email as a key, 0 permits duplicate emails. id is always the primary key."},
    {key:"key",label:"Attributes to classify",initial:"id+email",help:"Choose id, email, name, id+email, id+name or email+name."},
  ]},
  "kinetic.dbms.004.v1":{engine:"dependencyUpdate",title:"Locate an update anomaly, then normalize",predictionLabel:"Predict conflicting student IDs count",resultLabel:"Dependency conflicts",fields:[
    {key:"rows",label:"Enrollment rows",initial:"1:10:Anu,1:20:Anu,2:10:Dev",help:"Use student:course:name rows. Start consistent with StudentID determining StudentName."},
    {key:"row",label:"Enrollment row to edit",initial:"1",help:"One-based position in the input rows."},
    {key:"name",label:"Replacement student name",initial:"Mira",help:"Start with a letter; up to 40 simple text characters."},
    {key:"mode",label:"Storage design",initial:"repeated",help:"Choose repeated for copied names or normalized for Student and Enrollment tables."},
  ]},
  "kinetic.dbms.014.v1":{engine:"transactionVisibility",title:"Follow visibility before a rollback",predictionLabel:"Predict what T2 reads",resultLabel:"T2 observed balance",fields:[
    {key:"committed",label:"Committed balance",initial:"100",help:"Whole number from 0 to 1000."},
    {key:"pending",label:"T1 uncommitted balance",initial:"70",help:"Whole number from 0 to 1000. T1 later rolls back."},
    {key:"mode",label:"Visibility model",initial:"postgres uncommitted",help:"Choose postgres committed, postgres uncommitted or hypothetical dirty. PostgreSQL never permits the hypothetical dirty read."},
  ]},
  "kinetic.dbms.extension.014.v3":{engine:"schemaChange",title:"Separate a schema change from a data change",predictionLabel:"Predict final schema column count",resultLabel:"Schema columns",fields:[...relationFields,
    {key:"addEmail",label:"Add an email column",initial:"0",help:"0 keeps the schema. 1 applies ALTER TABLE after the data operation, adding a nullable email column."},
  ]},
  "kinetic.dbms.extension.015.v3":{engine:"relationChange",title:"Inspect the current relation after a change",predictionLabel:"Predict final tuple count",resultLabel:"Current tuples",fields:relationFields},
  "kinetic.expansion01.sql.005.v1":{engine:"atomicUpsert",title:"Resolve a unique-key conflict atomically",predictionLabel:"Predict the number of stored rows after both requests",resultLabel:"Stored rows",predictionProjection:"stored-row-count" as const,fields:[
    {key:"email1",label:"Request 1 email",initial:"student@example.org",help:"Enter an email address. The database uniqueness rule applies to this column."},
    {key:"name1",label:"Request 1 name",initial:"Anu",help:"Name inserted by request 1."},
    {key:"email2",label:"Request 2 email",initial:"student@example.org",help:"Use the same address to create a unique-key conflict, or a different address to insert a second row."},
    {key:"name2",label:"Request 2 name",initial:"Mira",help:"Name proposed by request 2. It changes the stored name only with DO UPDATE."},
    {key:"bothPrecheck",label:"Run both SELECT checks first",initial:"1",help:"1 lets both requests observe no row before either insert; this does not reserve the email."},
    {key:"firstRequest",label:"Request that reaches the unique index first",initial:"request 1",help:"Choose the ordering used by this deterministic trace. Real concurrent PostgreSQL scheduling may choose either request."},
    {key:"action",label:"ON CONFLICT action",initial:"do nothing",help:"Choose do nothing or do update. The update example changes name only; email and id remain unchanged."},
  ]},
};
export function dbmsProfile(lessonId:string){return dbmsExperiments[lessonId as keyof typeof dbmsExperiments];}
