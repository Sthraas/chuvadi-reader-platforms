using ChuvadiReader.Hosting;
using Microsoft.Extensions.Logging;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>AR59 / BUG-25: a page component's error reaches the host's error log; nothing below Error does.</summary>
public class ErrorLogTests
{
    [Fact]
    public void Errors_are_written_with_their_source_and_exception_and_nothing_else_is()
    {
        var lines = new List<string>();
        var logger = new ErrorLogProvider(lines.Add).CreateLogger("Microsoft.AspNetCore.Components.WebView.WebViewManager");
        logger.LogWarning("a warning");
        logger.LogInformation("information");
        logger.LogError(new InvalidOperationException("the shelf failed"), "Unhandled exception rendering component");
        new ErrorLogProvider(lines.Add).CreateLogger("Microsoft.AspNetCore.Components.Web.ErrorBoundary")
            .LogWarning(new InvalidOperationException("caught by the page's boundary"), "Unhandled exception rendering component");
        Assert.Equal(2, lines.Count);
        Assert.Contains("Warning in Microsoft.AspNetCore.Components.Web.ErrorBoundary", lines[1]);
        Assert.Contains("caught by the page's boundary", lines[1]);
        var line = lines[0];
        Assert.Contains("Error in Microsoft.AspNetCore.Components.WebView.WebViewManager: Unhandled exception rendering component", line);
        Assert.Contains("InvalidOperationException: the shelf failed", line);
        Assert.False(logger.IsEnabled(LogLevel.Information));
        Assert.True(logger.IsEnabled(LogLevel.Critical));
    }

    [Fact]
    public void A_log_that_cant_be_written_never_throws()
    {
        var logger = new ErrorLogProvider(_ => throw new IOException("disk full")).CreateLogger("x");
        logger.LogCritical("still fine");
    }
}
