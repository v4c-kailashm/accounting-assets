"""demoproject4 payables demo app.

Shows overdue, unpaid payables by vendor from the project's gold
table published by the Overdue Payables Pipeline. The table and
warehouse are NOT hard-coded: they come from app resources, exposed
as environment variables (UC_TABLE_NAME, DATABRICKS_WAREHOUSE_ID), so
validation, sandbox and production deployments can each use their own.
"""
import os

from databricks.sdk import WorkspaceClient
from flask import Flask, render_template_string

app = Flask(__name__)

WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID")
TABLE = os.environ.get("UC_TABLE_NAME")

PAGE = """
<!doctype html>
<html>
<head>
  <title>demoproject4 - Overdue Payables</title>
  <style>
    body { font-family: -apple-system, 'Segoe UI', sans-serif; margin: 40px; color: #222; }
    h1 { font-size: 22px; }
    p.meta { color: #666; }
    table { border-collapse: collapse; margin-top: 16px; }
    th, td { border: 1px solid #ddd; padding: 8px 14px; text-align: left; }
    th { background: #f5f5f5; }
    td.num { text-align: right; }
    .total td { font-weight: bold; background: #fafafa; }
    .warn { background: #fff7e6; border: 1px solid #f0d38a; padding: 12px 16px; border-radius: 6px; }
  </style>
</head>
<body>
  <h1>Overdue Payables by Vendor</h1>
  <p class="meta">demoproject4 demo app &middot; source: {{ table }}</p>
  {% if error %}
    <p class="warn">Could not read the payables table ({{ error }}).
    Check that the Overdue Payables Pipeline has run and the app can access the table.</p>
  {% else %}
    <table>
      <tr><th>Vendor</th><th>Overdue invoices</th><th>Overdue amount</th></tr>
      {% for row in rows %}
      <tr>
        <td>{{ row[0] }}</td>
        <td class="num">{{ row[1] }}</td>
        <td class="num">{{ "{:,.2f}".format(row[2]) if row[2] is not none else "" }}</td>
      </tr>
      {% endfor %}
      <tr class="total">
        <td>Total</td>
        <td class="num">{{ total_invoices }}</td>
        <td class="num">{{ "{:,.2f}".format(total_amount) }}</td>
      </tr>
    </table>
  {% endif %}
</body>
</html>
"""


def load_rows():
    """Return (rows, None) on success or (None, error_message) on failure."""
    if not TABLE or not WAREHOUSE_ID:
        return None, "UC_TABLE_NAME or DATABRICKS_WAREHOUSE_ID is not configured"
    try:
        w = WorkspaceClient()
        result = w.statement_execution.execute_statement(
            statement=f"SELECT vendor, overdue_invoices, overdue_amount FROM {TABLE} ORDER BY overdue_amount DESC",
            warehouse_id=WAREHOUSE_ID,
            wait_timeout="30s",
        )
        state = getattr(result.status.state, "value", result.status.state)
        if state != "SUCCEEDED":
            return None, f"query returned {state}"

        def _num(v):
            if v is None:
                return None
            try:
                return int(v)
            except ValueError:
                try:
                    return float(v)
                except ValueError:
                    return v

        rows = []
        for row in result.result.data_array or []:
            cells = list(row)
            if len(cells) >= 3:  # vendor, overdue_invoices, overdue_amount
                cells = [cells[0], _num(cells[1]), _num(cells[2])]
            rows.append(cells)
        return rows, None
    except Exception as exc:  # graceful fallback so the app still serves
        return None, str(exc)[:300]


@app.route("/health")
def health():
    """Liveness probe: must answer 200 so the promotion smoke test can pass."""
    return {"status": "ok"}


@app.route("/")
def index():
    rows, error = load_rows()
    total_invoices = sum(r[1] or 0 for r in rows) if rows else 0
    total_amount = sum(r[2] or 0.0 for r in rows) if rows else 0.0
    return render_template_string(
        PAGE,
        table=TABLE,
        rows=rows,
        error=error,
        total_invoices=total_invoices,
        total_amount=total_amount,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
