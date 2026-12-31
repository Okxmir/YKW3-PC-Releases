using System;
using System.Drawing;
internal static class Focus {
 // A bounded inverse filter for the 4x atlas -> internal canvas -> display path.
 // Keep coverage untouched. Only sample full-opacity neighbours and use a
 // single interpolation factor across RGB so colour channels stay registered.
 public static void Apply(Bitmap output){
    int w=output.Width;
    var c=new Color[w*w];
    for(int i=0;i<c.Length;i++)c[i]=output.GetPixel(i%w,i/w);
    for(int y=2;y<w-2;y++)for(int x=2;x<w-2;x++){
       int i=x+y*w;
       if(c[i].A<248)continue;
       double rr=0,gg=0,bb=0,weight=0;
       int r0=255,g0=255,b0=255,r1=0,g1=0,b1=0;
       for(int u=-2;u<=2;u++)for(int v=-2;v<=2;v++){
          var s=c[i+u*w+v];
          if(s.A<248)continue;
          double k=(u==0?6:Math.Abs(u)==1?4:1)*(v==0?6:Math.Abs(v)==1?4:1);
          rr+=k*s.R;gg+=k*s.G;bb+=k*s.B;weight+=k;
          r0=Math.Min(r0,s.R);g0=Math.Min(g0,s.G);b0=Math.Min(b0,s.B);
          r1=Math.Max(r1,s.R);g1=Math.Max(g1,s.G);b1=Math.Max(b1,s.B);
       }
       if(weight<168)continue;
       double gain=1.42*Math.Min(1,Math.Max(0,(Math.Max(r1-r0,Math.Max(g1-g0,b1-b0))-8)/54.0));
       if(gain==0)continue;
       rr=c[i].R-rr/weight;gg=c[i].G-gg/weight;bb=c[i].B-bb/weight;
       gain=Math.Min(gain,21/Math.Max(1,Math.Max(Math.Abs(rr),Math.Max(Math.Abs(gg),Math.Abs(bb)))));
       output.SetPixel(x,y,Color.FromArgb(c[i].A,
         Math.Max(r0,Math.Min(r1,(int)Math.Round(c[i].R+gain*rr))),
         Math.Max(g0,Math.Min(g1,(int)Math.Round(c[i].G+gain*gg))),
         Math.Max(b0,Math.Min(b1,(int)Math.Round(c[i].B+gain*bb)))));
    }
 }
}

