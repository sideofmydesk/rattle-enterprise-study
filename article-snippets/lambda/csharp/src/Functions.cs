// Lambda request check (Edition 5, part 3). Synthetic: invented service, no real insurer, no AWS account.
// The event is {"claims": "<decoded claims line>", "body": "<raw request body>"}; the signature was checked upstream.
// Three handlers, same event, same response shape:
//   Baseline - parses the event and answers, no check (to measure what the check adds);
//   Checked  - runs the verified Rattle binary /var/task/bin/jwt on the three lines (policy, claims, payload);
//   PInvoke  - EXPERIMENTAL: calls jwt_check in libjwtcheck.so in-process (proved functions, no verdict).
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

namespace RequestCheck;

public class Functions
{
    static readonly string Iss = Environment.GetEnvironmentVariable("POLICY_ISS") ?? "idp.example";
    static readonly string Aud = Environment.GetEnvironmentVariable("POLICY_AUD") ?? "quotes-api";
    static readonly string Scope = Environment.GetEnvironmentVariable("POLICY_SCOPE") ?? "quote:write";
    static readonly string Bin = Environment.GetEnvironmentVariable("CHECK_BIN") ?? "/var/task/bin/jwt";

    [DllImport("libjwtcheck.so", EntryPoint = "jwt_check")]
    static extern byte JwtCheck(byte[] input, nuint length);

    static (string claims, string body) Read(Stream input)
    {
        using var doc = JsonDocument.Parse(input);
        var root = doc.RootElement;
        return (root.GetProperty("claims").GetString() ?? "", root.GetProperty("body").GetString() ?? "");
    }

    // The three lines. A newline smuggled into claims or body makes more than three lines, which the check refuses (1).
    static byte[] Lines(string claims, string body)
    {
        long now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        return Encoding.UTF8.GetBytes($"now={now} iss={Iss} aud={Aud} scope={Scope}\n{claims}\n{body}\n");
    }

    static Stream Respond(int verdict, double checkMicros)
    {
        var json = JsonSerializer.Serialize(new
        {
            statusCode = verdict == 0 ? 200 : 403,
            verdict,
            check_us = Math.Round(checkMicros, 1),
        });
        return new MemoryStream(Encoding.UTF8.GetBytes(json));
    }

    public Stream Baseline(Stream input)
    {
        var (claims, body) = Read(input);
        _ = Lines(claims, body);
        return Respond(0, 0);
    }

    public Stream Checked(Stream input)
    {
        var (claims, body) = Read(input);
        var lines = Lines(claims, body);
        var sw = Stopwatch.StartNew();
        var psi = new ProcessStartInfo(Bin)
        {
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            UseShellExecute = false,
        };
        using var p = Process.Start(psi)!;
        p.StandardInput.BaseStream.Write(lines);
        p.StandardInput.Close();
        p.StandardOutput.ReadToEnd();
        p.WaitForExit();
        int v = p.ExitCode;
        sw.Stop();
        // Exit codes 0-8 are verdicts; anything else (20 = I/O error, a crash) fails closed.
        if (v < 0 || v > 8) v = 99;
        return Respond(v, sw.Elapsed.TotalMicroseconds);
    }

    public Stream PInvoke(Stream input)
    {
        var (claims, body) = Read(input);
        var lines = Lines(claims, body);
        var sw = Stopwatch.StartNew();
        int v = JwtCheck(lines, (nuint)lines.Length);
        sw.Stop();
        return Respond(v, sw.Elapsed.TotalMicroseconds);
    }
}
