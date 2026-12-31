using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;

public class Filter {


 public static int min(int a,int b){return Math.Min(a,b);}
 static int max(int a,int b){return Math.Max(a,b);}
 static double cap(double a){return Math.Max(0,Math.Min(1,a));}
 static int pix(double a){return (int)(cap(a/255)*255+.5);}
 static double sq(double a){return a*a;}
 static double K(double x){
 x=Math.Abs(x);const double a=-.58;
 return x<1?1+x*x*((a+2)*x-a-3):x<2?a*(x-1)*(x-2)*(x-2):0;}
 static double at(double[] a,int w,int h,double x,double y){
 x=Math.Max(0,Math.Min(w-1.00001,x));y=Math.Max(0,Math.Min(h-1.00001,y));
 int x0=(int)x,y0=(int)y,i=x0+w*y0;
 double dx=x-x0,dy=y-y0;
 return (a[i]*(1-dx)+a[i+1]*dx)*(1-dy)+(a[i+w]*(1-dx)+a[i+w+1]*dx)*dy;}
 static double[] blur(double[] a,int w,int h,int r){
 var b=new double[w*h];var c=new double[w*h];
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=x+y*w;for(int u=Math.Max(0,x-r);u<=Math.Min(w-1,x+r);u++)b[i]+=a[u+y*w];
 b[i]/=Math.Min(w-1,x+r)-Math.Max(0,x-r)+1;}
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=x+y*w;for(int u=Math.Max(0,y-r);u<=Math.Min(h-1,y+r);u++)c[i]+=b[x+u*w];
 c[i]/=Math.Min(h-1,y+r)-Math.Max(0,y-r)+1;}
 return c;}
 public static Bitmap Scale(Bitmap original,int x0,int y0,int W,int H,int S,double amount){
 int w=W*S,h=H*S,n=w*h;
 var b=new Bitmap(w,h);
 double[][] a=new double[4][],s=new double[4][],z=new double[4][];
 for(int j=0;j<4;j++){a[j]=new double[W*H];s[j]=new double[n];z[j]=new double[n];}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
 Color col=original.GetPixel(x0+x,y0+y);int i=y*W+x;
 a[3][i]=col.A;double f=col.A/255.0;
 a[0][i]=col.R*f;a[1][i]=col.G*f;a[2][i]=col.B*f;}
 double[] xx=new double[n],yy=new double[n],xy=new double[n];
 for(int j=0;j<4;j++){
 var t=new double[w*H];
 for(int y=0;y<H;y++)for(int x=0;x<w;x++){
 double X=(x+.5)/S-.5;int start=(int)Math.Floor(X);
 for(int u=start-1;u<=start+2;u++)t[y*w+x]+=a[j][y*W+max(0,min(W-1,u))]*K(X-u);}
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 double Y=(y+.5)/S-.5;int start=(int)Math.Floor(Y);
 for(int u=start-1;u<=start+2;u++)s[j][y*w+x]+=t[max(0,min(H-1,u))*w+x]*K(Y-u);}
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=y*w+x;double gx=s[j][i+(x<w-1?1:0)]-s[j][i-(x>0?1:0)],gy=s[j][i+(y<h-1?w:0)]-s[j][i-(y>0?w:0)];
 xx[i]+=gx*gx;yy[i]+=gy*gy;xy[i]+=gx*gy;}}
 int radius=(int)(.48*S);
 xx=blur(blur(xx,w,h,radius),w,h,radius);yy=blur(blur(yy,w,h,radius),w,h,radius);xy=blur(blur(xy,w,h,radius),w,h,radius);
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=y*w+x;
 double angle=.5*Math.Atan2(2*xy[i],xx[i]-yy[i]),nx=Math.Cos(angle)*S,ny=Math.Sin(angle)*S;
 double coh=Math.Sqrt(sq(xx[i]-yy[i])+4*sq(xy[i]))/(xx[i]+yy[i]+2);
 double len=.27+.70*coh;
 for(int j=0;j<4;j++){
 var u=s[j];
 double v=.32*u[i]+.23*(at(u,w,h,x-ny*len*.53,y+nx*len*.53)+at(u,w,h,x+ny*len*.53,y-nx*len*.53))+.11*(at(u,w,h,x-ny*len,y+nx*len)+at(u,w,h,x+ny*len,y-nx*len));
 z[j][i]=v;}}
 var A=new double[4];var D=new double[4];var val=new double[4];
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=y*w+x;
 double angle=.5*Math.Atan2(2*xy[i],xx[i]-yy[i]),nx=Math.Cos(angle)*S,ny=Math.Sin(angle)*S;
 double coh=Math.Sqrt(sq(xx[i]-yy[i])+4*sq(xy[i]))/(xx[i]+yy[i]+2);
 double sum=0,dot=0;
 for(int j=0;j<4;j++){
 var u=z[j];double v=u[i];A[j]=at(u,w,h,x-.82*nx,y-.82*ny);double e=at(u,w,h,x+.82*nx,y+.82*ny);D[j]=e-A[j];dot+=D[j]*(v-A[j]);sum+=sq(D[j]);}
 double t=cap(dot/(sum+.1)),mag=Math.Sqrt(sum);
 double factor=(amount)*cap((mag-15)/100)*(.75+.25*coh);
 double r=.5+.5*Math.Tanh((t-.5)*6.5)/.997;
 for(int j=0;j<4;j++){
 double center=z[j][i];double lo=at(z[j],w,h,x-nx*.48,y-ny*.48),hi=at(z[j],w,h,x+nx*.48,y+ny*.48);
 val[j]=center+factor*(r-t)*D[j]+(amount*.24)*(center-.5*(lo+hi));}
 double al=cap(val[3]/255.0);double f=1/Math.Max(.005,al);
 b.SetPixel(x,y,Color.FromArgb(pix(255*al),pix(val[0]*f),pix(val[1]*f),pix(val[2]*f)));}
 return b;}
}

