// Focused public fixtures for WASM ordinary-dispatch optimization. The fixed
// 250-case Java 21 oracle remains unmodified. Check these exact sources with
// the pinned native Java and through the same packaged browser smoke harness.
import {spawnSync} from "node:child_process";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";

export const dispatchFixtures=[
 {label:"dispatch:monitor and unwind",expected:"3:7:true:false:true:false\n",source:`
public class Main {
  static final class Counter {
    int n;
    synchronized int bump(int amount) {
      if (!Thread.holdsLock(this)) throw new AssertionError("no monitor");
      return nested(amount);
    }
    synchronized int nested(int amount) { return n += amount; }
    synchronized void fail() { throw new IllegalStateException("expected"); }
  }
  static synchronized boolean staticLock() { return Thread.holdsLock(Main.class); }
  public static void main(String[] args) {
    Counter c=new Counter();
    int first=c.bump(3);
    try { c.fail(); } catch (IllegalStateException e) {
      if (!e.getMessage().equals("expected")) throw e;
    }
    boolean released=!Thread.holdsLock(c);
    int second=c.bump(4);
    boolean outside=Thread.holdsLock(c);
    boolean classHeld=staticLock();
    boolean classOutside=Thread.holdsLock(Main.class);
    System.out.println(first+":"+second+":"+released+":"+outside+":"+classHeld+":"+classOutside);
  }
}`},
 {label:"dispatch:stack arguments and exceptions",expected:"9007199254741004:65535:233:55357:56835:true:true:true\n",source:`
public class Main {
  interface Calc { long mix(Object o, long l, double d, int i); }
  static class Base implements Calc {
    public long mix(Object o, long l, double d, int i) {
      return l + (long)d + i + ((String)o).length();
    }
  }
  static int read(char[] values, int index) { return values[index]; }
  static long pass(Calc c,Object o,long l,double d,int i) { return c.mix(o,l,d,i); }
  public static void main(String[] args) {
    Calc c=new Base();
    String s="é\uD83D\uDE03";
    long val=pass(c,s,9007199254740992L,5.5,4);
    boolean bounds=false, nullReceiver=false, blockReleased=false;
    try { s.charAt(-1); } catch(StringIndexOutOfBoundsException e) { bounds=true; }
    try { String z=null; z.charAt(0); } catch(NullPointerException e) { nullReceiver=true; }
    Object lock=new Object();
    try { synchronized(lock) { throw new IllegalStateException(); } }
    catch(IllegalStateException e) { blockReleased=!Thread.holdsLock(lock); }
    System.out.println(val+":"+read(new char[]{65535},0)+":"+(int)s.charAt(0)+":"+
      (int)s.charAt(1)+":"+(int)s.charAt(2)+":"+bounds+":"+nullReceiver+":"+blockReleased);
  }
}`}
];
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const java=process.env.BOUNTYFORGE_JAVA21||"java";
 const version=spawnSync(java,["-version"],{encoding:"utf8",timeout:10000});
 assert.equal(version.status,0);assert.match(version.stderr,/version "21\./);
 for(const fixture of dispatchFixtures){
   const dir=mkdtempSync(join(tmpdir(),"bf-dispatch-fixture-"));
   try{
     const file=join(dir,"Main.java");writeFileSync(file,fixture.source);
     const r=spawnSync(java,[file],{encoding:"utf8",timeout:20000,maxBuffer:65536});
     assert.equal(r.status,0,r.stderr);assert.equal(r.stdout.replace(/\r\n/g,"\n"),fixture.expected,fixture.label);
     console.log("Native Java 21 PASS",fixture.label);
   }finally{rmSync(dir,{recursive:true,force:true});}
 }
}
