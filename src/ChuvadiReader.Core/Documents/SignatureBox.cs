using System.Globalization;
using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Primitives;

namespace ChuvadiReader.Core.Documents;

/// <summary>D-228: the visible box a certificate signature puts on the page.</summary>
/// <param name="PageIndex">Zero-based page.</param>
/// <param name="Shown">Where it is, as fractions of the page as shown (from its top-left), as the Reader draws it.</param>
/// <param name="ViewRotation">The Reader's own turn of that page when the box was placed (clockwise degrees).</param>
/// <param name="ShowReason">Adds the signature's Reason line.</param>
/// <param name="ShowPlace">Adds the signature's Place (Location) line.</param>
/// <param name="Picture">An optional JPEG or PNG of a handwritten signature: chosen each time, never kept.</param>
public sealed record SignatureBox(
    int PageIndex,
    NormBox Shown,
    int ViewRotation = 0,
    bool ShowReason = false,
    bool ShowPlace = false,
    byte[]? Picture = null)
{
    /// <summary>Where a new box starts: the bottom-right of the page as shown, a little in from its edges. About
    /// 3 by 1 inches on an A4 or Letter page.</summary>
    public static NormBox DefaultSpot => new(0.58, 0.83, 0.36, 0.11);

    /// <summary>The smallest box that still reads: a fraction of the page each way.</summary>
    public const double MinW = 0.12, MinH = 0.04;

    /// <summary>The box kept on the page and at least <see cref="MinW"/> by <see cref="MinH"/>.</summary>
    public static NormBox Clamp(NormBox b)
    {
        double w = Math.Clamp(b.W, MinW, 1), h = Math.Clamp(b.H, MinH, 1);
        return new NormBox(Math.Clamp(b.X, 0, 1 - w), Math.Clamp(b.Y, 0, 1 - h), w, h);
    }

    /// <summary>D-228 (2): what the box says. "Digitally signed by" the certificate's name (so it can't claim another
    /// signer), the local date and time, and the Reason and Place lines when ticked and filled. Never "valid" or
    /// "verified": the box states who signed and when, nothing more.</summary>
    public static string Text(string? signerName, DateTimeOffset when, string? reason, string? place, bool showReason, bool showPlace, TimeZoneInfo? zone = null)
    {
        zone ??= TimeZoneInfo.Local;
        var local = TimeZoneInfo.ConvertTime(when, zone);
        var lines = new List<string>
        {
            string.IsNullOrWhiteSpace(signerName) ? "Digitally signed" : "Digitally signed by " + signerName.Trim(),
            local.ToString("d MMM yyyy, HH:mm", CultureInfo.InvariantCulture) + " " + ZoneShort(zone, local),
        };
        if (showReason && !string.IsNullOrWhiteSpace(reason)) lines.Add("Reason: " + reason.Trim());
        if (showPlace && !string.IsNullOrWhiteSpace(place)) lines.Add("Place: " + place.Trim());
        return string.Join("\n", lines);
    }

    /// <summary>A short name for the time zone: "IST" for India Standard Time, "BST" for British Summer Time; where the
    /// zone has no such name, its offset ("UTC+05:30").</summary>
    public static string ZoneShort(TimeZoneInfo zone, DateTimeOffset at)
    {
        if (zone.Id is "UTC" or "Etc/UTC" or "Coordinated Universal Time" || zone.Equals(TimeZoneInfo.Utc)) return "UTC";
        string name = zone.IsDaylightSavingTime(at) ? zone.DaylightName : zone.StandardName;
        var words = name.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        if (words.Length >= 2 && words.All(w => char.IsLetter(w[0])))
            return string.Concat(words.Select(w => char.ToUpperInvariant(w[0])));
        if (name.Length is >= 2 and <= 5 && name.All(char.IsLetter)) return name.ToUpperInvariant();
        var off = zone.GetUtcOffset(at);
        return "UTC" + (off < TimeSpan.Zero ? "-" : "+") + off.ToString(@"hh\:mm", CultureInfo.InvariantCulture);
    }

    /// <summary>True when the bytes are a JPEG or a PNG, the only pictures the library's signature box takes.</summary>
    public static bool IsJpegOrPng(ReadOnlySpan<byte> b) =>
        (b.Length > 3 && b[0] == 0xFF && b[1] == 0xD8 && b[2] == 0xFF)
        || (b.Length > 8 && b[0] == 0x89 && b[1] == (byte)'P' && b[2] == (byte)'N' && b[3] == (byte)'G');

    /// <summary>The box in the page's own space (points, [left, bottom, right, top]), for the library.</summary>
    internal double[] ToPdfRectangle(PdfPage page)
    {
        var shown = ShownBox.Of(page);
        int rot = (((page.Rotate + ViewRotation) % 360) + 360) % 360 / 90 * 90;
        var r = RedactService.Shift(RedactService.MapToPdf(Shown, rot, shown.W, shown.H), shown);
        return [r.X, r.Y, r.X + r.Width, r.Y + r.Height];
    }
}

/// <summary>A visible box an earlier signature already has on a page (its widget's /Rect, in points).</summary>
public sealed record EarlierSignatureBox(string FieldName, int PageIndex, double Left, double Bottom, double Right, double Top)
{
    public bool Overlaps(IReadOnlyList<double> r) =>
        r.Count == 4 && Left < r[2] && r[0] < Right && Bottom < r[3] && r[1] < Top;

    /// <summary>D-228 (5): the earlier signature boxes on a page, read from the page's widgets of signature fields.
    /// Invisible signatures (no box, or a zero-size one) are left out.</summary>
    public static IReadOnlyList<EarlierSignatureBox> On(PdfDocument doc, int pageIndex)
    {
        var found = new List<EarlierSignatureBox>();
        if (pageIndex < 0 || pageIndex >= doc.PageCount) return found;
        var objects = doc.Objects;
        var annots = objects.ResolveDictionaryEntry<PdfArray>(doc.Pages[pageIndex].Dictionary, PdfName.Intern("Annots"));
        if (annots is null) return found;
        foreach (var item in annots)
        {
            if (objects.ResolveAs<PdfDictionary>(item) is not { } w) continue;
            if (w.GetName(PdfName.Intern("Subtype"))?.Value != "Widget") continue;
            var parent = objects.ResolveDictionaryEntry<PdfDictionary>(w, PdfName.Intern("Parent"));
            string? ft = w.GetName(PdfName.Intern("FT"))?.Value ?? parent?.GetName(PdfName.Intern("FT"))?.Value;
            if (ft != "Sig") continue;
            if (objects.ResolveDictionaryEntry<PdfArray>(w, PdfName.Intern("Rect")) is not { Count: 4 } rect) continue;
            double x0 = rect.GetNumber(0), y0 = rect.GetNumber(1), x1 = rect.GetNumber(2), y1 = rect.GetNumber(3);
            if (Math.Abs(x1 - x0) < 1 || Math.Abs(y1 - y0) < 1) continue;   // an invisible signature's empty widget
            string name = Text(w, "T") ?? Text(parent, "T") ?? "an earlier signature";
            found.Add(new EarlierSignatureBox(name, pageIndex, Math.Min(x0, x1), Math.Min(y0, y1), Math.Max(x0, x1), Math.Max(y0, y1)));
        }

        return found;

        string? Text(PdfDictionary? d, string key) =>
            d is not null && d.TryGetValue(PdfName.Intern(key), out var v) && objects.Resolve(v) is PdfString str ? str.ToTextString() : null;
    }
}
