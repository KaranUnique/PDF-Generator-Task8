"""
Stage 3: Render - from numbers to a PDF.

We never draw a PDF by hand. We build a normal HTML page and ask a
headless browser (Playwright + Chromium) to "print" it. The print CSS
below is what stops a table row from being sliced across a page break.
"""
import os
from datetime import date

from playwright.sync_api import sync_playwright

# The sandbox this project was scaffolded in ships a prebuilt Chromium at
# /opt/pw-browsers. If that path exists we point Playwright at it so the
# assignment works without a fresh `playwright install chromium` download.
# On a normal machine this env var is simply unset and Playwright uses its
# own default browser cache - exactly what `playwright install chromium`
# (Stage 0) sets up.
if os.path.isdir("/opt/pw-browsers"):
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers")


def build_html(report: dict, orders: list[dict]) -> str:
    today = date.today().isoformat()

    top_rows = "".join(
        f"<tr><td>{p['product']}</td><td>${p['revenue']:.2f}</td></tr>"
        for p in report["top_products"]
    )

    order_rows = "".join(
        f"<tr><td>{o['id']}</td><td>{o['customer']}</td><td>{o['product']}</td>"
        f"<td>${o['amount']:.2f}</td><td>{o['created_at']}</td></tr>"
        for o in orders
    )

    return f"""
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        @page {{ margin: 24px; }}
        body {{ font-family: -apple-system, Helvetica, Arial, sans-serif; color: #1a1a1a; }}
        h1 {{ margin-bottom: 0; }}
        .subtitle {{ color: #666; margin-top: 4px; }}
        .totals {{ display: flex; gap: 32px; margin: 20px 0; }}
        .total-card {{ border: 1px solid #ddd; border-radius: 8px; padding: 12px 20px; }}
        .total-card .label {{ font-size: 12px; color: #888; text-transform: uppercase; }}
        .total-card .value {{ font-size: 22px; font-weight: 700; }}
        h2 {{ margin-top: 32px; border-bottom: 2px solid #333; padding-bottom: 4px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
        thead {{ display: table-header-group; }}  /* repeat header on every page */
        tr {{ break-inside: avoid; }}              /* never slice a row across a page break */
        th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #eee; font-size: 13px; }}
        th {{ background: #f5f5f5; }}
    </style>
    </head>
    <body>
        <h1>Sales Report</h1>
        <div class="subtitle">Generated {today}</div>

        <div class="totals">
            <div class="total-card">
                <div class="label">Total Orders</div>
                <div class="value">{report['total_orders']}</div>
            </div>
            <div class="total-card">
                <div class="label">Total Revenue</div>
                <div class="value">${report['total_revenue']:.2f}</div>
            </div>
        </div>

        <h2>Top 5 Products by Revenue</h2>
        <table>
            <thead><tr><th>Product</th><th>Revenue</th></tr></thead>
            <tbody>{top_rows}</tbody>
        </table>

        <h2>All Orders</h2>
        <table>
            <thead><tr><th>ID</th><th>Customer</th><th>Product</th><th>Amount</th><th>Date</th></tr></thead>
            <tbody>{order_rows}</tbody>
        </table>
    </body>
    </html>
    """


def render_pdf(html: str, path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html)
        page.pdf(path=path, format="A4", print_background=True)
        browser.close()


if __name__ == "__main__":
    from report_data import get_connection, get_report_data, get_all_orders

    conn = get_connection()
    report = get_report_data(conn)
    orders = get_all_orders(conn)
    conn.close()

    html = build_html(report, orders)
    render_pdf(html, "reports/test.pdf")
    print("Wrote reports/test.pdf")
