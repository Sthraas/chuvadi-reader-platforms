namespace ChuvadiReader.Android.Platform.Engine;

/// <summary>Whether this build honours the engine's testing requests (crash, allocate, spin, depth): only the test
/// build (<c>-p:ChuvadiEngineProbe=true</c>, never shipped). A shipped engine ignores the flag even if it were sent.</summary>
internal static class EngineProof
{
#if CHUVADI_ENGINE_PROBE
    public const bool Allowed = true;
#else
    public const bool Allowed = false;
#endif
}
