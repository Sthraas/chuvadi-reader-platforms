using ChuvadiReader.Web.Hosting;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>D-28: working copies in RAM, never paged to disk in the clear.</summary>
[System.Runtime.Versioning.SupportedOSPlatform("linux")]
public class StorageCheckTests
{
    private readonly string _root = SpaceLayoutTests.NewTempDir();

    private (string Proc, string Sys) Fake(string[] mounts, string[] swaps, Dictionary<string, string>? dmUuids = null)
    {
        var proc = Path.Combine(_root, "proc");
        var sys = Path.Combine(_root, "sys");
        Directory.CreateDirectory(Path.Combine(proc, "self"));
        File.WriteAllLines(Path.Combine(proc, "self", "mountinfo"), mounts);
        File.WriteAllLines(Path.Combine(proc, "swaps"), ["Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority", .. swaps]);
        foreach (var (block, uuid) in dmUuids ?? new())
        {
            Directory.CreateDirectory(Path.Combine(sys, "block", block, "dm"));
            File.WriteAllText(Path.Combine(sys, "block", block, "dm", "uuid"), uuid + "\n");
        }

        return (proc, sys);
    }

    private static readonly string[] Mounts =
    [
        "22 1 252:1 / / rw,relatime shared:1 - ext4 /dev/vda1 rw",
        "30 22 0:26 / /srv/chuvadi rw,nosuid,nodev - tmpfs tmpfs rw,size=4194304k,mode=700",
        "31 22 252:2 / /srv/chuvadi/disk rw - ext4 /dev/mapper/data rw",
        "32 22 0:27 / /srv/with\\040space rw - tmpfs tmpfs rw,size=1024k",
    ];

    [Fact]
    public void A_data_root_on_tmpfs_passes_and_one_on_disk_is_refused()
    {
        var (proc, sys) = Fake(Mounts, []);
        Assert.Empty(StorageCheck.Problems("/srv/chuvadi/data", new StorageOptions(), proc, sys));
        Assert.Empty(StorageCheck.Problems("/srv/with space/data", new StorageOptions(), proc, sys));

        var onDisk = StorageCheck.Problems("/srv/chuvadi/disk/data", new StorageOptions(), proc, sys);
        Assert.Contains("ext4", Assert.Single(onDisk));
        Assert.Contains("ext4", Assert.Single(StorageCheck.Problems("/var/lib/chuvadi", new StorageOptions(), proc, sys)));
    }

    [Fact]
    public void Swap_must_be_off_encrypted_or_in_ram()
    {
        var plain = Fake(Mounts, ["/dev/vda3\tpartition\t1048572\t0\t-2"]);
        Assert.Contains("vda3", Assert.Single(StorageCheck.Problems("/srv/chuvadi/data", new StorageOptions(), plain.Proc, plain.Sys)));

        var file = Fake(Mounts, ["/swapfile\tfile\t1048572\t0\t-2"]);
        Assert.Single(StorageCheck.Problems("/srv/chuvadi/data", new StorageOptions(), file.Proc, file.Sys));

        var crypt = Fake(Mounts, ["/dev/dm-3\tpartition\t1048572\t0\t-2", "/dev/zram0\tpartition\t1048572\t0\t100"],
            new() { ["dm-3"] = "CRYPT-PLAIN-cryptswap" });
        Assert.Empty(StorageCheck.Problems("/srv/chuvadi/data", new StorageOptions(), crypt.Proc, crypt.Sys));

        var lvm = Fake(Mounts, ["/dev/dm-4\tpartition\t1048572\t0\t-2"], new() { ["dm-4"] = "LVM-abcdef" });
        Assert.Single(StorageCheck.Problems("/srv/chuvadi/data", new StorageOptions(), lvm.Proc, lvm.Sys));
    }

    [Fact]
    public void Checks_can_be_turned_off_one_by_one()
    {
        var (proc, sys) = Fake(Mounts, ["/dev/vda3\tpartition\t1048572\t0\t-2"]);
        Assert.Single(StorageCheck.Problems("/var/lib/chuvadi", new StorageOptions { RequireEncryptedSwap = false }, proc, sys));
        Assert.Empty(StorageCheck.Problems("/var/lib/chuvadi", new StorageOptions { RequireEncryptedSwap = false, RequireMemoryFileSystem = false }, proc, sys));
    }

    [Fact]
    public void This_machines_shared_memory_is_seen_as_tmpfs()
    {
        if (!Directory.Exists("/dev/shm"))
        {
            return;
        }

        Assert.Equal("tmpfs", StorageCheck.MountOf("/dev/shm/chuvadi", "/proc/self/mountinfo").Type);
    }

    [Fact]
    public void Production_start_is_refused_when_the_data_root_is_on_disk()
    {
        if (StorageCheck.MountOf(_root, "/proc/self/mountinfo").Type is "tmpfs" or "ramfs")
        {
            return; // this machine's temp folder is already in RAM
        }

        var ex = Assert.Throws<InvalidOperationException>(() => Program.Build(
        [
            "--environment", "Production",
            "--Portal:DataRoot", _root,
            "--Portal:PublicOrigin", "https://reader.example.in",
            "--Portal:Storage:RequireEncryptedSwap", "false",
        ]));
        Assert.Contains("D-28", ex.Message);
    }

