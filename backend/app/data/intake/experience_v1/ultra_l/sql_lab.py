import sqlite3
# Editorial-only SQL examples, not production database or arbitrary SQL execution.
FIXTURE='''CREATE TABLE course(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE enrollment(student TEXT,course_id INTEGER REFERENCES course(id)); INSERT INTO course VALUES(1,'C'),(2,'SQL'),(3,'OS'); INSERT INTO enrollment VALUES('A',1),('B',1),('A',2);'''
QUERIES=[('Group filter','SELECT course_id, COUNT(*) FROM enrollment GROUP BY course_id HAVING COUNT(*) >= 2 ORDER BY course_id',[(1,2)]),('Preserve empty courses','SELECT c.id,COUNT(e.student) FROM course c LEFT JOIN enrollment e ON c.id=e.course_id GROUP BY c.id ORDER BY c.id',[(1,2),(2,1),(3,0)]),('Distinct students','SELECT DISTINCT student FROM enrollment ORDER BY student',[('A',),('B',)]),('Missing enrollment','SELECT c.id FROM course c WHERE NOT EXISTS (SELECT 1 FROM enrollment e WHERE e.course_id=c.id) ORDER BY c.id',[(3,)])]
def run():
 with sqlite3.connect(':memory:') as db:
  db.execute('PRAGMA foreign_keys=ON');db.executescript(FIXTURE)
  for name,sql,expected in QUERIES: assert db.execute(sql).fetchall()==expected,name
if __name__=='__main__':run()
