using System;
using System.Drawing;
using System.Drawing.Imaging;
class Refine{
 static int clip(int k,int a){return k<0?0:k>=a?a-1:k;}
 static int q(double a){return Math.Max(0,Math.Min(255,(int)Math.Round(a)));}
 static double cap(double a){return Math.Max(0,Math.Min(1,a));}
 static double sq(double a){return a*a;}
 static double sample(double[] c,int w,double x,double y){
 x=Math.Max(0,Math.Min(w-1.00001,x));y=Math.Max(0,Math.Min(w-1.00001,y));int l=(int)x,t=(int)y,i=l+t*w;
 double a=x-l,b=y-t;return (c[i]*(1-a)+c[i+1]*a)*(1-b)+(c[i+w]*(1-a)+c[i+w+1]*a)*b;}
 static double[] box(double[] data,int w,int r){
 var temp=new double[data.Length];var result=new double[data.Length];
 for(int i=0;i<data.Length;i++){int x=i%w,y=i/w;
 for(int j=-r;j<=r;j++)temp[i]+=data[clip(x+j,w)+y*w]/(2*r+1);}
 for(int i=0;i<data.Length;i++){int x=i%w,y=i/w;
 for(int j=-r;j<=r;j++)result[i]+=temp[x+clip(y+j,w)*w]/(2*r+1);}
 return result;}
 public static Bitmap Run(Bitmap src,int iterations){
 int w=src.Width,n=w*w;
 double[][] a=new double[][]{new double[n],new double[n],new double[n],new double[n]};
 for(int i=0;i<n;i++){
 var p=src.GetPixel(i%w,i/w);a[0][i]=p.R*p.A/255.0;a[1][i]=p.G*p.A/255.0;a[2][i]=p.B*p.A/255.0;a[3][i]=p.A;}
 for(int pass=0;pass<iterations;pass++){
 double[] xx=new double[n],yy=new double[n],xy=new double[n];
 for(int j=0;j<4;j++){
 var v=box(a[j],w,1);
 for(int i=0;i<n;i++){
 int x=i%w,y=i/w;double dx=v[clip(x+1,w)+y*w]-v[clip(x-1,w)+y*w],dy=v[x+clip(y+1,w)*w]-v[x+clip(y-1,w)*w];
 xx[i]+=dx*dx;yy[i]+=dy*dy;xy[i]+=dx*dy;}}
 int radius=pass<2?3:2;
 xx=box(box(xx,w,radius),w,radius);yy=box(box(yy,w,radius),w,radius);xy=box(box(xy,w,radius),w,radius);
 double[][] b=new double[][]{new double[n],new double[n],new double[n],new double[n]};
 var d=new double[4];var e=new double[4];var l=new double[4];
 for(int i=0;i<n;i++){
 int x=i%w,y=i/w;double angle=.5*Math.Atan2(2*xy[i],xx[i]-yy[i]),nx=Math.Cos(angle),ny=Math.Sin(angle);
 double coh=Math.Sqrt(sq(xx[i]-yy[i])+4*sq(xy[i]))/(xx[i]+yy[i]+3);
 double step=pass<2?4.4:2.6,len=pass<2?1.16+1.97*coh:1.04+1.23*coh;
 double dot=0,sum=0;
 for(int j=0;j<4;j++){
 var u=a[j];
 double v=.36*u[i]+.21*(sample(u,w,x-ny*len*.50,y+nx*len*.50)+sample(u,w,x+ny*len*.50,y-nx*len*.50))+.11*(sample(u,w,x-ny*len,y+nx*len)+sample(u,w,x+ny*len,y-nx*len));
 l[j]=sample(u,w,x-nx*step,y-ny*step);
 d[j]=sample(u,w,x+nx*step,y+ny*step)-l[j];e[j]=v;
 sum+=d[j]*d[j];dot+=(v-l[j])*d[j];}
 double t=cap(dot/(sum+.1)),mag=Math.Sqrt(sum);
 double coeff=(pass<2?.84:.6)*cap((mag-18)/66)*(.65+.35*coh);
 double target=.5+.5*Math.Tanh((t-.5)*5.5)/.99186;
 for(int j=0;j<4;j++){
 var v=e[j]+coeff*(target-t)*d[j];
 b[j][i]=Math.Max(0,Math.Min(255,v));}
 }
 a=b;
 }
 var output=new Bitmap(w,w);
 double[][] adjustment={new double[n],new double[n],new double[n]};
 for(int i=0;i<n;i++){
 double alpha=a[3][i],f=255/Math.Max(1,alpha);
 // Recover subtle local contrast without extending a color beyond the sprite.
 if(alpha>220){
 int x=i%w,y=i/w;
 double[] mu=new double[3],source=new double[3];double weight=0;
 for(int u=-8;u<=8;u+=2)for(int v=-8;v<=8;v+=2){
 int j=clip(x+u,w)+clip(y+v,w)*w;
 if(a[3][j]<236)continue;
 double distance=sq(a[0][i]-a[0][j])+sq(a[1][i]-a[1][j])+sq(a[2][i]-a[2][j]);
 double s=Math.Exp(-.019*(u*u+v*v)-distance/47000);
 weight+=s;
 for(int k=0;k<3;k++)mu[k]+=a[k][j]*s;
 }
 if(weight>0){
 for(int k=0;k<3;k++)source[k]=a[k][i]+Math.Max(-13,Math.Min(13,(a[k][i]-mu[k]/weight)*.58));
 for(int k=0;k<3;k++)adjustment[k][i]=source[k]-a[k][i];
 }
 }
 var refCol=src.GetPixel(i%w,i/w);
 double retain=.13;
 double intensity=(.25*a[0][i]+.6*a[1][i]+.15*a[2][i])*f;
 double contrast=cap((alpha-160)/95)*(intensity-134)*.044;
 for(int k=0;k<3;k++){
 var raw=k==0?refCol.R:k==1?refCol.G:refCol.B;
 adjustment[k][i]+=-a[k][i]*retain+(raw*retain+contrast)/f;
 }
 int cov=q(255*cap((alpha-7)/241));
 output.SetPixel(i%w,i/w,Color.FromArgb(cov,q((a[0][i]+adjustment[0][i])*f),q((a[1][i]+adjustment[1][i])*f),q((a[2][i]+adjustment[2][i])*f)));}
 return output;}
}

