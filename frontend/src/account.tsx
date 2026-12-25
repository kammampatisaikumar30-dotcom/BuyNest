import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  api,
  clear,
  session,
  useData,
  run,
  money,
  type Order,
  type Row,
  notice,
} from "./api";
import { State, Button, Form, Heading } from "./ui";
import { Picture } from "./catalog";
import { useState } from "react";
export function Auth({ register = false }) {
  const { state } = useLocation();
  const nav = useNavigate();
  return (
    <div className="panel narrow">
      <h1>{register ? "Create account" : "Welcome back"}</h1>
      <Form
        fields={
          register
            ? ["name", "email", "password", "confirm"]
            : ["email", "password"]
        }
        submit={register ? "Register" : "Login"}
        message="Welcome to BuyNest"
        action={async (d) => {
          await api("auth/" + (register ? "register" : "login") + "/", d);
          nav(state?.from || "/", { replace: true });
        }}
      />
      <Link state={state} to={register ? "/login" : "/register"}>
        {register ? "Login" : "Create account"}
      </Link>
    </div>
  );
}
function Addresses() {
  const q = useData<any[]>("addresses/");
  const [address, set] = useState<any>({});
  return (
    <div className="panel">
      <h2>Shipping addresses</h2>
      <State query={q} />
      {q.data?.map((a) => (
        <div key={a.id} className="heading">
          <span>
            {a.name}, {a.street}, {a.city} {a.pin}
          </span>
          <button onClick={() => set(a)}>Edit</button>
          <button
            onClick={() =>
              confirm("Remove address?") &&
              run(
                () => api("addresses/" + a.id + "/", undefined, "DELETE"),
                "Removed",
              )
            }
          >
            Remove
          </button>
        </div>
      ))}
      <Form
        key={address.id || 0}
        fields={["name", "phone", "street", "city", "state", "pin"]}
        initial={address}
        submit={address.id ? "Update address" : "Add address"}
        action={async (d) => {
          await api(
            "addresses/" + (address.id ? address.id + "/" : ""),
            d,
            address.id ? "PUT" : "POST",
          );
          set({});
        }}
      />
      {address.id && <button onClick={() => set({})}>Cancel edit</button>}
    </div>
  );
}
export function Profile() {
  const q = useData("auth/profile/");
  return (
    <>
      <Heading title="My account">
        <Link to="/orders">My orders</Link>
        <button
          onClick={() =>
            run(async () => {
              try {
                await api("auth/logout/", { refresh: session.refresh });
              } finally {
                clear();
                location.assign("/");
              }
            }, "")
          }
        >
          Logout
        </button>
      </Heading>
      <State query={q} />
      <div className="split">
        <div className="stack">
          {q.data && (
            <>
              <div className="panel">
                {q.data.staff && <Link to="/dashboard">Staff dashboard →</Link>}
                <Form
                  fields={["name", "email"]}
                  initial={{ ...q.data, id: 1 }}
                  submit="Update profile"
                  action={(d) => api("auth/profile/", d, "PATCH")}
                />
              </div>
              <div className="panel">
                <h2>Change password</h2>
                <Form
                  fields={["current", "password", "confirm"]}
                  submit="Change and sign out"
                  action={async (d) => {
                    await api("auth/password/", d);
                    clear();
                    location.assign("/login");
                  }}
                />
              </div>
            </>
          )}
        </div>
        <Addresses />
      </div>
    </>
  );
}
async function pay(id: number) {
  const path = "orders/" + id + "/payment/";
  if (!(window as any).Razorpay)
    await new Promise<void>((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = () => resolve();
      script.onerror = () => reject(Error("Unable to load checkout"));
      document.head.append(script);
    });
  const config = await api(path, { action: "start" });
  const checkout = new (window as any).Razorpay({
    ...config,
    name: "BuyNest",
    handler: (response: object) =>
      run(
        () => api(path, { ...response, action: "verify" }),
        "Payment verified",
      ),
    modal: {
      ondismiss: () =>
        notice("Checkout closed. Check payment status before retrying."),
    },
  });
  checkout.on("payment.failed", () =>
    notice("Payment failed. You can retry from your order."),
  );
  checkout.open();
}
export function Cart({ wish = false, checkout = false }) {
  const path = wish ? "wishlist/" : "cart/items/";
  const q = useData(path);
  const addresses = useData<any[]>("addresses/", checkout);
  const options = useData("options/", checkout);
  const nav = useNavigate();
  const items: Row[] = q.data?.items || [];
  const update = (i: Row, n: number) =>
    run(
      () =>
        n
          ? api(path + i.id + "/", { quantity: n }, "PATCH")
          : api(path + i.id + "/", undefined, "DELETE"),
      n ? "Quantity updated" : "Removed",
    );
  return (
    <>
      <Heading
        title={wish ? "Wishlist" : checkout ? "Checkout" : "Shopping cart"}
      >
        <Link to="/shop">Continue shopping</Link>
      </Heading>
      <State
        query={q}
        empty={!items.length}
        message={wish ? "Your wishlist is empty" : "Your cart is empty"}
      />
      {!!items.length && (
        <div className={wish ? "" : "split"}>
          <div>
            {items.map((i) => (
              <div key={i.id} className="line">
                <Link to={"/product/" + i.product.id}>
                  <Picture x={i.product} />
                  {i.product.name}
                </Link>
                <strong>{money(i.product.discount || i.product.price)}</strong>
                {!i.available && "Unavailable"}
                {wish ? (
                  <Button
                    disabled={!i.available || !i.product.stock}
                    onClick={() =>
                      run(
                        () => api("cart/items/", { product: i.product.id }),
                        "Added to cart",
                      )
                    }
                  >
                    Add to cart
                  </Button>
                ) : (
                  <div>
                    <button
                      disabled={checkout || i.quantity === 1}
                      onClick={() => update(i, i.quantity - 1)}
                    >
                      −
                    </button>{" "}
                    {i.quantity}{" "}
                    <button
                      disabled={checkout || i.quantity >= i.product.stock}
                      onClick={() => update(i, i.quantity + 1)}
                    >
                      +
                    </button>
                  </div>
                )}
                {!checkout && (
                  <button
                    onClick={() => confirm("Remove item?") && update(i, 0)}
                  >
                    Remove
                  </button>
                )}
              </div>
            ))}
            {checkout && <Addresses />}
          </div>
          {!wish && (
            <div className="panel">
              <h2>Order summary</h2>
              {["subtotal", "shipping", "total"].map((k) => (
                <div className="heading capitalize" key={k}>
                  {k}
                  <strong>{money(q.data[k])}</strong>
                </div>
              ))}
              {checkout ? (
                <Form
                  fields={[]}
                  submit="Place order"
                  message="BuyNest order placed"
                  action={async (d) => {
                    const order = await api("orders/", d);
                    nav("/orders/" + order.id, {
                      state: { placed: true },
                      replace: true,
                    });
                    if (d.method === "Razorpay") await pay(order.id);
                  }}
                >
                  <label>
                    Ship to
                    <select name="address" required>
                      <option value="">Choose a saved address</option>
                      {addresses.data?.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.name}, {a.street}, {a.city}, {a.pin}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Payment
                    <select name="method">
                      <option value="COD">Cash on delivery</option>
                      {options.data?.online && <option>Razorpay</option>}
                    </select>
                  </label>
                </Form>
              ) : (
                <Button asChild>
                  <Link to="/checkout">Proceed to checkout</Link>
                </Button>
              )}
            </div>
          )}
        </div>
      )}
    </>
  );
}
const stages = ["Pending", "Confirmed", "Processing", "Shipped", "Delivered"];
export function OrderCard({ o, staff = false }: { o: Order; staff?: boolean }) {
  const path = (staff ? "admin/" : "") + "orders/" + o.id + "/";
  const index = stages.indexOf(o.status);
  const online = o.payment.method === "Razorpay";
  const paid = o.payment.status === "Paid";
  function status(value: string) {
    if (confirm("Change order to " + value + "?"))
      run(() => api(path, { status: value }, "PATCH"));
  }
  return (
    <div className="panel">
      <div className="heading">
        <span>#{o.number.slice(0, 8)}</span>
        <strong>{o.status}</strong>
        {new Date(o.created).toLocaleDateString()}
      </div>
      {o.items.map((i) => (
        <div key={i.id}>
          {i.quantity} × {i.name} · {money(i.price)} each
        </div>
      ))}
      <p>
        Shipping {money(o.shipping)} · Total {money(o.total)}
      </p>
      <p>
        {o.payment.method} · {o.payment.status} {o.payment.reference}
      </p>
      <small>
        {Object.entries(o.address)
          .filter(([k]) => k !== "id")
          .map(([, v]) => v)
          .join(", ")}
      </small>
      <div className="flex flex-wrap gap-3">
        {!staff && <Link to={"/orders/" + o.id}>Details</Link>}
        {index === 0 && online && (
          <>
            {!staff && (
              <Button onClick={() => run(() => pay(o.id), "")}>Pay now</Button>
            )}
            {o.payment.gateway && (
              <button
                onClick={() =>
                  run(
                    () => api(path + "payment/", { action: "sync" }),
                    "Payment verified",
                  )
                }
              >
                Check payment
              </button>
            )}
          </>
        )}
        {index >= 0 && index < 3 && !paid && (
          <button
            onClick={() =>
              confirm("Cancel order?") &&
              run(() => api(path + "cancel/", {}), "Order cancelled")
            }
          >
            Cancel order
          </button>
        )}
        {staff && index >= 0 && index < 4 && (!online || paid) && (
          <Button onClick={() => status(stages[index + 1])}>
            Mark {stages[index + 1]}
          </Button>
        )}
        {staff &&
          ((paid && index < 3 && index >= 0) ||
            o.payment.status === "Refund required") && (
            <button onClick={() => status("Refunded")}>
              Verify full refund
            </button>
          )}
      </div>
    </div>
  );
}
export function Orders() {
  const { id } = useParams(),
    { state } = useLocation();
  const q = useData("orders/" + (id ? id + "/" : ""));
  return (
    <>
      <Heading
        title={
          state?.placed ? "Order placed" : id ? "Order details" : "My orders"
        }
      >
        <Link to={id ? "/orders" : "/shop"}>
          {id ? "Order history" : "Shop"}
        </Link>
      </Heading>
      <State query={q} empty={!id && !q.data?.length} />
      {q.data &&
        (id ? (
          <OrderCard o={q.data} />
        ) : (
          q.data.map((o: Order) => <OrderCard key={o.id} o={o} />)
        ))}
    </>
  );
}
