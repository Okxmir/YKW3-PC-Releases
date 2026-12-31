using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Text;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Effects;
using System.Windows.Shapes;
using Microsoft.Win32;
using Chemin = System.IO.Path;

namespace YW3PC {
public sealed partial class Fenetre : Window {

    int dispositif=0;
    string[] cid={"a","b","x","y","l","r","zl","zr","start","select","circle_up","circle_down","circle_left","circle_right","up","down","left","right"};
    string[] lib={"A   Confirm","B   Back","X   Menu","Y   Watch","L   Left","R   Right","ZL","ZR","Pause","Select","Move up","Move down","Move left","Move right","D-pad up","D-pad down","D-pad left","D-pad right"};
    string[] clavier={"K","J","I","U","Q","E","1","3","Return","Backspace","W","S","A","D","Up","Down","Left","Right"};
    string[] standard={"b","a","y","x","leftshoulder","rightshoulder","lefttrigger","righttrigger","start","back","stickup","stickdown","stickleft","stickright","dpup","dpdown","dpleft","dpright"};
    readonly string[] xbox={"B","A","Y","X","LB","RB","LT","RT","Menu","View","Stick ↑","Stick ↓","Stick ←","Stick →","D-pad ↑","D-pad ↓","D-pad ←","D-pad →"};
    readonly string[] ps={"Circle","Cross","Triangle","Square","L1","R1","L2","R2","Options","Create","Stick ↑","Stick ↓","Stick ←","Stick →","D-pad ↑","D-pad ↓","D-pad ←","D-pad →"};
    int ecoute=-1;
    readonly Button[] entrees=new Button[18];
    [System.Runtime.InteropServices.DllImport("user32.dll")] static extern uint MapVirtualKey(uint k,uint type);
    static string NomTouche(string s){
        switch(s){
            case "Return":return "Enter";
            case "Space":return "Space";
            case "Backspace":return "Backspace";
            case "Up":return "↑";
            case "Down":return "↓";
            case "Left":return "←";
            case "Right":return "→";
            case "Left Shift":return "Left Shift";
            case "Right Shift":return "Right Shift";
            case "Left Ctrl":return "Left Ctrl";
            case "Right Ctrl":return "Right Ctrl";
        }
        const string us="QWERTYUIOPASDFGHJKLZXCVBNM";
        int pos=s.Length==1?us.IndexOf(s):-1;
        if(pos>=0){
            int code=pos<10?0x10+pos:pos<19?0x1e+pos-10:0x2c+pos-19;
            uint vk=MapVirtualKey((uint)code,1);
            if(vk>=65&&vk<=90)return ((char)vk).ToString();
            if(CultureInfo.CurrentCulture.TwoLetterISOLanguageName=="fr"&&s=="M")return ",";
        }
        if(s==";"&&MapVirtualKey(0x27,1)==77)return "M";
        return s;
    }
    static string Touche(Key k){
        switch(k){
            case Key.Space:return "Space";case Key.Return:return "Return";case Key.Back:return "Backspace";
            case Key.Up:return "Up";case Key.Down:return "Down";case Key.Left:return "Left";case Key.Right:return "Right";
            case Key.LeftShift:return "Left Shift";case Key.RightShift:return "Right Shift";
            case Key.LeftCtrl:return "Left Ctrl";case Key.RightCtrl:return "Right Ctrl";
        }
        uint code=MapVirtualKey((uint)KeyInterop.VirtualKeyFromKey(k),0);
        if(code>=0x10&&code<=0x19)return "QWERTYUIOP"[(int)code-0x10].ToString();
        if(code>=0x1e&&code<=0x26)return "ASDFGHJKL"[(int)code-0x1e].ToString();
        if(code>=0x2c&&code<=0x32)return "ZXCVBNM"[(int)code-0x2c].ToString();
        if(code>=2&&code<=11)return "1234567890"[(int)code-2].ToString();
        if(code==0x27)return ";";
        return null;
    }
    void Commandes(StackPanel p){
        Choix(p,new[]{"Keyboard & mouse","Xbox","PlayStation"},null,()=>dispositif,n=>{dispositif=n;ecoute=-1;},36,false);
        var grille=new UniformGrid{Rows=9,Columns=2,Height=311,Margin=new Thickness(0,0,-12,0)};
        p.Children.Add(grille);
        var aide=Aide("");
        for(int i=0;i<18;i++){
            int n=(i%2)*9+i/2;
            var row=LigneDe(34,-1,125);
            row.Margin=new Thickness(i%2==1?14:0,0,13,0);
            Case(row,0,Libelle(lib[n],14.5,Encre,true));
            var btn=Bouton(lib[n],()=>{
                if(dispositif!=0){
                    if(n<4){
                        bool inverser=profil.Lire("pad_a","b")=="b";
                        for(int j=0;j<4;j++)profil.Reglages["pad_"+cid[j]]=standard[inverser?j^1:j];
                        MiseAJour();
                    }
                }else{ecoute=ecoute==n?-1:n;MiseAJour(false);}
            });
            btn.Height=29;btn.FontSize=14;btn.Padding=new Thickness(3,0,3,1);
            Case(row,1,btn);entrees[n]=btn;
            grille.Children.Add(row);
            actualiser.Add(delegate{
                int k=Array.IndexOf(standard,profil.Lire("pad_"+cid[n],standard[n]));
                if(n>=10&&n<=13)k=n;
                btn.IsHitTestVisible=btn.Focusable=dispositif==0||n<4;
                string val=ecoute==n?"Press a key":dispositif==0?NomTouche(profil.Lire("key_"+cid[n],clavier[n])):k<0?"Other":dispositif==1?xbox[k]:ps[k];
                btn.Content=val;
                AutomationProperties.SetName(btn,lib[n]+"   "+val);
                Peindre(btn,n==ecoute);
                btn.ToolTip=dispositif==0?"Choose a key":n<4?"Swap A/B and X/Y":"";
            });
        }
        Trait(p,4);Placer(p,aide,5);
        actualiser.Add(delegate{
            aide.Text=ecoute>=0?"Press a key to assign it. Escape cancels. Duplicate assignments are swapped.":
                dispositif==0?"Click a key to change it. Click or drag for touch input, right-click to go back. F11 toggles fullscreen.":
                "Aim with the right stick. Press it to tap. Click any face button above to swap A/B and X/Y.";
        });
        PreviewKeyDown+=(s,e)=>{
            if(ecoute<0)return;
            e.Handled=true;
            if(e.Key==Key.Escape){ecoute=-1;MiseAJour(false);return;}
            string dec=Touche(e.Key);
            if(dec==null)return;
            string ancien=profil.Lire("key_"+cid[ecoute],clavier[ecoute]);
            for(int n=0;n<cid.Length;n++)
                if(n!=ecoute&&profil.Lire("key_"+cid[n],clavier[n])==dec)profil.Reglages["key_"+cid[n]]=ancien;
            profil.Reglages["key_"+cid[ecoute]]=dec;
            ecoute=-1;MiseAJour();
        };
    }
}
}
