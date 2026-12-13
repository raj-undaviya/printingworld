import { Card } from "@/components/layout";
import { type DashboardData, type Plant, money } from "./contracts";
import { value } from "./overview";

function Facts({ items }: { items: Record<string, string | number> }) {
  return (
    <dl className="facts">
      {Object.entries(items).map(([key, v]) => (
        <div key={key}>
          <dt>{key}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}
function Inventory({ stock }: { stock: Plant["stock"] }) {
  const sum = (
    field: "kg" | "spools" | "reserved" | "internal" | "sellable" | "incoming",
  ) => stock.reduce((n, x) => n + x[field], 0);
  return (
    <Card>
      <h2>Filament inventory</h2>
      <p>Branch snapshot · Retail and wholesale share the sellable balance.</p>
      <Facts
        items={{
          "Total kg": sum("kg"),
          "Free spools": sum("spools"),
          "Reserved kg": sum("reserved"),
          "Internal kg": sum("internal"),
          "Sellable kg": sum("sellable"),
          "Incoming kg": sum("incoming"),
        }}
      />
      <div className="overflow-auto">
        <table aria-label="Filament lots" className="lots">
          <thead>
            <tr>
              {[
                "Material · colour",
                "Lot",
                "Available",
                "Reserved",
                "Internal",
                "Sellable",
                "Status",
                "Incoming",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {stock.map((x) => (
              <tr key={x.lot}>
                <td>
                  {x.material} · {x.colour}
                </td>
                <td>{x.lot}</td>
                <td data-label="Available">{x.spools} spools</td>
                <td data-label="Reserved">{x.reserved} kg</td>
                <td data-label="Internal">{x.internal} kg</td>
                <td data-label="Sellable">{x.sellable} kg</td>
                <td data-label="Status">
                  <strong
                    className={
                      x.status === "OK" ? "text-success" : "text-destructive"
                    }
                  >
                    {x.status}
                  </strong>
                </td>
                <td data-label="Incoming">{x.incoming} kg</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
export function Operations({ data }: { data: DashboardData }) {
  const p = data.operations,
    m = data.metrics;
  return (
    <>
      <div className="grid gap-4 lg:grid-cols-[2fr_3fr]">
        <Card>
          <h2>Printer fleet</h2>
          {p ? (
            <>
              <Facts items={p.fleet} />
              <p>
                Jobs · {value(m.completed)} completed · {value(m.failed)} failed
                runs
              </p>
              <p>Period consumption · {value(m.consumed)} kg</p>
            </>
          ) : (
            <p>Unavailable · Awaiting printer telemetry.</p>
          )}
        </Card>
        <Card>
          <h2>Production queue</h2>
          {p ? (
            <>
              <p>
                {value(m.active)} active ·{" "}
                {p.queue.filter((j) => j.state === "Queued").length} queued ·
                ETA in IST
              </p>
              {p.queue
                .map((j) => (
                  <div
                    key={j.id}
                    className="mt-2 flex justify-between gap-2 border-t pt-2 text-label-lg"
                  >
                    <span>
                      {j.id} · {j.printer ?? "Unassigned"}
                    </span>
                    <span>{j.eta ?? j.state}</span>
                  </div>
                ))
                .slice(0, 2)}
              {p.queue.length > 2 && (
                <details className="mt-2">
                  <summary>Remaining jobs ({p.queue.length - 2})</summary>
                  {p.queue.slice(2).map((j) => (
                    <p key={j.id}>
                      {j.id} · {j.printer ?? "Unassigned"} · {j.eta ?? j.state}
                    </p>
                  ))}
                </details>
              )}
            </>
          ) : (
            <p>Unavailable · Awaiting production jobs.</p>
          )}
        </Card>
      </div>
      {p ? (
        <Inventory stock={p.stock} />
      ) : (
        <Card>
          <h2>Filament inventory</h2>
          <p>
            Unavailable · Awaiting warehouse receipts, reservations and lots.
          </p>
        </Card>
      )}
      <Card>
        <h2>Finance and procurement</h2>
        <p>
          Receivables and profits follow sales filters. Other figures are
          branch-wide.
        </p>
        <Facts
          items={{
            Receivables: value(m.ar),
            Payables: value(m.ap),
            "Operating costs": value(m.opex),
            "Gross profit": value(m.gross),
            "Net profit": value(m.net),
            "Cash flow": value(m.cash),
            "Open POs": p?.purchases.length ?? "—",
            "Deliveries due": p?.purchases.length ?? "—",
            "Pending bills": p?.bills ?? "—",
          }}
        />
        {p ? (
          p.purchases.map((x) => (
            <p key={x.id}>
              {x.id} · Expected {x.due}
            </p>
          ))
        ) : (
          <p>Unavailable · Awaiting ledger and supplier records.</p>
        )}
      </Card>
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <Card>
          <h2>Recent orders</h2>
          {!data.sales ? (
            <p>Unavailable · Awaiting sales orders.</p>
          ) : !data.sales.recent.length ? (
            <p>No orders match these filters.</p>
          ) : (
            <div className="overflow-auto">
              <table aria-label="Recent orders">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Channel</th>
                    <th>Amount</th>
                    <th>Stage</th>
                  </tr>
                </thead>
                <tbody>
                  {data.sales.recent.slice(0, 5).map((o) => (
                    <tr key={o.id}>
                      <td>{o.id}</td>
                      <td>{o.channel}</td>
                      <td>{money(o.amount)}</td>
                      <td>{o.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card>
          <h2>Branch activity</h2>
          {p ? (
            <>
              {p.activity.map((x) => (
                <p key={x}>{x}</p>
              ))}
              <h3 className="mt-4">Pending actions</h3>
              {p.alerts.map((a) => (
                <p key={a}>Review · {a}</p>
              ))}
            </>
          ) : (
            <p>Unavailable · Awaiting business activity and alerts.</p>
          )}
        </Card>
      </div>
      <details>
        <summary>Quick actions · Not yet available</summary>
        <div className="flex flex-wrap gap-2 mt-3">
          {[
            "Create quotation",
            "Create sales order",
            "Add product",
            "Add filament product",
            "Create production job",
            "Create purchase order",
            "Record expense",
            "Add customer",
          ].map((x) => (
            <button
              key={x}
              className="rounded-control bg-muted text-muted-foreground text-label-lg p-2"
              disabled
            >
              {x}
            </button>
          ))}
        </div>
      </details>
    </>
  );
}
