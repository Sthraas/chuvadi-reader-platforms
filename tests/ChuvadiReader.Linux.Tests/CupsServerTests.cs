using ChuvadiReader.Linux.Platform;
using Xunit;

namespace ChuvadiReader.Linux.Tests;

/// <summary>Which CUPS server Print asks for printers: read as lpstat and GTK's dialog read it (B-20 follow-up).</summary>
public sealed class CupsServerTests : IDisposable
{
    private readonly string _dir = Directory.CreateTempSubdirectory("chvd-cups-").FullName;

    public void Dispose() => Directory.Delete(_dir, recursive: true);

    private string Conf(string name, string text)
    {
        var path = Path.Combine(_dir, name);
        File.WriteAllText(path, text);
        return path;
    }

    private string Missing => Path.Combine(_dir, "missing.conf");

    [Theory]
    [InlineData("printserver", "ipp://printserver:631/")]
    [InlineData("printserver.example.in:8631", "ipp://printserver.example.in:8631/")]
    [InlineData("192.168.1.20", "ipp://192.168.1.20:631/")]
    [InlineData("[fd00::20]:632", "ipp://[fd00::20]:632/")]
    [InlineData("[fd00::20]", "ipp://[fd00::20]:631/")]
    [InlineData("printserver/version=1.1", "ipp://printserver:631/")]
    [InlineData(" printserver ", "ipp://printserver:631/")]
    public void ServerNames_become_ipp_addresses(string name, string expected) =>
        Assert.Equal(expected, CupsServer.ToUri(name));

    [Theory]
    [InlineData("/run/cups/cups.sock")] // a local socket: the computer's own CUPS
    [InlineData("~/.cups/cups.sock")]
    [InlineData("")]
    public void Local_sockets_mean_the_local_server(string name) =>
        Assert.Null(CupsServer.ToUri(name));

    // B-37: a name the app can't read is never taken as this computer; libcups reads "631x" as port 631.
    [Theory]
    [InlineData("192.0.2.2:631x")]
    [InlineData("host:notaport")]
    [InlineData("host:70000")]
    [InlineData("[fd00::20")]
    [InlineData("host:")]
    [InlineData("host:ipp")]
    [InlineData(":631")]
    public void Names_it_cannot_read_are_marked_and_refused(string name)
    {
        var read = CupsServer.ToUri(name);
        Assert.Equal(CupsServer.Unreadable + name, read);
        var refused = CupsServer.Refusal(read);
        Assert.NotNull(refused);
        Assert.Contains($"(\"{name}\") can't be read", refused);
    }

    [Fact]
    public void An_address_that_is_not_a_valid_URI_is_refused_not_passed_through()
    {
        // B-37: [192.0.2.2] made "ipp://[192.0.2.2]:631/", which Uri can't read; it went through and failed with a raw
        // "Not an absolute URI" message.
        var read = CupsServer.ToUri("[192.0.2.2]");
        Assert.Equal(CupsServer.Unreadable + "[192.0.2.2]", read);
        Assert.Contains("(\"[192.0.2.2]\") can't be read", CupsServer.Refusal(read));
        Assert.NotNull(CupsServer.Refusal("ipp://[192.0.2.2]:631/"));   // and if one ever reaches Refusal unread
        Assert.Null(CupsServer.Refusal(CupsServer.ToUri("/run/cups/cups.sock")));
        Assert.Null(CupsServer.Refusal(CupsServer.ToUri("localhost:631")));
    }

    [Fact]
    public void An_unreadable_name_in_CUPS_SERVER_or_client_conf_is_refused()
    {
        Assert.NotNull(CupsServer.Refusal(CupsServer.Resolve("192.0.2.2:631x", Missing, Missing)));
        var user = Path.Combine(_dir, "user-631x.conf");
        File.WriteAllText(user, "ServerName 192.0.2.2:631x\n");
        Assert.NotNull(CupsServer.Refusal(CupsServer.Resolve(null, user, Missing)));
    }

    [Fact]
    public void Nothing_configured_means_the_local_server() =>
        Assert.Null(CupsServer.Resolve(null, Missing, Missing));

    [Fact]
    public void The_system_client_conf_names_the_server()
    {
        var system = Conf("system.conf", "# CUPS client configuration\n\n  ServerName   printserver:8631  \nEncryption IfRequested\n");
        Assert.Equal("ipp://printserver:8631/", CupsServer.Resolve(null, Missing, system));
    }

    [Fact]
    public void The_users_client_conf_wins_over_the_systems()
    {
        var user = Conf("user.conf", "ServerName mine\n");
        var system = Conf("system.conf", "ServerName office\n");
        Assert.Equal("ipp://mine:631/", CupsServer.Resolve(null, user, system));
    }

