using System;
class Program {
    static int Main(string[] args) {
        if(args.Length!=4||args[0]!="--pad-icons")return 2;
        PadArt.Build(args[1],Int64.Parse(args[2],System.Globalization.CultureInfo.InvariantCulture),args[3]);
        return 0;
    }
}
