function returnsRows(sql) {
  return /^\s*(select|pragma|with|explain)\b/i.test(sql) || /\breturning\b/i.test(sql);
}

function normalize(value) {
  if (value === undefined) return null;
  return value;
}

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Method not allowed", { status: 405 });
    }
    const expected = `Bearer ${env.SQL_SECRET || ""}`;
    if (!env.SQL_SECRET || request.headers.get("Authorization") !== expected) {
      return new Response("Unauthorized", { status: 401 });
    }

    let payload;
    try {
      payload = await request.json();
    } catch {
      return Response.json({ error: "Expected JSON" }, { status: 400 });
    }

    const sql = String(payload.sql || "").trim().replace(/;+\s*$/, "");
    const params = Array.isArray(payload.params) ? payload.params.map(normalize) : [];
    const head = sql.split(/\s+/, 1)[0]?.toUpperCase() || "";
    if (["BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE"].includes(head)) {
      return Response.json({ rows: [], columns: [], last_row_id: 0, changes: 0 });
    }

    try {
      const statement = params.length ? env.DB.prepare(sql).bind(...params) : env.DB.prepare(sql);
      if (returnsRows(sql)) {
        const data = await statement.raw({ columnNames: true });
        const columns = Array.isArray(data?.[0]) ? data[0].map(String) : [];
        const rows = (data || []).slice(1).map((row) => {
          const record = {};
          columns.forEach((name, index) => {
            record[name] = row[index];
          });
          return record;
        });
        return Response.json({
          rows,
          columns,
          last_row_id: 0,
          changes: 0,
        });
      }
      const data = await statement.run();
      return Response.json({
        rows: [],
        columns: [],
        last_row_id: data.meta?.last_row_id || 0,
        changes: data.meta?.changes || 0,
      });
    } catch (error) {
      return Response.json({ error: error instanceof Error ? error.message : "Query failed" }, { status: 400 });
    }
  },
};
