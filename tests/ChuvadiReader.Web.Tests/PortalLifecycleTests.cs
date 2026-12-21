using ChuvadiReader.Platform;
using ChuvadiReader.Web.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// WT-38 (D-249 (a)): on the portal the browser's own Back is raised as <see cref="IAppLifecycle.BackRequested"/>, as
/// on Android, so Find (or a card, or measuring) closes first; when nothing takes it, the browser's Back goes ahead.
/// The browser side (a phone layout, Find open, Back) is checked by <c>tests/web-e2e/phone_back.py</c>.
/// </summary>
public sealed class PortalLifecycleTests
{
    [Fact]
    public void Back_with_nothing_listening_is_left_to_the_browser()
        => Assert.False(new PortalLifecycle().RaiseBack());

    [Fact]
    public void Back_stops_at_the_first_part_that_takes_it()
    {
        var life = new PortalLifecycle();
        var asked = new List<string>();
        life.BackRequested += () => { asked.Add("question"); return false; };   // no question showing
        life.BackRequested += () => { asked.Add("find"); return true; };       // the Find bar closes
        life.BackRequested += () => { asked.Add("shell"); return true; };

        Assert.True(life.RaiseBack());
        Assert.Equal(["question", "find"], asked);
    }

    [Fact]
    public void Back_that_nothing_takes_goes_to_the_browser()
    {
        var life = new PortalLifecycle();
        life.BackRequested += () => false;
        life.BackRequested += () => false;

        Assert.False(life.RaiseBack());
    }

    [Fact]
    public void A_part_that_stops_listening_is_not_asked()
    {
        var life = new PortalLifecycle();
        Func<bool> find = () => true;
        life.BackRequested += find;
        life.BackRequested -= find;

        Assert.False(life.RaiseBack());
    }

    [Fact]
    public void The_portal_registers_its_lifecycle_in_place_of_the_kits_default()
    {
        var services = new ServiceCollection();
        Program.AddReader(services);

        var last = services.Last(d => d.ServiceType == typeof(IAppLifecycle));
        Assert.Equal(typeof(PortalLifecycle), last.ImplementationType);
        Assert.Equal(ServiceLifetime.Scoped, last.Lifetime);
    }
}