    [Theory]
    [InlineData("Production", null, false)]      // the shipped appsettings.json says Single
    [InlineData("Production", "Single", false)]
    [InlineData("Staging", "Single", false)]     // anything that isn't Development or the test suite
    [InlineData("Production", "Gateway", true)]
    [InlineData("Development", "Single", true)]
    [InlineData("Testing", null, true)]
    public async Task Single_mode_is_refused_outside_development(string environment, string? mode, bool starts)
    {
        // D-198 (the library security advisory): in Single mode one bad file would stop the portal for everybody.
        if (!Directory.Exists("/dev/shm"))
        {
            return; // needs a RAM folder for the data root (D-28)
        }

        var root = Path.Combine("/dev/shm", "chvd-d198-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try
        {
            List<string> args =
            [
                "--environment", environment,
                "--urls", "http://127.0.0.1:0",
                "--Portal:DataRoot", root,
                "--Portal:Workers:SocketFolder", Path.Combine(root, "sockets"),
                "--Portal:PublicOrigin", "https://reader.example.in",
                "--Portal:Storage:RequireEncryptedSwap", "false",
                "--Sangam:Authority", "https://sangam.example.in/",
                "--Sangam:ClientId", "chuvadi-reader",
                "--Logging:LogLevel:Default", "None",
            ];
            if (mode is not null)
            {
                args.AddRange(["--Portal:Mode", mode]);
            }

            if (starts)
            {
                await using var app = Program.Build([.. args]);
                await app.StartAsync();
                await app.StopAsync();
            }
            else
            {
                var ex = await Assert.ThrowsAsync<Microsoft.Extensions.Options.OptionsValidationException>(async () =>
                {
                    await using var app = Program.Build([.. args]);
                    await app.StartAsync();
                });
                Assert.Contains("Portal:Mode must be Gateway outside Development", ex.Message);
                Assert.Contains("one bad file would stop the portal for everybody", ex.Message);
            }
        }
        finally
        {
            Directory.Delete(root, recursive: true);
        }
    }

    [Theory]
    [InlineData("1536", false)]   // at the heap cap: the group would end the worker before its heap cap does
    [InlineData("1000", false)]
    [InlineData("1792", true)]
    [InlineData("0", true)]       // the default: heap cap + 256 MB
    public async Task The_worker_group_cap_must_sit_above_the_heap_cap(string groupMB, bool starts)
    {
        // W-15: the heap cap is met first and fails politely; the group cap is the kernel's backstop above it.
        if (!Directory.Exists("/dev/shm"))
        {
            return; // needs a RAM folder for the data root (D-28)
        }

        var root = Path.Combine("/dev/shm", "chvd-w15-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try
        {
            string[] args =
            [
                "--environment", "Production",
                "--urls", "http://127.0.0.1:0",
                "--Portal:Mode", "Gateway",
                "--Portal:DataRoot", root,
                "--Portal:Workers:SocketFolder", Path.Combine(root, "sockets"),
                "--Portal:Workers:MemoryLimitMB", "1536",
                "--Portal:Workers:GroupLimitMB", groupMB,
                "--Portal:PublicOrigin", "https://reader.example.in",
                "--Portal:Storage:RequireEncryptedSwap", "false",
                "--Sangam:Authority", "https://sangam.example.in/",
                "--Sangam:ClientId", "chuvadi-reader",
                "--Logging:LogLevel:Default", "None",
            ];
            if (starts)
            {
                await using var app = Program.Build(args);
                await app.StartAsync();
                await app.StopAsync();
            }
            else
            {
                var ex = await Assert.ThrowsAsync<Microsoft.Extensions.Options.OptionsValidationException>(async () =>
                {
                    await using var app = Program.Build(args);
                    await app.StartAsync();
                });
                Assert.Contains("Portal:Workers:GroupLimitMB must be above Portal:Workers:MemoryLimitMB", ex.Message);
            }
        }
        finally
        {
            Directory.Delete(root, recursive: true);
        }
    }

    [Theory]
    [InlineData("http://sangam.example.in/", false)]
    [InlineData("https://sangam.example.in/", true)]
    public async Task Production_refuses_a_sangam_address_that_isnt_https(string authority, bool starts)
    {
        // WT-15: discovery, keys and the token call (with the client secret) never go over plain http.
        if (!Directory.Exists("/dev/shm"))
        {
            return; // needs a RAM folder for the data root (D-28)
        }

        var root = Path.Combine("/dev/shm", "chvd-wt15-" + Guid.NewGuid().ToString("N"));

        Directory.CreateDirectory(root);
        try
        {
            string[] args =
            [
                "--environment", "Production",
                "--urls", "http://127.0.0.1:0",
                "--Portal:Mode", "Gateway", // D-198: Production starts in Gateway mode only
                "--Portal:Workers:SocketFolder", Path.Combine(root, "sockets"),
                "--Portal:DataRoot", root,
                "--Portal:PublicOrigin", "https://reader.example.in",
                "--Portal:Storage:RequireEncryptedSwap", "false",
                "--Sangam:Authority", authority,
                "--Sangam:ClientId", "chuvadi-reader",
                "--Logging:LogLevel:Default", "None",
            ];
            if (starts)
            {
                await using var app = Program.Build(args);
                await app.StartAsync();
                await app.StopAsync();
            }
            else
            {
                var ex = await Assert.ThrowsAsync<Microsoft.Extensions.Options.OptionsValidationException>(async () =>
                {
                    await using var app = Program.Build(args);
                    await app.StartAsync();
                });
                Assert.Contains("Sangam:Authority must be an https address", ex.Message);
            }
        }
        finally
        {
            Directory.Delete(root, recursive: true);
        }
    }
}
