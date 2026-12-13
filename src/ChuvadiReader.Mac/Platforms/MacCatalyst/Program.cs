using ChuvadiReader.Mac.Platform;
using UIKit;

namespace ChuvadiReader.Mac;

public static class Program
{
    private static void Main(string[] args)
    {
        // D-202 C1: the reader's engine — this program started again by the app (MacParseEngineHost); never UIKit.
        if (args.Length > 0 && args[0] == MacParseEngineHost.Switch)
        {
            Environment.Exit(MacParseEngineHost.RunEngine(args));
        }

        // D-198 proof (smoke only): the app's own program started again as a child; never starts UIKit.
        if (args.Length > 0 && args[0] == EngineProbe.Switch)
        {
            Environment.Exit(EngineProbe.RunChild(args));
        }

        StartupTimeline.Mark("main");
        UIApplication.Main(args, null, typeof(AppDelegate));
    }
}
