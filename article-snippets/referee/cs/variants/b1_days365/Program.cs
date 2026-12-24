// CI referee subject: the quote rule as a C# service carries it. (Synthetic: invented rules and rates.)
// Reads lines of 14 numbers (see referee/README) and prints `ok annual installment` or `invalid`.
using System.Text;

static class Rule
{
    static bool IsLeap(long y) => (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;

    static long DaysBefore(long m) => m <= 1 ? 0 : new long[] { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334 }[Math.Min(m, 12) - 1];
    static long DayNumber(long y, long m, long d) => 365 * y + y / 4 + y / 400 - y / 100 + DaysBefore(m) + d;

    static long AgeOn(long by, long bm, long bd, long qy, long qm, long qd)
    {
        bool feb29Moves = bm == 2 && bd == 29 && !IsLeap(qy);
        long m = feb29Moves ? 3 : bm, d = feb29Moves ? 1 : bd;
        bool hadBirthday = qm > m || (qm == m && qd >= d);
        long years = qy - by;
        return hadBirthday || years == 0 ? years : years - 1;
    }

    public static (bool ok, long annual, long installment) Quote(long[] v)
    {
        var declined = (false, 0L, 0L);
        bool financed = v[6] == 1, collision = v[7] == 1, comprehensive = v[8] == 1, student = v[11] == 1, monthly = v[13] == 1;
        long deductible = v[9], claims = v[10], gpa = v[12];
        // Rule 1: age on the quote date.
        long age = (DayNumber(v[3], v[4], v[5]) - DayNumber(v[0], v[1], v[2])) / 365;
        // Rules 2, 6, 7, 8.
        if (age < 16) return declined;
        if (financed && !(collision && comprehensive)) return declined;
        if (deductible > 100000) return declined;
        if (claims >= 2) return declined;
        // Rule 9.
        long premium = 61337;
        if (collision) premium += 40013;
        if (comprehensive) premium += 14999;
        // Rule 3.
        bool youthful = age < 25;
        if (youthful) premium = premium * 150 / 100;
        // Rule 4.
        if (youthful && student && gpa >= 30 && claims == 0) premium = premium * 90 / 100;
        // Rule 5.
        if (claims == 1) premium = premium * 125 / 100;
        // Rule 10.
        long installment = monthly ? (premium + 11) / 12 + 300 : premium;
        return (true, premium, installment);
    }

    static void Main()
    {
        var sb = new StringBuilder();
        string? line;
        var stdin = new StreamReader(Console.OpenStandardInput(), bufferSize: 1 << 16);
        while ((line = stdin.ReadLine()) != null)
        {
            var parts = line.Split(' ');
            var v = new long[14];
            bool ok = parts.Length == 14;
            for (int i = 0; ok && i < 14; i++) ok = long.TryParse(parts[i], out v[i]) && v[i] >= 0;
            if (!ok || v[0] > v[3] || v[3] > 9999) { sb.Append("invalid\n"); continue; }
            var q = Quote(v);
            sb.Append(q.ok ? '1' : '0').Append(' ').Append(q.annual).Append(' ').Append(q.installment).Append('\n');
        }
        Console.Out.Write(sb.ToString());
    }
}
