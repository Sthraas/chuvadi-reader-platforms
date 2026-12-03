using System;

namespace ChuvadiReader.Windows.Platform;

/// <summary>A rectangle in screen pixels (left, top, right, bottom), as Windows gives them.</summary>
internal readonly record struct PixelRect(int Left, int Top, int Right, int Bottom)
{
    public int Width => Right - Left;

    public int Height => Bottom - Top;

    public long Area => Width <= 0 || Height <= 0 ? 0 : (long)Width * Height;

    public PixelRect Intersect(PixelRect other)
    {
        var r = new PixelRect(
            Math.Max(Left, other.Left),
            Math.Max(Top, other.Top),
            Math.Min(Right, other.Right),
            Math.Min(Bottom, other.Bottom));
        return r.Width <= 0 || r.Height <= 0 ? default : r;
    }
}

/// <summary>
/// NEW-2: where the window goes after the screens change (a monitor unplugged, a resolution or scale change).
/// Pure arithmetic, kept apart from the window so it can be checked on its own.
/// </summary>
internal static class ScreenFit
{
    /// <summary>Less than this share of the window on a screen's usable area counts as "lost".</summary>
    public const double MinVisibleShare = 1.0 / 8;

    /// <summary>A maximised window may stand this many pixels off its screen's usable area (the resize
    /// border) before it counts as sized for a different screen.</summary>
    public const int MaximisedSlack = 16;

    /// <summary>True when too little of <paramref name="window"/> is on <paramref name="work"/> to be used
    /// (<paramref name="work"/> is the usable area of the screen holding most of the window, or null when
    /// the window is on no screen at all).</summary>
    public static bool IsLost(PixelRect window, PixelRect? work)
    {
        if (work is not { } w || window.Area == 0)
        {
            return true;
        }

        return window.Intersect(w).Area < window.Area * MinVisibleShare;
    }

    /// <summary>True when a maximised window no longer matches its screen's usable area (the screen
    /// changed size, or the window was sized for a screen that has gone).</summary>
    public static bool MaximisedForAnotherScreen(PixelRect window, PixelRect work) =>
        Math.Abs(window.Left - work.Left) > MaximisedSlack
        || Math.Abs(window.Top - work.Top) > MaximisedSlack
        || Math.Abs(window.Right - work.Right) > MaximisedSlack
        || Math.Abs(window.Bottom - work.Bottom) > MaximisedSlack;

    /// <summary>
    /// Where a normal (not maximised) window goes on <paramref name="work"/>: its own size, made smaller
    /// only when the screen is smaller. A window already wholly inside stays where it is; a window
    /// sticking out is pulled in just far enough; a lost window is centred.
    /// </summary>
    public static PixelRect FitInto(PixelRect window, PixelRect work, bool centre)
    {
        var width = Math.Min(Math.Max(window.Width, 1), work.Width);
        var height = Math.Min(Math.Max(window.Height, 1), work.Height);

        int left, top;
        if (centre)
        {
            left = work.Left + ((work.Width - width) / 2);
            top = work.Top + ((work.Height - height) / 2);
        }
        else
        {
            left = Math.Clamp(window.Left, work.Left, work.Right - width);
            top = Math.Clamp(window.Top, work.Top, work.Bottom - height);
        }

        return new PixelRect(left, top, left + width, top + height);
    }
}
