// CI referee subject: the quote rule as a Java service carries it. (Synthetic: invented rules and rates.)
// Reads lines of 14 numbers (see referee/README) and prints `ok annual installment` or `invalid`.
import java.io.*;

public class Rule {
    record Q(boolean ok, long annual, long installment) {}

    static boolean isLeap(long y) { return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0; }

    static final long[] BEFORE = {0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334};
    static long dayNumber(long y, long m, long d) { return 365 * y + y / 4 + y / 400 - y / 100 + (m <= 1 ? 0 : BEFORE[(int) Math.min(m, 12) - 1]) + d; }

    static long ageOn(long by, long bm, long bd, long qy, long qm, long qd) {
        boolean feb29Moves = bm == 2 && bd == 29 && !isLeap(qy);
        long m = feb29Moves ? 3 : bm, d = feb29Moves ? 1 : bd;
        boolean hadBirthday = qm > m || (qm == m && qd >= d);
        long years = qy - by;
        return hadBirthday || years == 0 ? years : years - 1;
    }

    static Q quote(long[] v) {
        Q declined = new Q(false, 0, 0);
        boolean financed = v[6] == 1, collision = v[7] == 1, comprehensive = v[8] == 1, student = v[11] == 1, monthly = v[13] == 1;
        long deductible = v[9], claims = v[10], gpa = v[12];
        // Rule 1: age on the quote date.
        long age = (dayNumber(v[3], v[4], v[5]) - dayNumber(v[0], v[1], v[2])) / 365;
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
        boolean youthful = age < 25;
        if (youthful) premium = premium * 150 / 100;
        // Rule 4.
        if (youthful && student && gpa >= 30 && claims == 0) premium = premium * 90 / 100;
        // Rule 5.
        if (claims == 1) premium = premium * 125 / 100;
        // Rule 10.
        long installment = monthly ? (premium + 11) / 12 + 300 : premium;
        return new Q(true, premium, installment);
    }

    public static void main(String[] a) throws IOException {
        var in = new BufferedReader(new InputStreamReader(System.in), 1 << 16);
        var sb = new StringBuilder();
        String line;
        while ((line = in.readLine()) != null) {
            String[] p = line.split(" ");
            long[] v = new long[14];
            boolean ok = p.length == 14;
            for (int i = 0; ok && i < 14; i++) { try { v[i] = Long.parseLong(p[i]); ok = v[i] >= 0; } catch (NumberFormatException e) { ok = false; } }
            if (!ok || v[0] > v[3] || v[3] > 9999) { sb.append("invalid\n"); continue; }
            Q q = quote(v);
            sb.append(q.ok() ? '1' : '0').append(' ').append(q.annual()).append(' ').append(q.installment()).append('\n');
        }
        System.out.print(sb);
    }
}
