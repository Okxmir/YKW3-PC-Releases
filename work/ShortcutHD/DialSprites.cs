// Build the non-rotating layers of the common exploration atlas.
// Units are 4x game texels. The bezel and rotating needle are separate layers.
using System;
using System.IO;
using System.IO.Compression;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Globalization;
using System.Text;
class DialSprites {
    const int S=6,N=512;
    Graphics g;
    static Color C(string code){return ColorTranslator.FromHtml("#"+code);}
    static Brush Fade(string a,string b,float t,float y){
        return new LinearGradientBrush(new PointF(0,t),new PointF(0,y),C(a),C(b));
    }
    static Pen Line(string c,float w){
        var p=new Pen(C(c),w);p.LineJoin=LineJoin.Round;p.StartCap=p.EndCap=LineCap.Round;return p;
    }
    void Disc(float x,float y,float r,string a,string b=null){
        using(Brush f=b==null?(Brush)new SolidBrush(C(a)):Fade(a,b,y-r-.2f,y+r+.2f))g.FillEllipse(f,x-r,y-r,2*r,2*r);
    }
    void Stroke(string c,float w,params float[] points){
        PointF[] v=new PointF[points.Length/2];
        for(int i=0;i<v.Length;i++)v[i]=new PointF(points[2*i],points[2*i+1]);
        using(var p=Line(c,w))g.DrawLines(p,v);
    }
    // Local, absolute coordinates. Keep curves and counters in a single path.
    static GraphicsPath PathOf(string d){
        string[] t=d.Split(new[]{' ','\n','\r'},StringSplitOptions.RemoveEmptyEntries);
        int i=0;
        Func<float> n=()=>float.Parse(t[i++],CultureInfo.InvariantCulture);
        var p=new GraphicsPath();
        float x=0,y=0;
        while(i<t.Length){
            string op=t[i++];
            if(op=="M"){p.StartFigure();x=n();y=n();}
            else if(op=="L"){float a=n(),b=n();p.AddLine(x,y,a,b);x=a;y=b;}
            else if(op=="C"){float a=n(),b=n(),c=n(),e=n(),u=n(),v=n();p.AddBezier(x,y,a,b,c,e,u,v);x=u;y=v;}
            else if(op=="Z")p.CloseFigure();
            else throw new Exception(op);
        }
        return p;
    }
    void Shape(string d,string fill,string end=null,string border=null,float w=0){
        using(var p=PathOf(d)){
            var r=p.GetBounds();
            if(border!=null)using(var pen=Line(border,w*2))g.DrawPath(pen,p);
            using(Brush b=end==null?(Brush)new SolidBrush(C(fill)):Fade(fill,end,r.Top-.25f,r.Bottom+.25f))g.FillPath(b,p);
        }
    }
    void ClipCircle(float x,float y,float radius,Action detail){
        var s=g.Save();
        using(var path=new GraphicsPath()){
            path.AddEllipse(x-radius,y-radius,2*radius,2*radius);
            g.SetClip(path,CombineMode.Intersect);
            detail();
        }
        g.Restore(s);
    }
    void Gauge(int x,string edge){
        // Circular stamina display and the short tangential tab at bottom left.
        var s=g.Save();g.TranslateTransform(x,46);
        Shape("M -36 21 L -46 37 L 0 42 L -20 16 Z",edge);
        Disc(0,0,42,edge);
        for(int i=0;i<80;i++){
            float r=39-i*.38f;
            float t=Math.Max(0,Math.Max((r-26)/13,(20-r)/11));
            t=(float)Math.Pow(t,2);
            using(var f=new SolidBrush(Color.FromArgb((int)(84+87*t),(int)(76+74*t),(int)(75+38*t))))
                g.FillEllipse(f,-r,-r,r*2,r*2);
        }
        Disc(0,0,10.5f,"AA946E"); Disc(0,0,9,edge);
        g.Restore(s);
    }
    void Half(int x,int y,string a){
        // The game flips each half independently, including while sprinting.
        var s=g.Save();g.TranslateTransform(x,y);
        Shape("M -24 -2 L -9 -11 C -6 -13 -3 -12 -3 -7 L -3 8 C -3 12 -7 13 -10 11 L -24 3 C -26 2 -26 0 -24 -2 Z",a);
        Shape("M 4 -8 C 4 -11 7 -12 10 -10 L 22 -2 C 25 0 25 3 22 5 L 10 12 C 7 14 4 12 4 9 Z",a);
        g.Restore(s);
    }
    void Sky(){
        Disc(324,68,65,"8761B2","4A56B5");
        ClipCircle(324,68,65,()=>{
            using(var b=Fade("D7EDFF","64ACFF",0,89))g.FillRectangle(b,324,2,68,85);
            using(var b=new SolidBrush(C("64ACFF")))g.FillRectangle(b,324,86,68,52);
            Shape("M 301 60 C 294 46 272 52 272 68 C 272 83 293 91 301 76 C 283 81 283 55 301 60 Z","FFF718");
            Disc(360,68,11.8f,"FFF69F");
            for(int i=0;i<8;i++){
                double a=i*Math.PI/4;float x=(float)Math.Cos(a),y=(float)Math.Sin(a);
                Stroke("FFF59E",4.4f,360+x*19,68+y*19,360+x*19.8f,68+y*19.8f);
            }
        });
    }
    void Radar(){
        Disc(324,204,65,"2F2426");
        string[] colors={"12BDF2","45E43D","58E72F","F9E624","FFDD22","F76A15","F11A17","EE0D13"};
        float[] bounds={-180,-150,-120,-90,-60,-30,0,30,90};
        for(int i=0;i<8;i++){
            float a=bounds[i]+2.1f,arc=bounds[i+1]-a-2.1f;
            using(var p=Line(colors[i],25)){
                p.StartCap=p.EndCap=LineCap.Flat;
                g.DrawArc(p,272,152,104,104,a,arc);
            }
        }
        using(var p=Line("4F3EA6",4.4f)){
            g.DrawBezier(p,278,226,294,240,311,219,296,206);
            g.DrawBezier(p,296,206,287,197,271,211,281,218);
            g.DrawBezier(p,281,218,285,222,290,220,290,215);
        }
    }
    void Eye(int y,int level){
        var s=g.Save();g.TranslateTransform(228,y);
        Disc(0,0,23.25f,"130E18");
        Disc(0,0,21.5f,"FFF7DA","E8B280");
        if(level==2){
            Disc(0,0,14.4f,"F40700","CA0104");
            Disc(0,0,9.7f,"160811");
            Disc(6.7f,6.6f,3.8f,"FFFEEC");
        }else{
            int h=level==0?4:-2;
            Disc(0,h,10.5f,"3B92C5","142B53");Disc(0,h,7,"090B18");
            Disc(6,h+5,3.5f,"FFFDF4");
            if(level==0)Shape("M -22 5 C -27 -32 26 -32 22 5 C 13 3 5 5 0 7 C -7 5 -14 3 -22 5 Z","12293F","244359","15171F",1.3f);
            else Shape("M -22 1 C -20 -27 17 -29 22 -4 C 11 -14 -12 -13 -22 1 Z","102038","253D50","121825",1.3f);
        }
        g.Restore(s);
    }
    void Ranks(){
        Shape("M 140 292 L 157 292 C 162 292 162 300 157 300 L 147 300 L 147 306 L 156 306 C 161 306 161 314 156 314 L 147 314 L 147 321 L 160 321 C 165 321 165 329 160 329 L 140 329 C 137 329 136 327 136 325 L 136 296 C 136 293 137 292 140 292 Z","97839E","988BA7");
        Shape("M 189 292 L 201 292 C 227 292 228 329 200 329 L 188 329 C 185 329 184 327 184 324 L 184 297 C 184 294 186 292 189 292 Z M 195 301 L 195 320 C 213 321 212 299 195 301 Z","97DDFE","72CAFC");
        Shape("M 261 293 C 269 295 266 306 259 304 C 245 299 241 319 255 319 C 261 319 264 314 268 317 C 275 326 261 331 253 331 C 226 331 224 285 261 293 Z","87DF1C","73C226");
        Shape("M 292 292 C 309 291 326 290 321 307 C 321 310 319 310 319 311 C 331 324 320 334 293 331 C 289 331 288 329 288 326 L 288 298 C 288 295 289 293 292 292 Z M 299 300 L 299 308 C 312 310 312 298 299 300 Z M 299 316 L 299 324 C 315 326 314 314 299 316 Z","FF2903","FF9C00");
        Shape("M 129 370 L 145 341 C 147 337 153 338 155 342 L 171 369 C 174 376 164 379 159 373 L 156 368 L 142 368 L 139 374 C 136 378 125 376 129 370 Z M 149 354 L 145 362 L 153 362 Z","FFDE1F","FFC500");
        Shape("M 206 342 L 220 348 L 213 356 C 226 369 212 381 192 381 L 181 375 L 191 365 C 176 352 191 341 206 342 Z","27245A","7132CF","FAF3E2",3);
        Shape("M 219 347 L 197 347 C 179 351 190 363 202 363 C 209 363 210 369 202 369 L 190 369 L 184 376 L 205 376 C 224 375 217 356 205 356 C 194 356 196 353 201 353 L 212 353 Z","4746CF","A457F7");
        Shape("M 241 346 C 251 341 272 344 272 356 C 272 367 260 366 259 372 L 247 372 C 246 362 259 361 258 357 C 256 352 251 358 244 357 C 239 357 236 349 241 346 Z","ED6CF9","DE50E2");
        Disc(253,378,5.75f,"E86DF7");
        Stroke("625957",11.6f,294,366,321,366);
    }
    void Weather(){
        for(int i=0;i<8;i++){
            double a=i*Math.PI/4;float x=(float)Math.Cos(a),y=(float)Math.Sin(a);
            Stroke("D83B00",10,164+x*13,420+y*13,164+x*20,420+y*20);
            Stroke("FFB402",5,164+x*13,420+y*13,164+x*20,420+y*20);
        }
        Disc(164,420,15,"E43A00");Disc(164,420,11.8f,"FFDD00","FFA800");
        string cloud="M -16 16 C -31 17 -31 1 -21 -4 C -22 -12 -13 -18 -6 -17 C 0 -24 9 -20 11 -16 C 21 -16 24 -7 23 -4 C 33 4 25 19 14 16 Z";
        string parasol="M -23 3 C -25 -7 -12 -16 -4 -16 L 0 -19 L 4 -16 C 14 -16 24 -5 23 3 C 14 -1 9 -1 0 4 C -8 -1 -15 -1 -23 3 Z";
        for(int i=0;i<2;i++){
            var s=g.Save();g.TranslateTransform(241-33*i,422+56*i);
            Shape(cloud,i==0?"E7E1DC":"999398",i==0?"C2BAB6":"746D77","261C27",3.4f);
            g.Restore(s);
            s=g.Save();g.TranslateTransform(316-36*i,422+52*i);
            using(var p=Line("111523",12))g.DrawBezier(p,0,-1,-1,20,-1,27,9,20);
            using(var p=Line(i==0?"42CCFC":"1679D2",6))g.DrawBezier(p,0,-1,-1,20,-1,27,9,20);
            Shape(parasol,i==0?"13A3FB":"0353BA",i==0?"62E1FF":"1491DC","0B1825",2.4f);
            g.Restore(s);
        }
        Shape("M 155 466 C 143 454 124 465 124 480 C 124 497 144 505 156 495 C 134 492 135 468 155 466 Z","FFF538","FFB800","BC5905",2);
    }
    void Alerts(){
        Shape("M 6 359 C 7 339 28 330 53 338 L 84 365 L 50 402 C 30 415 6 398 6 376 Z","30282A","2C2628","161315",2);
        // Keep the luminous core of the alarm and a controlled, narrow red edge.
        Shape("M 20 438 L 43 438 L 64 460 L 84 438 L 108 438 L 64 494 Z","FF5C00","FFF200","FF1000",4);
        Shape("M 33 444 L 45 444 L 64 464 L 83 444 L 95 444 L 64 489 Z","FFAF00","FFFF00");
        Disc(436,324,66,"FF2627","F31620");
        Disc(436,324,57,"441D1B","852148");
        Shape("M 403 336 C 412 321 408 298 410 277 L 422 298 C 431 296 442 296 450 298 L 462 277 C 462 304 460 310 469 329 C 475 341 470 343 464 345 L 457 337 L 446 346 L 435 335 L 424 346 L 414 337 L 406 345 C 403 344 402 341 403 336 Z M 410 312 C 408 328 418 334 426 330 Z M 461 312 L 446 330 C 454 333 463 326 461 312 Z","FF1018","FD51AD");
        Shape("M 405 356 L 414 347 L 424 358 L 435 347 L 446 358 L 457 347 L 466 356 C 448 376 426 377 405 356 Z","EE4FAD","ED74DC");
        const string ink="2C2022";
        Shape("M 405 121 C 412 95 464 88 484 103 C 460 106 456 114 451 134 C 449 158 403 159 405 135 Z","F875AF",null,ink,7);
        Shape("M 407 228 C 429 225 436 222 442 192 C 449 162 481 171 486 191 C 496 228 434 244 407 228 Z","20AFF9",null,ink,7);
        Shape("M 364 441 C 363 411 394 406 408 424 C 425 444 422 477 414 490 C 411 465 392 456 379 456 C 368 456 364 450 364 441 Z","67CB22",null,ink,6);
        Shape("M 447 418 C 454 445 466 450 487 451 C 508 451 506 491 486 492 C 454 498 432 454 447 418 Z","8D79BF",null,ink,6);
        Shape("M 484 8 L 512 1 L 512 17 L 489 23 Z","FF9C00","FFC000");
    }
    // Downsample in premultiplied space, then return to the game's transposed
    // RGBA representation. No scaling of an existing texture is involved.
    static byte[] Resolve(Bitmap bitmap){
        var info=bitmap.LockBits(new Rectangle(0,0,N*S,N*S),ImageLockMode.ReadOnly,PixelFormat.Format32bppPArgb);
        byte[] raw=new byte[info.Stride*N*S],dst=new byte[N*N*4];
        Marshal.Copy(info.Scan0,raw,0,raw.Length);
        bitmap.UnlockBits(info);
        for(int x=0;x<N;x++)for(int y=0;y<N;y++){
            int b=0,g=0,r=0,a=0;
            for(int j=0;j<S;j++)for(int i=0;i<S;i++){
                int k=((y*S+j)*N*S+x*S+i)*4;
                b+=raw[k];g+=raw[k+1];r+=raw[k+2];a+=raw[k+3];
            }
            if(a==0)continue;
            int p=(x*N+y)*4;
            dst[p]=(byte)((r*255+a/2)/a);dst[p+1]=(byte)((g*255+a/2)/a);
            dst[p+2]=(byte)((b*255+a/2)/a);dst[p+3]=(byte)((a+S*S/2)/(S*S));
        }
        return dst;
    }
    static void Export(byte[] pixels,string target){
        using(var stream=new MemoryStream()){
            // RFC 1950 wrapper around the deflate stream.
            stream.WriteByte(120);stream.WriteByte(156);
            using(var z=new DeflateStream(stream,CompressionMode.Compress,true))z.Write(pixels,0,pixels.Length);
            uint a=1,b=0;
            foreach(byte v in pixels){a=(a+v)%65521;b=(b+a)%65521;}
            stream.WriteByte((byte)(b>>8));stream.WriteByte((byte)b);
            stream.WriteByte((byte)(a>>8));stream.WriteByte((byte)a);
            var bytes=stream.ToArray();
            using(var f=new StreamWriter(target,false,Encoding.ASCII)){
                f.WriteLine("// Generated by ShortcutHD/DialSprites.cs. 512 x 512, transposed RGBA.");
                f.WriteLine("inline constexpr unsigned char clockLayers[]={");
                for(int i=0;i<bytes.Length;i+=32){
                    f.Write("    ");for(int k=i;k<Math.Min(i+32,bytes.Length);k++){f.Write(bytes[k]);f.Write(',');}
                    f.WriteLine();
                }
                f.WriteLine("};");
            }
        }
    }
    void Build(string target){
        using(var image=new Bitmap(N*S,N*S,PixelFormat.Format32bppPArgb)){
            using(g=Graphics.FromImage(image)){
                g.Clear(Color.Transparent);g.SmoothingMode=SmoothingMode.AntiAlias;g.PixelOffsetMode=PixelOffsetMode.Half;
                g.ScaleTransform(S,S);
                Gauge(50,"F3EEE6");Gauge(146,"FF9F98");
                Half(32,304,"FFF718");Half(96,304,"FFAB27");Half(448,16,"FF6622");Half(448,48,"FF0000");
                Sky();Radar();Eye(152,0);Eye(204,1);Eye(256,2);
                Stroke("AB1714",8,224,105,224,113);Stroke("2A454B",8,248,105,248,113);
                Ranks();Weather();Alerts();
            }
            Export(Resolve(image),target);
        }
    }
    static void Main(string[] args){new DialSprites().Build(args[0]);}
}
