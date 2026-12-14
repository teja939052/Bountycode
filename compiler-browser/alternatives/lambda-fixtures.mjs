// Isolate explicit lambdas from method references, library APIs and generic inference.
const wrap=body=>"import java.util.*; import java.util.function.*; import java.util.stream.*; public class Main { "+body+" }";
const main=body=>wrap("public static void main(String[] args){"+body+"}");
const rows=[
 ["plain-control",main("System.out.println(42);"),"42"],
 ["optional-without-lambda",main("System.out.println(Optional.of(42).orElse(-1));"),"42"],
 ["stream-without-lambda",main("System.out.println(IntStream.rangeClosed(1,6).sum());"),"21"],
 ["primitive-lambda",main("IntUnaryOperator f=x->x+1; System.out.println(f.applyAsInt(41));"),"42"],
 ["primitive-explicit-lambda",main("IntUnaryOperator f=(int x)->x+1; System.out.println(f.applyAsInt(41));"),"42"],
 ["primitive-block-lambda",main("IntUnaryOperator f=x->{return x+1;}; System.out.println(f.applyAsInt(41));"),"42"],
 ["captured-lambda",main("int y=1; IntUnaryOperator f=x->x+y; System.out.println(f.applyAsInt(41));"),"42"],
 ["generic-lambda",main("Function<Integer,Integer> f=x->x+1; System.out.println(f.apply(41));"),"42"],
 ["predicate-lambda",main("Predicate<Integer> p=x->x>10; System.out.println(p.test(42));"),"true"],
 ["custom-functional-interface",wrap("interface Op{int apply(int x);} public static void main(String[] args){Op f=x->x+1;System.out.println(f.apply(41));}"),"42"],
 ["primitive-method-reference",wrap("static int inc(int x){return x+1;} public static void main(String[] args){IntUnaryOperator f=Main::inc;System.out.println(f.applyAsInt(41));}"),"42"],
 ["anonymous-class",main("IntUnaryOperator f=new IntUnaryOperator(){public int applyAsInt(int x){return x+1;}};System.out.println(f.applyAsInt(41));"),"42"],
 ["stream-method-reference",wrap("static int inc(int x){return x+1;} public static void main(String[] args){System.out.println(IntStream.of(41).map(Main::inc).sum());}"),"42"],
 ["stream-lambda",main("System.out.println(IntStream.of(41).map(x->x+1).sum());"),"42"],
 ["optional-method-reference",wrap("static Integer inc(Integer x){return x+1;} public static void main(String[] args){System.out.println(Optional.of(41).map(Main::inc).orElse(-1));}"),"42"],
 ["optional-lambda",main("System.out.println(Optional.of(41).map(x->x+1).orElse(-1));"),"42"],
 ["stream-chain",main("System.out.println(IntStream.rangeClosed(1,6).filter(x->x%2==0).map(x->x*x).sum());"),"56"],
 ["optional-chain",main("System.out.println(Optional.of(6).map(x->x*2).filter(x->x>10).orElse(-1));"),"12"]
];
export const lambdaCases=rows.map(([name,source,expected])=>({name:"lambda:"+name,source,expected,input:""}));
