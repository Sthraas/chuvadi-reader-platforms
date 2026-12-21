namespace ChuvadiReader.Core.Documents;

/// <summary>
/// WT-37: a page shown turned by the view (Rotate page, view only) turns what is drawn over it too. A box in top-left
/// page fractions on the page as the file shows it becomes the box on the page as it is shown turned clockwise by
/// <c>degrees</c> (0, 90, 180, 270; any other value is taken to the nearest quarter below).
/// </summary>
public static class ViewTurn
{
    public static NormBox Turn(NormBox b, int degrees) => (((degrees % 360) + 360) % 360 / 90) switch
    {
        1 => new NormBox(1 - (b.Y + b.H), b.X, b.H, b.W),       // a quarter clockwise: the top-left corner goes to the top right
        2 => new NormBox(1 - (b.X + b.W), 1 - (b.Y + b.H), b.W, b.H),
        3 => new NormBox(b.Y, 1 - (b.X + b.W), b.H, b.W),
        _ => b,
    };
}
