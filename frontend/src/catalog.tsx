import { useState } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  Monitor,
  Shirt,
  House,
  SprayCan,
  Volleyball,
  Gamepad2,
  Car,
  BookOpen,
  HeartPulse,
  ArrowRight,
  Truck,
  ShieldCheck,
  PackageCheck,
  Headset,
  Heart,
  ShoppingCart,
  Star,
} from "lucide-react";
import {
  api,
  useData,
  session,
  money,
  run,
  type Product,
  type Category,
  type Row,
} from "./api";
import { Artwork, Button, Form, State, Heading } from "./ui";
export function Categories() {
  const q = useData<Category[]>("categories/");
  return (
    <div className="categories">
      <State query={q} />
      {q.data?.map((x, i) => {
        const Icon =
          [
            Monitor,
            Shirt,
            House,
            SprayCan,
            Volleyball,
            Gamepad2,
            Car,
            BookOpen,
            HeartPulse,
          ][i] || PackageCheck;
        return (
          <Link key={x.id} to={"/shop?category=" + x.id}>
            <Icon />
            {x.name}
          </Link>
        );
      })}
      <Link to="/shop">
        All products <ArrowRight />
      </Link>
    </div>
  );
}
function useActions(x: Product) {
  const nav = useNavigate();
  const wishes = useData<{ items: Row[] }>("wishlist/", !!session.access).data
    ?.items;
  const saved = wishes?.find((w) => w.product.id === x.id);
  function login() {
    if (session.access) return false;
    nav("/login", { state: { from: location.pathname + location.search } });
    return true;
  }
  return {
    wish: (
      <button
        className="wish"
        aria-label={saved ? "Remove from wishlist" : "Add to wishlist"}
        onClick={() =>
          !login() &&
          run(
            () =>
              saved
                ? api("wishlist/" + saved.id + "/", undefined, "DELETE")
                : api("wishlist/", { product: x.id }),
            saved ? "Removed" : "Added to wishlist",
          )
        }
      >
        <Heart fill={saved ? "#1760ff" : "none"} />
      </button>
    ),
    add: (quantity = 1, buy = false) =>
      !login() &&
      run(async () => {
        await api("cart/items/", { product: x.id, quantity });
        if (buy) nav("/checkout");
      }, "Added to cart"),
  };
}
function Price({ x }: { x: Product }) {
  return (
    <strong>
      {money(x.discount || x.price)} {x.discount && <del>{money(x.price)}</del>}
    </strong>
  );
}
function Rating({ x }: { x: Product }) {
  return (
    <div className="rating">
      {x.rating ? (
        <>
          {[1, 2, 3, 4, 5].map((i) => (
            <Star
              key={i}
              fill={i <= Math.round(x.rating!) ? "currentColor" : "none"}
            />
          ))}{" "}
          {x.rating.toFixed(1)} ({x.count})
        </>
      ) : (
        <span>New · No reviews</span>
      )}
    </div>
  );
}
export function Picture({ x, i = 0 }: { x: Product; i?: number }) {
  return (
    <Artwork
      url={x.photos[i]?.image}
      index={Number(x.sku.replace("SS", ""))}
      label={x.name}
    />
  );
}
function Card({ x, compact }: { x: Product; compact?: boolean }) {
  const { wish, add } = useActions(x);
  return (
    <article className={"card " + (compact ? "compact" : "")}>
      <Link to={"/product/" + x.id}>
        <Picture x={x} />
        <div>
          <h3>{x.name}</h3>
          <Rating x={x} />
          <Price x={x} />
        </div>
      </Link>
      {!compact && wish}
      <div className="cardAction">
        {!compact && (
          <small>{x.stock ? x.stock + " in stock" : "Sold out"}</small>
        )}
        <button
          disabled={!x.stock}
          aria-label={"Add " + x.name + " to cart"}
          onClick={() => add()}
        >
          <ShoppingCart />
          {!compact && "Add"}
        </button>
      </div>
    </article>
  );
}
function Shelf({
  title,
  sort,
  skip,
  compact = false,
}: {
  title: string;
  sort: string;
  skip?: number;
  compact?: boolean;
}) {
  const q = useData("products/?" + sort);
  const items = q.data?.results
    .filter((x: Product) => x.id !== skip)
    .slice(0, compact ? 5 : 4);
  return (
    <section>
      <Heading title={title}>
        <Link to={"/shop?" + sort}>View All</Link>
      </Heading>
      <State query={q} empty={!items?.length} />
      <div className={compact ? "rail best" : "gridCards"}>
        {items?.map((x: Product) => (
          <Card key={x.id} x={x} compact={compact} />
        ))}
      </div>
    </section>
  );
}
export function Home() {
  const cats = useData<Category[]>("categories/");
  const [slide, set] = useState(0);
  const banners = [
    [
      "Shop Smart. Live Better.",
      "Find the best products at the best prices.",
      "Shop Now",
      "",
    ],
    [
      "Everyday deals",
      "Save on tech, style and more.",
      "Explore Deals",
      "deals",
    ],
    [
      "Just arrived",
      "Discover the latest additions.",
      "See New Arrivals",
      "new",
    ],
  ];
  const [title, copy, cta, sort] = banners[slide];
  const reviews = useData<any[]>("testimonials/");
  return (
    <div className="home">
      <aside>
        <Categories />
      </aside>
      <div className="content">
        <div className="hero">
          <svg viewBox="599 140 360 194" preserveAspectRatio="xMidYMid meet">
            <image href="/catalog.png" width="1137" height="716" />
          </svg>
          <div>
            <small>WELCOME TO BUYNEST</small>
            <h1>{title}</h1>
            <p>
              {copy}
              <br />
              Track orders from your account.
            </p>
            <Button asChild>
              <Link to={"/shop?sort=" + sort}>{cta}</Link>
            </Button>
          </div>
          <div className="dots">
            {banners.map((b, i) => (
              <button
                key={i}
                aria-label={b[0]}
                className={slide === i ? "active" : ""}
                onClick={() => set(i)}
              />
            ))}
          </div>
        </div>
        <div className="benefits">
          {[Truck, ShieldCheck, PackageCheck, Headset].map((Icon, i) => (
            <div key={i}>
              <Icon />
              <div>
                {
                  [
                    "Free Shipping",
                    "Payment Options",
                    "Order Tracking",
                    "Customer Care",
                  ][i]
                }
                <small>
                  {
                    [
                      "On orders of ₹999+",
                      "Pay on delivery",
                      "From your account",
                      "Contact our team",
                    ][i]
                  }
                </small>
              </div>
            </div>
          ))}
        </div>
        <Heading title="Shop by Category">
          <Link to="/shop">View All</Link>
        </Heading>
        <State query={cats} />
        <div className="rail cats">
          {cats.data?.slice(0, 8).map((x, i) => (
            <Link key={x.id} to={"/shop?category=" + x.id}>
              <Artwork index={i + 5} label={x.name} url={x.image} />
              {x.name.replace(/ &( Personal Care| Outdoors| Stationery)/, "")}
            </Link>
          ))}
        </div>
        <Shelf title="Best Sellers" sort="sort=best" compact />
        <Shelf title="Trending Products" sort="sort=trending" />
        <Link className="promo" to="/shop?sort=deals">
          Explore discounted picks <ArrowRight />
        </Link>
        <Shelf title="New Arrivals" sort="sort=new" />
        <Heading title="From our customers" />
        <State
          query={reviews}
          empty={!reviews.data?.length}
          message="Verified customer reviews will appear here."
        />
        {reviews.data?.map((r) => (
          <blockquote key={r.id}>
            “{r.body}” — {r.user__first_name}, {r.product__name}
          </blockquote>
        ))}
        <div className="panel">
          <h2>BuyNest newsletter</h2>
          <Form
            fields={["email"]}
            submit="Subscribe"
            message="Subscribed"
            action={(d) => api("auth/subscribe/", d)}
          />
        </div>
      </div>
    </div>
  );
}
export function Shop() {
  const [params, set] = useSearchParams();
  const cats = useData<Category[]>("categories/");
  const q = useData("products/?" + params);
  const page = Number(params.get("page") || 1);
  function go(n: number) {
    params.set("page", String(n));
    set(params);
  }
  return (
    <>
      <Heading
        title={
          params.get("q")
            ? "Results for “" + params.get("q") + "”"
            : "Shop all products"
        }
      >
        <Link to="/shop">Reset filters</Link>
      </Heading>
      <form
        key={params.toString()}
        className="filters"
        onSubmit={(e) => {
          e.preventDefault();
          set(new URLSearchParams(new FormData(e.currentTarget) as any));
        }}
      >
        <input type="hidden" name="q" value={params.get("q") || ""} />
        <select
          aria-label="Category"
          name="category"
          defaultValue={params.get("category") || ""}
        >
          <option value="">All categories</option>
          {cats.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        {["min", "max"].map((k) => (
          <input
            key={k}
            name={k}
            min="0"
            type="number"
            placeholder={k + " ₹"}
            aria-label={k + " price"}
            defaultValue={params.get(k) || ""}
          />
        ))}
        <select
          name="sort"
          aria-label="Sort"
          defaultValue={params.get("sort") || ""}
        >
          <option value="new">Newest</option>
          <option value="best">Best sellers</option>
          <option value="trending">Top rated</option>
          <option value="deals">Deals</option>
          <option value="low">Price ↑</option>
          <option value="high">Price ↓</option>
        </select>
        <Button>Apply</Button>
      </form>
      <State query={q} empty={!q.data?.count} message="No matching products" />
      <div className="gridCards">
        {q.data?.results.map((x: Product) => (
          <Card key={x.id} x={x} />
        ))}
      </div>
      <div className="heading">
        <Button disabled={!q.data?.previous} onClick={() => go(page - 1)}>
          Previous
        </Button>
        {page}
        <Button disabled={!q.data?.next} onClick={() => go(page + 1)}>
          Next
        </Button>
      </div>
    </>
  );
}
export function Detail() {
  const { id } = useParams();
  const q = useData<Product>("products/" + id + "/");
  return q.data ? <Details key={id} x={q.data} /> : <State query={q} />;
}
function Details({ x }: { x: Product }) {
  const [index, set] = useState(0),
    [qty, quantity] = useState(1);
  const { wish, add } = useActions(x);
  const path = "products/" + x.id + "/reviews/";
  const reviews = useData<any[]>(path);
  return (
    <>
      <div className="split">
        <div className="panel gallery">
          <Picture x={x} i={index} />
          {x.photos.map((p, i) => (
            <button key={i} onClick={() => set(i)}>
              <Picture x={x} i={i} />
            </button>
          ))}
        </div>
        <div className="stack relative">
          {wish}
          <small>
            {x.brand} · {x.sku}
          </small>
          <h1>{x.name}</h1>
          <Rating x={x} />
          <Price x={x} />
          <p>{x.description}</p>
          <label>
            {x.stock} in stock
            <input
              type="number"
              min="1"
              max={x.stock}
              value={qty}
              onChange={(e) => quantity(+e.target.value)}
            />
          </label>
          <Button disabled={!qty || qty > x.stock} onClick={() => add(qty)}>
            Add to cart
          </Button>
          <Button
            variant="outline"
            disabled={!qty || qty > x.stock}
            onClick={() => add(qty, true)}
          >
            Buy now
          </Button>
        </div>
      </div>
      <Heading title="Verified reviews" />
      <State query={reviews} empty={!reviews.data?.length} />
      {reviews.data?.map((r) => (
        <blockquote key={r.created}>
          {r.name} · {r.rating}/5 · {new Date(r.created).toLocaleDateString()}
          <p>{r.body}</p>
        </blockquote>
      ))}
      {session.access && (
        <Form
          fields={["body"]}
          submit="Save verified review"
          action={(d) => api(path, d)}
        >
          <label>
            Rating after delivery
            <select name="rating">
              {[5, 4, 3, 2, 1].map((i) => (
                <option key={i}>{i}</option>
              ))}
            </select>
          </label>
        </Form>
      )}
      <Shelf
        title="Related products"
        sort={"category=" + x.category}
        skip={x.id}
      />
    </>
  );
}