    [Fact]
    public void CUPS_SERVER_wins_over_both_files()
    {
        var user = Conf("user.conf", "ServerName mine\n");
        var system = Conf("system.conf", "ServerName office\n");
        Assert.Equal("ipp://lab:631/", CupsServer.Resolve("lab", user, system));
    }

    [Fact]
    public void A_client_conf_without_ServerName_or_commented_out_is_ignored()
    {
        var user = Conf("user.conf", "#ServerName mine\nEncryption Never\n");
        var system = Conf("system.conf", "servername office\n"); // CUPS' directive names are case-insensitive
        Assert.Equal("ipp://office:631/", CupsServer.Resolve(" ", user, system));
    }

    [Fact]
    public void A_socket_ServerName_means_the_local_server()
    {
        var system = Conf("system.conf", "ServerName /run/cups/cups.sock\n");
        Assert.Null(CupsServer.Resolve(null, Missing, system));
    }
}

/// <summary>D-205 (advisory item 2i): until the Print patch, only a print server on this computer is used.</summary>
public sealed class CupsServerRefusalTests
{
    [Theory]
    [InlineData(null)]
    [InlineData("ipp://localhost:631/")]
    [InlineData("ipp://localhost:8631/")]
    [InlineData("ipp://LOCALHOST:631/")]
    [InlineData("ipp://printer.localhost:631/")]
    [InlineData("ipp://127.0.0.1:631/")]
    [InlineData("ipp://127.0.1.1:631/")]
    [InlineData("ipp://[::1]:631/")]
    public void This_computer_or_nothing_named_prints_as_before(string? configured) =>
        Assert.Null(CupsServer.Refusal(configured));

    [Theory]
    [InlineData("ipp://printserver:631/", "printserver")]
    [InlineData("ipp://printserver.example.in:8631/", "printserver.example.in")]
    [InlineData("ipp://192.168.1.20:631/", "192.168.1.20")]
    [InlineData("ipp://[fd00::20]:632/", "fd00::20")]
    [InlineData("ipp://localhost.example.com:631/", "localhost.example.com")]
    [InlineData("ipp://0.0.0.0:631/", "0.0.0.0")]
    public void Another_machine_is_refused_and_named(string configured, string shown)
    {
        var message = CupsServer.Refusal(configured);
        Assert.NotNull(message);
        Assert.Contains($"\"{shown}\"", message);
        Assert.Contains("Settings › Printers", message);
    }

    [Fact]
    public void The_whole_chain_from_client_conf_refuses_a_named_server()
    {
        var dir = Directory.CreateTempSubdirectory("chvd-cups-").FullName;
        try
        {
            var conf = Path.Combine(dir, "client.conf");
            File.WriteAllText(conf, "ServerName office-printing\n");
            Assert.NotNull(CupsServer.Refusal(CupsServer.Resolve(null, conf, Path.Combine(dir, "none"))));
            File.WriteAllText(conf, "ServerName localhost:8631\n");
            Assert.Null(CupsServer.Refusal(CupsServer.Resolve(null, conf, Path.Combine(dir, "none"))));
            File.WriteAllText(conf, "ServerName /run/cups/cups.sock\n");
            Assert.Null(CupsServer.Refusal(CupsServer.Resolve(null, conf, Path.Combine(dir, "none"))));
        }
        finally
        {
            Directory.Delete(dir, recursive: true);
        }
    }

    [Theory]
    [InlineData("ipp://localhost:631/", "ipp://localhost:631/printers/Office", "ipp://localhost:631/printers/Office")]
    [InlineData("ipp://localhost:631/", "ipp://myhost.local:631/printers/Office", "ipp://localhost:631/printers/Office")]
    [InlineData("ipp://localhost:631/", "ipp://evil.example:631/printers/Office", "ipp://localhost:631/printers/Office")]
    [InlineData("ipp://localhost:8631/", "ipp://localhost:631/classes/Floor2", "ipp://localhost:8631/classes/Floor2")]
    [InlineData("ipp://localhost:631/", "ipps://localhost:443/printers/Office?waitjob=false", "ipp://localhost:631/printers/Office")]
    public void A_job_goes_to_the_server_the_list_came_from(string server, string queue, string expected) =>
        Assert.Equal(expected, CupsServer.JobUri(server, queue));

    [Theory]
    [InlineData("ipp://localhost:631/admin/")]
    [InlineData("ipp://localhost:631/printers/")]
    [InlineData("ipp://localhost:631/printers/a/b")]
    [InlineData("http://localhost:631/printers/Office")]
    [InlineData("not a uri")]
    public void Anything_but_a_queue_path_is_not_followed(string queue) =>
        Assert.Null(CupsServer.JobUri("ipp://localhost:631/", queue));
}
