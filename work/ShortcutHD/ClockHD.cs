// Build the non-rotating layers of the common exploration atlas.
// Units are 8x game texels. The bezel and rotating needle are separate layers.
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
    const int S=4,N=1024;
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
    void Gradient(string d,string[] colors, float[] levels){
        using(var path=PathOf(d)){
            var box=path.GetBounds();
            using(var b=(LinearGradientBrush)Fade(colors[0],colors[colors.Length-1],box.Top-.1f,box.Bottom+.1f)){
                b.InterpolationColors=new ColorBlend{Colors=Array.ConvertAll(colors,C),Positions=levels};
                g.FillPath(b,path);
            }
        }
    }
    // Same 12 divisions and centre as the game, drawn in final atlas space.
    void Dial(){
        Disc(200,383,184,"282021");
        Disc(200,376,184,"0B0708");
        Disc(200,376,176,"C7E8EC");
        Disc(200,376,134,"B9DEDF");
        Disc(200,376,128,"86C4CB");
        Disc(200,376,122,"659FAA");
        var mode=g.CompositingMode;
        g.CompositingMode=CompositingMode.SourceCopy;
        g.FillEllipse(Brushes.Transparent,80,256,240,240);
        g.CompositingMode=mode;
        for(int i=0;i<12;i++){
            double theta=i*Math.PI/6;
            float dx=(float)Math.Cos(theta),dy=(float)Math.Sin(theta);
            Stroke("6797A1",15,200+150*dx,376+150*dy,200+159*dx,376+159*dy);
            using(var p=Line("A1CCD3",17))g.DrawArc(p,46,222,308,308,i*30+9,12);
        }
        Stroke("100B0C",32,424,20,424,160);
        Disc(424,160,31.2f,"100B0C");
        Stroke("F4E9E1",17,424,20,424,160);
        Disc(424,160,24,"F4E9E1");
        Disc(424,160,14.2f,"958685");
        Disc(424,160,8.6f,"FDF9F6");
    }
    void Gauge(int x,string edge){
        var s=g.Save();g.TranslateTransform(x,92);
        Shape("M -68 48 L -91 73 C -92 75 -89 76 -85 76 L -27 76 Z",edge);
        Disc(0,0,84,edge);
        for(int i=0;i<200;i++){
            float r=80-i*.30f;
            float t=Math.Max(0,Math.Max((r-52)/28,(40-r)/20));
            t=(float)Math.Pow(t,2);
            using(var f=new SolidBrush(Color.FromArgb((int)(84+87*t),(int)(76+74*t),(int)(75+38*t))))
                g.FillEllipse(f,-r,-r,r*2,r*2);
        }
        Disc(0,0,19,edge);g.Restore(s);
    }
    void Half(int x,int y,string a){
        var s=g.Save();g.TranslateTransform(x,y);
        Shape("M -46 -4 L -18 -21 C -10 -26 -2 -23 -2 -15 L -2 12 C -2 20 -14 28 -23 23 L -46 10 C -51 7 -51 0 -46 -4 Z",a);
        Shape("M 9 -14 C 9 -23 15 -26 24 -20 L 44 -6 C 50 -2 50 12 44 16 L 24 27 C 15 31 9 24 9 19 Z",a);
        g.Restore(s);
    }
    void Sky(){
        Disc(648,136,130,"865DB4","4B55B6");
        ClipCircle(648,136,130,()=>{
            using(var b=Fade("DBEBFF","62AAFF",5,130))g.FillRectangle(b,648,5,132,124);
            using(var b=new SolidBrush(C("62AAFF")))g.FillRectangle(b,648,128,132,140);
            Shape("M 599 119 C 581 87 543 110 544 136 C 545 167 584 180 599 153 C 558 161 558 110 599 119 Z","FFFC00");
            Disc(720,136,23.8f,"FFF798");
            for(int i=0;i<8;i++){
                double a=i*Math.PI/4;float x=(float)Math.Cos(a),y=(float)Math.Sin(a);
                Stroke("FFF798",8.6f,720+x*37-2*y,136+y*37+2*x,720+x*37+2*y,136+y*37-2*x);
            }
        });
    }
    void Radar(){
        // Follow the original asymmetric cut-outs, including the long first and last segments.
        Disc(648,408,129.8f,"2D2829");
        ClipCircle(648,408,130,()=>{
            Shape("M 543 347 C 550 351 557 356 551 368 C 540 391 534 413 536 435 C 538 495 588 531 641 535 L 650 540 L 504 540 L 504 340 Z","1BB6FF","116990");
            Shape("M 527 337 L 579 289 L 599 327 C 600 333 597 334 591 337 L 566 352 C 561 355 556 353 550 350 Z","51E23A");
            Shape("M 584 289 L 649 269 L 643 317 C 643 324 641 327 635 327 L 615 328 C 609 328 606 325 603 320 Z","51E23A");
            Shape("M 656 273 L 715 291 L 689 330 C 686 336 680 337 676 335 L 660 327 C 655 325 655 320 655 316 Z","F8E435");
            Shape("M 719 295 L 766 339 L 712 366 C 706 369 701 367 697 362 C 692 355 690 348 696 337 Z","F8E435");
            Shape("M 765 345 L 783 404 L 711 401 C 705 401 703 398 703 391 C 703 384 704 380 712 376 Z","F46B21");
            Shape("M 781 414 L 766 472 L 695 429 C 689 425 692 418 697 415 L 702 413 Z","F11618");
            Shape("M 757 476 L 784 512 L 708 563 L 650 543 C 655 534 656 528 656 520 L 656 457 C 656 447 662 442 672 436 C 679 431 683 432 690 436 Z","F11618");
        });
        using(var p=Line("4F44AF",8.8f)){
            g.DrawBezier(p,562,458,585,468,616,447,599,418);
            g.DrawBezier(p,599,418,584,395,571,404,561,418);
            g.DrawBezier(p,561,418,548,438,576,455,586,431);
        }
    }
    void Eye(int y,int level){
        var s=g.Save();g.TranslateTransform(456,y);
        Disc(0,0,46.6f,"0E090D");
        Disc(0,0,40.5f,"FFFAE3","EFBE88");
        if(level==2){
            Disc(0,0,25,"F40F0B","CC0100");
            Disc(-1,0,18.3f,"100408");
            Disc(14,14,7,"FFF7D4");
        }else{
            int h=level==0?4:0;
            Disc(0,h,22.2f,"112942","3870A0");Disc(0,h,17.4f,"050519");
            Disc(15,h+14,6.0f,"F5F7DB");
            if(level==0)Shape("M -42 10 C -53 -64 53 -58 42 10 C 30 4 15 3 8 9 C -4 13 -14 6 -26 5 C -31 4 -36 5 -42 10 Z","213B50","1E344A","121523",2.5f);
            else Shape("M -43 -3 C -36 -55 31 -57 43 -5 C 31 -18 17 -16 12 -14 C 0 -15 -19 -32 -43 -3 Z","1E3448","112844","101120",2.4f);
        }
        g.Restore(s);
    }
    void Ranks(){
        Shape("M 282 584 L 312 584 C 326 584 326 600 313 600 L 303 600 C 296 600 296 612 303 613 L 314 616 C 322 618 320 628 313 630 L 302 632 C 295 633 295 640 302 641 L 318 641 C 331 641 330 657 319 657 L 282 657 C 274 657 272 651 272 645 L 272 594 C 272 587 276 584 282 584 Z","9A8AAA");
        Shape("M 378 584 C 410 582 450 585 447 622 C 445 652 412 660 379 658 C 370 657 368 653 368 645 L 368 598 C 368 588 371 585 378 584 Z M 393 611 L 393 629 C 393 648 417 638 417 619 C 417 603 393 592 393 611 Z","86D6FF");
        Shape("M 524 585 C 541 588 539 608 526 606 C 507 601 495 609 495 621 C 495 637 512 646 527 636 C 539 628 555 643 543 651 C 507 678 464 653 464 622 C 464 600 492 579 524 585 Z","7AE22D");
        Shape("M 577 602 C 576 580 650 572 648 609 C 648 616 645 618 645 621 C 644 626 650 629 649 641 C 647 663 606 668 588 661 C 583 659 582 654 581 644 Z M 607 609 C 607 619 623 619 623 609 C 623 598 607 598 607 609 Z M 607 640 C 607 651 623 651 623 640 C 623 629 607 629 607 640 Z","FF2200","FF9900");
        Gradient("M 258 743 C 270 718 276 695 291 683 C 301 676 312 680 319 691 L 350 740 C 357 751 328 760 322 747 L 306 719 C 301 710 292 718 297 725 C 305 737 309 743 294 747 C 282 752 254 756 258 743 Z",new[]{"FFF9AF","FFF7A4","FFDB0B","FFD823"},new[]{0f,.38f,.58f,1f});
        var st=g.Save();g.TranslateTransform(0,.35f);
        string rank="M 370 749 L 386 742 C 399 737 386 728 379 720 C 364 699 403 687 421 688 L 439 699 L 420 709 C 409 714 431 724 432 734 C 436 754 402 759 379 758 Z";
        Shape(rank,"342C40",null,"F1ECE8",8.3f);
        Gradient("M 377 714 C 388 715 404 704 418 715 L 431 734 C 412 730 398 743 392 736 Z",new[]{"302899","6333EF","292895"},new[]{0f,.5f,1f});
        g.Restore(st);
        Shape("M 481 699 C 491 685 539 682 543 709 C 546 725 527 734 522 740 C 518 744 518 745 510 745 C 499 745 486 737 497 730 C 506 724 522 712 498 712 C 485 712 477 710 481 699 Z","F17BFF");
        Disc(512,755,12.5f,"F17BFF");Stroke("69605D",23,587,732,643,732);
    }
    void Weather(){
        for(int i=0;i<8;i++){
            double a=i*Math.PI/4;float x=(float)Math.Cos(a),y=(float)Math.Sin(a);
            Stroke("D83B00",21,328+x*24,840+y*24,328+x*39,840+y*39);
            Stroke("FFAB00",14,328+x*24,840+y*24,328+x*39,840+y*39);
        }
        Disc(328,840,32,"FF8C00");Disc(328,840,25,"FFF200","FFE000");
        string cloud="M -33 36 C -58 31 -62 1 -47 -10 C -36 -21 -33 -48 -4 -39 C 3 -36 7 -39 17 -38 C 36 -37 36 -22 49 -11 C 65 7 39 40 22 38 Z";
        string parasol="M -46 7 C -41 -19 -20 -27 -7 -35 L 0 -38 L 8 -35 C 27 -26 45 -16 47 7 C 45 15 37 10 34 8 C 16 2 14 11 2 11 C -9 11 -16 1 -31 8 C -41 13 -46 14 -46 7 Z";
        for(int i=0;i<2;i++){
            var s=g.Save();g.TranslateTransform(482-64*i,839+112*i);
            g.TranslateTransform(2,7);
            Shape(cloud,"171317",null,"171317",2);
            g.TranslateTransform(-2,-7);
            Shape(cloud,i==0?"E7E1DC":"999398",i==0?"D5D0CD":"746D77","261C27",3);
            using(var path=PathOf(cloud)){
                var c=g.Save();g.SetClip(path);
                for(int n=0;n<45;n++){
                    float a=1-n*.014f;var k=g.Save();g.ScaleTransform(a,a);
                    using(var f=new SolidBrush(Color.FromArgb(12,C(i==0?"C7C3BF":"6D686B"))))g.FillPath(f,path);
                    g.Restore(k);
                }
                g.Restore(c);
            }
            g.Restore(s);
            s=g.Save();g.TranslateTransform(632-72*i,843+104*i);
            using(var p=Line("111523",25))g.DrawBezier(p,3,-2,1,37,4,60,21,42);
            using(var p=Line(i==0?"42CCFC":"1679D2",15))g.DrawBezier(p,0,-1,-1,36,1,57,19,42);
            Shape(parasol,i==0?"38B1F8":"0353BA",i==0?"62E1FF":"1491DC","0B1825",4);
            using(var f=new SolidBrush(C(i==0?"44C4EA":"0865B4")))g.FillEllipse(f,-17,-25,34,14);
            g.Restore(s);
        }
        Shape("M 309 933 C 291 908 251 928 251 961 C 251 996 287 1010 309 989 C 271 983 271 943 309 933 Z","FFF538","FFCC24","BF5B06",3);
    }
    void Alerts(){
        var back=g.Save();g.TranslateTransform(3,0);
        Shape("M 14 719 C 14 674 67 658 103 675 C 121 684 132 701 163 724 C 170 729 164 735 154 743 C 120 775 112 815 75 811 C 39 809 11 794 12 749 Z","2D2829",null,"211E1F",3);
        g.Restore(back);
        const string arrow="M 41 874 L 92 874 L 128 911 L 164 874 L 215 874 L 135 981 C 131 985 125 985 121 981 Z";
        using(var path=PathOf(arrow)){
            for(int w=34;w>=8;w-=2)using(var pen=Line("FF0600",w)){
                pen.Color=Color.FromArgb((int)(63*Math.Pow(1-w/48f,2)),255,0,0);g.DrawPath(pen,path);
            }
        }
        Gradient(arrow,new[]{"FF5800","FFB400","FFF000","FFEC00"},new[]{0f,.3f,.6f,1f});
        Shape("M 66 886 L 99 886 L 128 913 L 159 886 L 190 886 L 128 958 Z","FF9E00","FFEE00");
        // Alarm: keep the asymmetric outline, negative space and two separate teeth rows.
        Disc(872,648,129.8f,"FF2326","F51D23");
        Disc(872,648,113,"692829","52252C");
        ClipCircle(872,648,113,()=>{
            using(var top=Fade("692829","2D2829",534,583))g.FillRectangle(top,757,534,230,48);
            using(var fill=Fade("2D2829","642B44",582,760))g.FillRectangle(fill,757,582,230,180);
        });
        using(var halo=new GraphicsPath()){
            halo.AddEllipse(757,533,230,230);
            using(var glow=new PathGradientBrush(halo)){
                glow.CenterColor=Color.FromArgb(0,255,36,54);
                glow.SurroundColors=new[]{Color.FromArgb(88,255,44,68)};
                glow.FocusScales=new PointF(.60f,.60f);
                g.FillPath(glow,halo);
            }
        }
        Gradient("M 807 552 C 821 567 833 594 845 598 C 864 592 882 592 900 598 C 911 593 925 566 937 552 L 944 616 C 949 629 962 642 963 656 C 966 669 954 681 947 686 L 928 668 C 922 659 901 698 892 687 L 877 672 C 868 661 855 692 846 689 C 837 687 829 665 820 666 L 798 690 C 785 681 778 666 785 648 L 804 615 Z M 820 624 C 811 639 818 666 850 662 C 846 650 830 641 820 624 Z M 923 624 C 929 640 925 666 895 662 C 899 651 912 640 923 624 Z",
            new[]{"FF161D","FA2036","F74C91","F654A1"},new[]{0f,.42f,.83f,1f});
        Shape("M 805 715 C 807 706 816 698 822 691 C 835 699 840 718 848 719 C 855 718 866 697 873 697 C 880 697 888 718 896 715 C 906 713 918 690 925 696 L 944 715 C 905 753 847 754 805 715 Z","F566BD","ED81F1");
        Shape("M 815 250 C 813 211 890 179 950 196 C 909 210 896 251 896 275 C 896 317 815 314 815 272 Z","F775AD",null,"100F13",12);
        Shape("M 833 462 C 866 450 885 420 887 388 C 890 338 962 337 968 383 C 976 440 894 476 833 462 Z","20AFF2",null,"281212",14);
        Shape("M 728 880 C 722 832 771 819 805 841 C 838 863 849 921 834 966 C 827 939 808 914 766 913 C 743 913 731 906 728 880 Z","67CB2D",null,"220F23",12);
        Shape("M 892 852 C 908 891 937 897 963 897 C 1014 897 1009 982 969 984 C 905 992 877 905 892 852 Z","8B74BE",null,"191616",12);
        Shape("M 969 14 L 1024 5 L 1024 37 L 979 41 Z","FFB001","F18B00");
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
                f.WriteLine("// Generated by ShortcutHD/ClockHD.cs. 1024 x 1024, transposed RGBA.");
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
                Gauge(100,"F2EEE7");Gauge(292,"FFA099");
                Half(64,608,"FFF718");Half(192,608,"FFAE24");Half(896,32,"FF6622");Half(896,96,"FF0000");
                Dial();Sky();Radar();Eye(304,0);Eye(408,1);Eye(512,2);
                Stroke("AB1714",17,448,211,448,226);Stroke("2A454B",17,496,214,496,227);
                Ranks();Weather();Alerts();
            }
            var data=Resolve(image);Export(data,target);File.WriteAllBytes(target+".rgba",data);
        }
    }
    static void Main(string[] args){new DialSprites().Build(args[0]);}
}
