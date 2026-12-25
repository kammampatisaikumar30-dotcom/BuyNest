import { useData, money, type Order } from "./api";
import { State, Heading } from "./ui";
import { OrderCard } from "./account";
export function Dashboard() {
  const q = useData("admin/dashboard/");
  const orders = useData<Order[]>("admin/orders/", !!q.data);
  const d = q.data;
  if (!d) return <State query={q} />;
  return (
    <>
      <Heading title="BuyNest dashboard">
        <a href="/admin/">Django administration ↗</a>
      </Heading>
      <div className="flex gap-5 flex-wrap">
        {[
          "product",
          "category",
          "payment",
          "review",
          "inquiry",
          "subscriber",
          "user",
        ].map((k) => (
          <a
            className="capitalize"
            key={k}
            href={"/admin/" + (k === "user" ? "auth" : "store") + "/" + k + "/"}
          >
            {k}
          </a>
        ))}
      </div>
      <div className="gridCards">
        {["customers", "products", "orders", "pending", "revenue"].map((k) => (
          <div className="panel capitalize" key={k}>
            {k}
            <h2>{k === "revenue" ? money(d[k]) : d[k]}</h2>
          </div>
        ))}
      </div>
      <h2>Low stock</h2>
      {d.low.map((p: any) => (
        <p key={p.name}>
          {p.name} · {p.stock} left
        </p>
      ))}
      <div className="split">
        {["sales", "statuses"].map((k) => (
          <div key={k} className="panel">
            <h2>{k === "sales" ? "Revenue by order date" : "Order status"}</h2>
            {!d[k].length && "No data yet"}
            {d[k].map((r: any) => (
              <div key={r.day || r.status}>
                {r.day || r.status} · {r.day ? money(r.value) : r.value}
                <div
                  className="bg-blue-500 rounded h-2"
                  style={{
                    width:
                      (100 * r.value) /
                        Math.max(...d[k].map((a: any) => a.value)) +
                      "%",
                  }}
                />
              </div>
            ))}
          </div>
        ))}
      </div>
      <h2>Recent orders</h2>
      <State query={orders} />
      {orders.data?.map((o) => (
        <OrderCard key={o.id} o={o} staff />
      ))}
    </>
  );
}
