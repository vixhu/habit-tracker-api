function returnsRows(sql) {
  return /^\s*(select|pragma|with|explain)\b/i.test(sql) || /\breturning\b/i.test(sql);
}

function normalize(value) {
  if (value === undefined) return null;
  return value;
}

function unauthorized() {
  return new Response("Unauthorized", { status: 401 });
}

function prepare(env, sql, params) {
  const statement = params.length ? env.DB.prepare(sql).bind(...params) : env.DB.prepare(sql);
  return statement;
}

async function runStatement(env, sql, params) {
  const statement = prepare(env, sql, params);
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
    return {
      rows,
      columns,
      last_row_id: 0,
      changes: 0,
    };
  }
  const data = await statement.run();
  return {
    rows: [],
    columns: [],
    last_row_id: data.meta?.last_row_id || 0,
    changes: data.meta?.changes || 0,
  };
}

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Method not allowed", { status: 405 });
    }
    const expected = `Bearer ${env.SQL_SECRET || ""}`;
    if (!env.SQL_SECRET || request.headers.get("Authorization") !== expected) {
      return unauthorized();
    }

    const path = new URL(request.url).pathname.replace(/\/+$/, "");
    const isBatch = path.endsWith("/batch");

    let payload;
    try {
      payload = await request.json();
    } catch {
      return Response.json({ error: "Expected JSON" }, { status: 400 });
    }

    if (isBatch || Array.isArray(payload.statements)) {
      const statements = Array.isArray(payload.statements) ? payload.statements : [];
      if (!statements.length) {
        return Response.json({
          rows: [],
          columns: [],
          last_row_id: 0,
          changes: 0,
        });
      }
      try {
        const prepared = statements.map((entry) => {
          const sql = String(entry.sql || "").trim().replace(/;+\s*$/, "");
          const params = Array.isArray(entry.params)
            ? entry.params.map(normalize)
            : [];
          return prepare(env, sql, params);
        });
        const results = await env.DB.batch(prepared);
        const last = results[results.length - 1];
        return Response.json({
          rows: [],
          columns: [],
          last_row_id: last?.meta?.last_row_id || 0,
          changes: last?.meta?.changes || 0,
        });
      } catch (error) {
        return Response.json(
          { error: error instanceof Error ? error.message : "Batch failed" },
          { status: 400 },
        );
      }
    }

    const sql = String(payload.sql || "").trim().replace(/;+\s*$/, "");
    const params = Array.isArray(payload.params) ? payload.params.map(normalize) : [];
    const head = sql.split(/\s+/, 1)[0]?.toUpperCase() || "";
    if (["BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE"].includes(head)) {
      return Response.json({ rows: [], columns: [], last_row_id: 0, changes: 0 });
    }

    try {
      return Response.json(await runStatement(env, sql, params));
    } catch (error) {
      return Response.json(
        { error: error instanceof Error ? error.message : "Query failed" },
        { status: 400 },
      );
    }
  },
};
