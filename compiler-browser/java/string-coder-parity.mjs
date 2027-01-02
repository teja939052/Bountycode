// Deterministic authored engineering fixture, not a bank item. Same Java
// source is executed by a native JDK 21 oracle and the existing browser JVM.
import {execFileSync} from "node:child_process";
import {mkdtempSync,rmSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";

export const STRING_CODER_FIXTURE=String.raw`import java.nio.charset.StandardCharsets;
import java.util.*;
public class Main {
    static void inspect(String s) {
        int chars=1, points=1, prefixes=1;
        for(int i=0;i<s.length();i++) {
            chars=31*chars+s.charAt(i);
            prefixes=31*prefixes+s.substring(0,i+1).hashCode();
        }
        for(int i=0;i<s.length();) {
            int cp=s.codePointAt(i);
            points=31*points+cp;
            i+=Character.charCount(cp);
        }
        System.out.println(s.length()+":"+s.codePointCount(0,s.length())+":"+chars+":"+points+":"+prefixes+":"+s.hashCode()+":"+Arrays.hashCode(s.getBytes(StandardCharsets.UTF_8)));
        for(int index:new int[]{-1,s.length(),Integer.MAX_VALUE}) {
            try { System.out.println((int)s.charAt(index)); }
            catch(IndexOutOfBoundsException ex) { System.out.println(ex.getClass().getName()); }
        }
    }
    public static void main(String[] args) {
        char[] all=new char[256];
        for(int i=0;i<all.length;i++) all[i]=(char)i;
        for(String s:new String[]{"", "ABC xyz",new String(all),new String(new char[]{'a',0x0100,0x6c34,0x00ff}),new String(new char[]{0xd83d,0xde42,'x'}),new String(new char[]{0xd800}),new String(new char[]{0xdc00}),new StringBuilder("abc").append((char)0x100).reverse().toString()}) inspect(s);
        Scanner sc=new Scanner("42 "+new String(new char[]{0x6c34,0x00e9})+" -17").useLocale(Locale.ROOT);
        System.out.println(sc.nextInt()+":"+sc.next().hashCode()+":"+sc.nextInt());
        System.out.println("ABC".equalsIgnoreCase("abc")+":"+new String(new char[]{0x0100}).matches("\\p{L}"));
    }
}`;
export function nativeStringCoderOracle(){
 const dir=mkdtempSync(join(tmpdir(),"bountyforge-string-parity-"));
 try{
  const major=execFileSync("javac",["-version"],{encoding:"utf8"}).trim();
  if(!/^javac 21(?:\.|$)/.test(major))throw Error("String coder oracle requires native JDK 21");
  writeFileSync(join(dir,"Main.java"),STRING_CODER_FIXTURE);
  execFileSync("javac",["--release","21","-encoding","UTF-8","-d",dir,join(dir,"Main.java")],{timeout:30000});
  const stdout=execFileSync("java",["-cp",dir,"Main"],{encoding:"utf8",timeout:30000,maxBuffer:65536});
  return {major,stdout:stdout.replace(/\r\n/g,"\n")};
 }finally{rmSync(dir,{recursive:true,force:true});}
}
