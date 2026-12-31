using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;

public class Filter {
 public static string lang;
 public static bool faithful=false;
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
 var b=new double[w*h];var c=new double[w*h];double k=1.0/(2*r+1);
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=x+y*w;for(int u=Math.Max(0,x-r);u<=Math.Min(w-1,x+r);u++)b[i]+=a[u+y*w];
 b[i]/=Math.Min(w-1,x+r)-Math.Max(0,x-r)+1;}
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=x+y*w;for(int u=Math.Max(0,y-r);u<=Math.Min(h-1,y+r);u++)c[i]+=b[x+u*w];
 c[i]/=Math.Min(h-1,y+r)-Math.Max(0,y-r)+1;}
 return c;}
 public static Bitmap Scale(Bitmap original,int x0,int y0,int W,int H,int S,int kind,double amount){
 int w=W*S,h=H*S,n=w*h;
 var b=new Bitmap(w,h);
 double[][] a=new double[4][],s=new double[4][],z=new double[4][];
 for(int j=0;j<4;j++){a[j]=new double[W*H];s[j]=new double[n];z[j]=new double[n];}
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
 Color col=original.GetPixel(x0+x,y0+y);int i=y*W+x;
 a[3][i]=col.A;double f=col.A/255.0;
 a[0][i]=col.R*f;a[1][i]=col.G*f;a[2][i]=col.B*f;}
 if(kind>0&&!faithful){
 for(int pass=0;pass<2;pass++){
 double[][] cp={ (double[])a[0].Clone(),(double[])a[1].Clone(),(double[])a[2].Clone() };
 for(int y=1;y<47;y++)for(int x=1;x<47;x++){
 int i=x+y*48;
 if(a[3][i]<220)continue;
 bool face=y<23||y<26&&x>15&&x<34;
 double tol=face?(kind==2?79:41):25;
 if(kind==2&&sq(x-23.4)+sq(y-16.5)<65)tol=34;
 if(kind==1||kind==5)tol=26;
 double weight=.74;
 double[] avg={weight*cp[0][i],weight*cp[1][i],weight*cp[2][i]};
 for(int v=-3;v<=3;v++)for(int u=-3;u<=3;u++){
 if(u==0&&v==0||x+u<0||y+v<0||x+u>=48||y+v>=48)continue;
 int k=i+48*v+u;
 double d=sq(cp[0][i]-cp[0][k])+sq(cp[1][i]-cp[1][k])+sq(cp[2][i]-cp[2][k])+sq(a[3][i]-a[3][k]);
 double wf=Math.Exp(-.24*(u*u+v*v)-d/(tol*tol));
 weight+=wf;for(int j=0;j<3;j++)avg[j]+=wf*cp[j][k];}
 for(int j=0;j<3;j++)a[j][i]=avg[j]/weight;
 }}}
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
 double len=faithful?.16+.53*coh:.27+.70*coh;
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
 double factor=(faithful?.58:amount)*cap((mag-15)/100)*(.75+.25*coh);
 double r=.5+.5*Math.Tanh((t-.5)*6.5)/.997;
 for(int j=0;j<4;j++){
 double center=z[j][i];double lo=at(z[j],w,h,x-nx*.48,y-ny*.48),hi=at(z[j],w,h,x+nx*.48,y+ny*.48);
 val[j]=center+factor*(r-t)*D[j]+(faithful?.63:amount*.24)*(center-.5*(lo+hi));}
 if(!faithful&&kind==2&&x>S*9&&x<S*38&&y>=S*4&&y<S*24){
 double l=.28*val[0]+.58*val[1]+.14*val[2];
 double ampl=1+.105*cap((y/(double)S-4)*.5)*cap((24-y/(double)S)*.4);
 for(int j=0;j<3;j++)val[j]=130+(val[j]-130)*ampl;
 }
 if(!faithful&&(kind==1||kind==5)&&y>=S&&y<24*S&&x>S*12&&x<39*S){
 double l=.28*val[0]+.58*val[1]+.14*val[2]; 
 double boost=1+.22*cap((y/(double)S-1)*.52)*cap((24-y/(double)S)*.4);
 for(int j=0;j<3;j++)val[j]=val[j]+(l-146)*(boost-1);
 }
 double al=cap(val[3]/255.0);double f=1/Math.Max(.005,al);
 if(kind>0){
 double X=(x+.5)/S,Y=(y+.5)/S;
 double radial=Math.Sqrt(sq(X-24)+sq(Y-24));
 if(radial>22.55 && (Y>15||X>10||Y<3)&&al>.01)al=cap(.5+(23.93-radial)*S*.93);
 }
 b.SetPixel(x,y,Color.FromArgb(pix(255*al),pix(val[0]*f),pix(val[1]*f),pix(val[2]*f)));}
 if(!faithful&&kind>0&&amount>0)Type(b,a,S,kind);return b;}
