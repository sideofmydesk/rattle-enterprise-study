// Row guard bench (Edition 5, part 4), Java 21. Synthetic data, invented service.
// A request: caller (tenant, role) asks for a window of L policies by resource. The query is deliberately
// NOT filtered by tenant: the guard (the verified Rattle binary, build 1 + field masking) decides what
// the caller sees. Modes:
//   bench <baseline|guarded> <iterations> <L>  - per-request latency (query + build, plus the guard if guarded)
//   verify <iterations> <L>                     - guard output vs a SQL reference with the same rules
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.sql.*;
import java.util.*;

public class Guard {
    static final String URL = "jdbc:postgresql://e5pg:5432/quotes";
    static final String GUARD = "/guard/guard";
    static final String WINDOW = "SELECT tenant, resource, policy_number || '|' || holder || '|' || ssn4 || '|' || premium_cents "
        + "FROM policies WHERE resource >= ? ORDER BY resource, id LIMIT ?";

    record Req(long tenant, long role, long start) {}

    static String input(Connection c, Req q, int limit, List<String> rows) throws SQLException {
        var sb = new StringBuilder();
        sb.append("C ").append(q.tenant).append(' ').append(q.role).append('\n');
        try (var ps = c.prepareStatement("SELECT resource, deny FROM acl WHERE tenant = ?")) {
            ps.setLong(1, q.tenant);
            try (var rs = ps.executeQuery()) {
                while (rs.next()) sb.append(rs.getBoolean(2) ? "D " : "A ").append(q.tenant).append(' ').append(rs.getLong(1)).append('\n');
            }
        }
        try (var ps = c.prepareStatement("SELECT field FROM field_rules WHERE role = ?")) {
            ps.setLong(1, q.role);
            try (var rs = ps.executeQuery()) { while (rs.next()) sb.append("F ").append(q.role).append(' ').append(rs.getLong(1)).append('\n'); }
        }
        try (var ps = c.prepareStatement(WINDOW)) {
            ps.setLong(1, q.start); ps.setInt(2, limit);
            try (var rs = ps.executeQuery()) {
                while (rs.next()) {
                    String row = "R " + rs.getLong(1) + " " + rs.getLong(2) + " " + rs.getString(3);
                    rows.add(row); sb.append(row).append('\n');
                }
            }
        }
        return sb.toString();
    }

    static List<String> guard(String in) throws IOException, InterruptedException {
        var p = new ProcessBuilder(GUARD).redirectErrorStream(false).start();
        try (var os = p.getOutputStream()) { os.write(in.getBytes(StandardCharsets.UTF_8)); }
        var out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        int rc = p.waitFor();
        if (rc != 0) throw new IOException("guard exit " + rc);   // fail closed
        var lines = new ArrayList<String>();
        for (var l : out.split("\n")) if (!l.isEmpty()) lines.add(l);
        return lines;
    }

    static List<String> reference(Connection c, Req q, int limit) throws SQLException {
        String m = "CASE WHEN EXISTS (SELECT 1 FROM field_rules WHERE role = ? AND field = %d) THEN %s ELSE regexp_replace(%s, '.', '*', 'g') END";
        String sql = "SELECT 'R ' || w.tenant || ' ' || w.resource || ' ' || "
            + String.format(m, 0, "w.policy_number", "w.policy_number") + " || '|' || "
            + String.format(m, 1, "w.holder", "w.holder") + " || '|' || "
            + String.format(m, 2, "w.ssn4", "w.ssn4") + " || '|' || "
            + String.format(m, 3, "w.premium_cents::text", "w.premium_cents::text")
            + " FROM (SELECT * FROM policies WHERE resource >= ? ORDER BY resource, id LIMIT ?) w"
            + " WHERE w.tenant = ? AND EXISTS (SELECT 1 FROM acl a WHERE a.tenant = w.tenant AND a.resource = w.resource AND NOT a.deny)"
            + " AND NOT EXISTS (SELECT 1 FROM acl a WHERE a.tenant = w.tenant AND a.resource = w.resource AND a.deny)"
            + " ORDER BY w.resource, w.id";
        var out = new ArrayList<String>();
        try (var ps = c.prepareStatement(sql)) {
            for (int i = 1; i <= 4; i++) ps.setLong(i, q.role);
            ps.setLong(5, q.start); ps.setInt(6, limit); ps.setLong(7, q.tenant);
            try (var rs = ps.executeQuery()) { while (rs.next()) out.add(rs.getString(1)); }
        }
        return out;
    }

    static double pct(double[] xs, double p) { var s = xs.clone(); Arrays.sort(s); return s[(int) Math.round(p / 100 * (s.length - 1))]; }

    public static void main(String[] a) throws Exception {
        var rnd = new Random(42);
        try (var c = DriverManager.getConnection(URL, "postgres", "synthetic-only")) {
            if (a[0].equals("verify")) {
                int n = Integer.parseInt(a[1]), limit = Integer.parseInt(a[2]); int bad = 0; long shown = 0, fetched = 0;
                for (int i = 0; i < n; i++) {
                    var q = new Req(1 + rnd.nextInt(20), 1 + rnd.nextInt(4), 1 + rnd.nextInt(200));   // role 4 has no field rules
                    var rows = new ArrayList<String>();
                    var got = guard(input(c, q, limit, rows)); var want = reference(c, q, limit);
                    fetched += rows.size(); shown += got.size();
                    if (!got.equals(want)) { bad++; if (bad <= 3) System.out.println("MISMATCH " + q + "\n got " + got + "\n want " + want); }
                }
                System.out.printf("{\"lang\":\"java\",\"verify\":%d,\"limit\":%d,\"mismatches\":%d,\"rows_fetched\":%d,\"rows_shown\":%d}%n", n, limit, bad, fetched, shown);
                return;
            }
            boolean guarded = a[1].equals("guarded"); int n = Integer.parseInt(a[2]), limit = Integer.parseInt(a[3]);
            double[] t = new double[n], g = new double[n];
            for (int i = -50; i < n; i++) {   // 50 warm-ups
                var q = new Req(1 + rnd.nextInt(20), 1 + rnd.nextInt(3), 1 + rnd.nextInt(200));
                long t0 = System.nanoTime();
                var rows = new ArrayList<String>();
                String in = input(c, q, limit, rows);
                long t1 = System.nanoTime();
                List<String> out = guarded ? guard(in) : rows;
                long t2 = System.nanoTime();
                if (out == null) throw new IllegalStateException();
                if (i >= 0) { t[i] = (t2 - t0) / 1e6; g[i] = (t2 - t1) / 1e6; }
            }
            System.out.printf("{\"lang\":\"java\",\"mode\":\"%s\",\"n\":%d,\"limit\":%d,\"p50\":%.3f,\"p95\":%.3f,\"p99\":%.3f,\"guard_p50\":%.3f,\"guard_p99\":%.3f}%n",
                a[1], n, limit, pct(t, 50), pct(t, 95), pct(t, 99), pct(g, 50), pct(g, 99));
        }
    }
}
