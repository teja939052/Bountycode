// 25 feature families × 10 distinct executable source variants.
import {createHash} from "node:crypto";
const families=[
 ["arithmetic",n=>"System.out.println((long)"+n+"*2147483647L-"+n+");"],
 ["array-sort",n=>"int[] a={"+n+",-3,8,0}; Arrays.sort(a); System.out.println(Arrays.toString(a));"],
 ["binary-search",n=>"int[] a={-1,0,"+n+","+(n+10)+"}; System.out.println(Arrays.binarySearch(a,"+n+"));"],
 ["arraylist",n=>"var a=new ArrayList<Integer>(); a.add("+n+"); a.add(3); a.add(1,9); a.remove(0); System.out.println(a); System.out.println("+n+");"],
 ["linked-map",n=>"var m=new LinkedHashMap<String,Integer>(); m.put(\"b\","+n+"); m.merge(\"b\",2,Integer::sum); m.put(\"a\",3); System.out.println(m);"],
 ["tree-set",n=>"var s=new TreeSet<Integer>(List.of("+n+",0,-2,"+n+")); System.out.println(s);"],
 ["priority-queue",n=>"var q=new PriorityQueue<Integer>(Comparator.reverseOrder()); q.addAll(List.of("+n+",-2,0)); System.out.println(q.poll()+\":\"+q.poll());"],
 ["deque",n=>"var q=new ArrayDeque<Integer>(); q.addFirst("+n+"); q.addLast(7); System.out.println(q.removeLast()+\":\"+q.pop());"],
 ["string-builder",n=>"System.out.println(new StringBuilder(\"ab"+n+"\").reverse().append(\"!\").toString());"],
 ["unicode",n=>"String s=\"\\u03bb\\u6c34"+n+"\"; System.out.println(s+\":\"+s.codePointCount(0,s.length()));"],
 ["regex",n=>"var m=java.util.regex.Pattern.compile(\"[0-9]+\").matcher(\"x"+n+"y\"); System.out.println(m.find()?m.group():\"none\");"],
 ["big-integer",n=>"System.out.println(java.math.BigInteger.valueOf("+n+").pow(30));"],
 ["big-decimal",n=>"System.out.println(new java.math.BigDecimal(\""+n+".25\").divide(new java.math.BigDecimal(\"3\"),4,java.math.RoundingMode.HALF_UP));"],
 ["stream",n=>"System.out.println(java.util.stream.IntStream.rangeClosed(1,"+n+").filter(x->x%2==0).map(x->x*x).sum());"],
 ["optional",n=>"System.out.println(Optional.of("+n+").map(x->x*2).filter(x->x>10).orElse(-1));"],
 ["recursion",n=>"System.out.println(f("+n+"));", "static long f(int x){return x<2?1:x*f(x-1);}"],
 ["generic-method",n=>"System.out.println(first(List.of("+n+",7)));","static <T> T first(List<T> a){return a.get(0);}"],
 ["record",n=>"System.out.println(new Point("+n+",-2).x());","record Point(int x,int y){}"],
 ["switch-expression",n=>"int x="+n+"; System.out.println(switch(x%3){case 0->x*2;case 1->x+10;default->-x;});"],
 ["pattern-instanceof",n=>"Object x=\"value"+n+"\"; System.out.println(x instanceof String s?s.length()+\":\"+s:\"no\");"],
 ["exception-finally",n=>"try{throw new IllegalArgumentException(\"n"+n+"\");}catch(IllegalArgumentException e){System.out.println(e.getMessage());}finally{System.out.println(\"done\");}"],
 ["stdin-scanner",n=>"var s=new Scanner(System.in); System.out.println(s.nextInt()*"+n+"+\":\"+s.next());","",n=>(n+11)+" word"+n+"\n"],
 ["stdin-buffered",n=>"var r=new java.io.BufferedReader(new java.io.InputStreamReader(System.in)); System.out.println(r.readLine()+\":\"+"+n+"+\":\"+(r.readLine()==null));","",n=>"line "+n+"\n"],
 ["bit-operations",n=>"int x="+n+"*1234567; System.out.println(Integer.rotateLeft(x,3)+\":\"+Integer.bitCount(x));"],
 ["polymorphism",n=>"Base b=new Child("+n+"); System.out.println(b.value());","static class Base{int value(){return 0;}} static class Child extends Base{final int n;Child(int n){this.n=n;} int value(){return n*2;}}"]
];
export function javaParityFixtures(){
 return families.flatMap(([family,body,extra="",input])=>Array.from({length:10},(_,i)=>{
  const n=i+1,id=family+"-"+String(n).padStart(2,"0");
  const source="import java.util.*; public class Main { "+extra+" public static void main(String[] args) throws Exception { "+body(n)+" } }";
  const stdin=input?.(n)??"";
  const sha256=createHash("sha256").update(JSON.stringify([id,source,stdin])).digest("hex");
  return {id,family,source,stdin,sha256};
 }));
}
export function validateOracle(oracle){
 const fixtures=javaParityFixtures();
 if(oracle?.schema!==1||oracle.complete!==true||!/^((openjdk|java) 21)([.\s]|$)/.test(oracle.javaVersion)||!/^javac 21([.\s]|$)/.test(oracle.javacVersion)||!Array.isArray(oracle.evidence)||oracle.evidence.length!==fixtures.length)throw Error("Incomplete or non-Java-21 native oracle");
 const records=new Map(oracle.evidence.map(x=>[x.id,x]));
 if(records.size!==fixtures.length)throw Error("Duplicate oracle fixture");
 return fixtures.map(f=>{
   const r=records.get(f.id);
   if(!r||r.sha256!==f.sha256||typeof r.stdout!=="string"||r.stdout.length>65536)throw Error("Missing or stale native oracle for "+f.id);
   return {...f,expected:r.stdout};
 });
}