static double[][] Rects(string lang,int k){
 string boxes="";
 if(k==1||k==5)boxes="6,14,24,34 14,21,27,34 21,29,24,34 29,37,27,34 37,43,27,34";
 if(k==3||k==6)boxes="2,12,26,35 11,19,28,35 19,24,30,33 24,32,26,35 32,40,28,35 40,45,26,35 11,20,36,45 20,28.5,38,45 28.5,37,35,45";
 if(k==2) switch(lang){
 case "en":boxes="3,12,24,34 12,17,29,32 17,23.5,25,34 23.5,28,24,34 28,36,27,34 36,45,24,34";break;
 case "fr":boxes="2,8,24,34 8,12,24,34 12,17,27,34 17,21.5,27,34 21.5,24,24,34 24,28.5,27,34 28.5,31.5,26,34 31.5,34,24,34 34,38,27,34 38,42,27,34 42,46,27,34";break;
 case "de":boxes="3,11.5,24,34 11.5,16,29,32 16,23.7,24,34 23.7,29.3,27,34 29.3,33.6,27,34 33.6,40.5,24,34 40.5,44,31,34";break;
 case "it":boxes="3,11.4,24,34 11.4,14.4,27,34 14.4,19,27,34 19,25,27,34 25,31.6,27,36 31.6,38,27,34 38,45,27,34";break;
 default:boxes="3,9.5,24,34 9.5,15.9,27,34 15.9,19.5,24,34 19.5,25.5,27,34 25.5,31.5,27,34 31.5,37,27,34 38,45,24,34";break;}
 if(k==4)switch(lang){
 case "en":boxes="3,9.5,24,34 9.5,16.5,27,34 16.5,24.5,27,34 24.5,29.5,27,34 29.5,35.6,27,34 35.6,44,24,34";break;
 case "fr":boxes="3,9.5,24,34 9.5,15.5,24,34 15.5,21,27,34 21,25.3,27,34 25.3,29.5,27,34 29.5,35.5,24,34 35.5,41,27,34 41,45,27,34";break;
 case "de":boxes="3,10.5,24,34 10.5,19.5,27,34 19.5,27,27,34 27,36.5,24,34 36.5,45,27,34";break;
 default:boxes="5,12.5,25,34 12.5,20,27,34 20,29.5,27,34 29.5,35.5,26,34 35.5,44,27,34";break;}
 var r=new System.Collections.Generic.List<double[]>();foreach(string box in boxes.Split(' ')){r.Add(Array.ConvertAll(box.Split(','),t=>double.Parse(t,System.Globalization.CultureInfo.InvariantCulture)));}
 return r.ToArray();}
 static void Type(Bitmap b,double[][] a,int S,int kind){
 int w=48*S;
 var coverage=new double[w*w];var mask=new double[w*w];
 bool pad=kind==3||kind==6;
 bool fine=lang=="fr"&&(kind==2||kind==4);
 double[] ink=kind==1?new double[]{167,78,7}:kind==5?new double[]{4,85,24}:pad?new double[]{111,52,170}:new double[]{180,22,113};
 int ch=kind==1?2:kind==5?0:1;
 foreach(double[] rect in Rects(lang,kind)){
 double L=rect[0],R=rect[1],T=rect[2],B=rect[3];
 double mid=(L+R)/2;
 int left=(int)Math.Round(L),right=(int)Math.Round(R);
 var m=new double[48*48]; 
 for(int y=(int)T;y<B;y++)for(int x=left;x<right;x++){
 int j=y*48+x;
 double white=pad?.66*a[1][j]+.34*a[0][j]:a[ch][j];
 double bg=kind==1?8:kind==5?4:pad?61:31;
 double q=cap((white-bg)/(249-bg));
 if(q<.18)q=0;
 if(pad&&x>=29&&x<=32&&y<=27)q=0;
 if(kind==4&&y<27&&x>=12&&x<40){
 if(lang=="de"&&x>31||lang=="fr"&&!(x>=29&&x<33)||lang=="en"&&x<35)q=0;}
 if(kind==2&&lang=="de"&&x>=39&&y<27)q=0;
 if(kind==2&&lang=="it"&&x>=11&&x<=14&&y<=29)q=0;
 if(kind==2&&lang=="fr"&&x>=8&&x<12&&y>=26.5)q=cap(q*1.1);
 if(kind==2&&lang=="fr"&&x>=8&&x<12&&y==26)q=0;
 if(kind==2&&lang=="fr"){
 if(x==5&&y==27||x==10&&y==29||x==5&&y>30||x==19&&y==29||x==35&&y==29)q=cap(q*2.35-1.42);
 if(x==11&&y==31)q=cap(q*.41);
 if((x==14||x==15)&&y>=27&&y<29)q=cap(q*3.5-2.64);
 if(x==26&&y==30||x==40&&y==29)q=cap(q*2.15-1.4);
 }
 if(kind==2&&lang=="es"&&(y==27&&x>=6&&x<9||x==12&&y>=29&&y<=31))q=cap(q*2.2-1.37);
 if(kind==4&&lang=="fr"&&(x==18||x==38)&&(y==29||y==31))q=cap(q*3-2.31);
 if((kind==4||kind==2)&&y==29&&L!=2&&lang!="fr"&&q<.74&&x>left&&x<right-1)q=cap(q*2.85-1.63);
 if(kind==2&&lang=="it"&&x==13&&y==27)q=cap(q*1.35);
 if(kind==2&&lang=="fr"&&x==29&&y==27)q=cap(q*1.2);
 if((kind==1||kind==5)&&x==10&&y>=27&&y<=27)q=cap(q*.3);
 m[j]=q;
 }
 int xMin=max(0,(int)((L-1)*S)),xMax=min(w,(int)((R+1)*S));
 for(int y=(int)((T-1)*S);y<(int)((B+1)*S);y++)for(int x=xMin;x<xMax;x++){
 int i=y*w+x;double X=(x+.5)/S,Y=(y+.5)/S;
 double scale=1+(fine?.06:.023);
 double fx=(X-mid)*scale+mid-.5,fy=Y-.5;
 int j0=(int)Math.Floor(fy),i0=(int)Math.Floor(fx);double z=0;
 for(int u=i0-1;u<=i0+2;u++)for(int v=j0-1;v<=j0+2;v++)z+=m[v*48+u]*K(fx-u)*K(fy-v);
 double bound=cap((Math.Min(X-L,R-X)-.025)*2.6);
 if(kind==2&&lang=="en"&&L==12)bound=1;
 coverage[i]=Math.Max(coverage[i],cap(z)*bound);
 mask[i]=Math.Max(mask[i],cap(z));}}
 double[] round=blur(coverage,w,w,(int)(S*.38));
 for(int j=0;j<w*w;j++)coverage[j]=.17*coverage[j]+.83*round[j];
 var sm=blur(coverage,w,w,(int)(S*.32));
 for(int j=0;j<w*w;j++)coverage[j]=.53*sm[j]+.47*coverage[j];
 int size=(int)(S*(fine?.82:1.12));
 var rim=new double[w*w];var spread=new double[w*w];
 for(int y=S*22;y<46*S;y++)for(int x=0;x<w;x++){
 int i=y*w+x;if(coverage[i]<.23)continue;
 for(int dy=-size;dy<=size;dy++)for(int dx=-size;dx<=size;dx++){
 if(x+dx<0||x+dx>=w)continue;
 int p=i+dy*w+dx;
 rim[p]=Math.Max(rim[p],coverage[i]-.24*Math.Sqrt(dx*dx+dy*dy)/S);}}
 for(int y=S*22;y<47*S;y++)for(int x=0;x<w;x++){
 int i=y*w+x;
 if(rim[i]<.1&&mask[i]<.06)continue;
 var old=b.GetPixel(x,y);
 double soft=cap((rim[i]-.11)*4.3);
 double level=fine?.60:pad?.64:.635;
 if(kind==2&&lang=="en"&&x>11.8*S&&x<17*S)level=.45;
 if(kind==2&&lang=="fr")level=.578;
 if(kind==2&&lang=="fr"&&x>8*S&&x<12*S&&y>=26*S)level=.578;
 if(kind==2&&lang=="fr"&&x>12*S&&x<17*S)level=.57;
 if(kind==2&&lang=="fr"&&x<8*S)level=.606;
 if(kind==2&&lang=="fr"&&x>28.5*S&&x<31.5*S)level=.525;
 if(kind==2&&lang=="en"&&x>24*S&&x<28*S)level=.652;
 if(pad&&x>19*S&&x<24*S&&y<33*S)level=.477;
 if(kind==2&&lang=="it"&&x>=11.4*S&&x<14.4*S)level=.33;
 if(kind==2&&lang=="es"&&x<9.5*S)level=.661;
 if(kind==2&&lang=="de"&&x>=11*S&&x<16*S)level=.41;
 if(kind==4&&lang=="fr"&&(x>=16*S&&x<21*S||x>=36*S&&x<41*S))level=.606;
 if(kind==4&&lang=="en"&&x>=10*S&&x<16*S)level=.569;
 if(kind==2&&lang=="fr"&&x>13*S&&x<16*S&&y<29.4*S)level=.694;
 double facing=cap(.5+(coverage[i]-level)*(fine?3.2:3.6));
 double mix=cap(soft+cap(mask[i]*2.1));
 b.SetPixel(x,y,Color.FromArgb(old.A,pix(old.R*(1-mix)+mix*(ink[0]+(255-ink[0])*facing)),pix(old.G*(1-mix)+mix*(ink[1]+(255-ink[1])*facing)),pix(old.B*(1-mix)+mix*(ink[2]+(255-ink[2])*facing))));
 }
 }
 public static Bitmap icon(string lg,int id,int S,double amount){
 lang=lg;int[] xx={0,96,0,192,48,144};int[] yy={0,120,24,24,72,24};
 using(var img=new Bitmap(lg+(id==0?"008":"004")+".png"))return Scale(img,xx[id],yy[id],48,48,S,id+1,amount);}
 static void Main(){
 using(var sheet=new Bitmap(5*200,5*202))using(var g=Graphics.FromImage(sheet)){
 g.Clear(Color.FromArgb(78,84,86));for(int j=0;j<5;j++)for(int i=0;i<5;i++){if(j>0&&(i==0||i==2||i==4))continue;
 using(var b=icon(new[]{"en","fr","de","it","es"}[j],i,4,.9))g.DrawImageUnscaled(b,i*200+4,j*202+5);}
 sheet.Save("Review.png",ImageFormat.Png);}
 }
}
