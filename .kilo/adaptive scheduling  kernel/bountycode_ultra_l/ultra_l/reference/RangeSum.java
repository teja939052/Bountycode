import java.util.Scanner;
class RangeSum {public static void main(String[] args){Scanner s=new Scanner(System.in);int n=s.nextInt(),q=s.nextInt();long[] p=new long[n+1];for(int i=0;i<n;i++)p[i+1]=p[i]+s.nextLong();while(q-->0){int l=s.nextInt(),r=s.nextInt();System.out.println(p[r]-p[l]);}}}
