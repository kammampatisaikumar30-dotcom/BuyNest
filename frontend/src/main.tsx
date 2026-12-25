import { useState, useEffect, type ReactElement } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  Link,
  Routes,
  Route,
  useLocation,
  useNavigate,
  Navigate,
} from "react-router-dom";
import {
  Search,
  UserRound,
  Heart,
  ShoppingCart,
  Menu,
} from "lucide-react";
import { api, session, client, useData, type Row } from "./api";
import { Home, Categories, Shop, Detail } from "./catalog";
import { Profile, Orders, Auth, Cart } from "./account";
import { Dashboard } from "./dashboard";
import { Form } from "./ui";
import "./style.css";
function App() {
  const loc = useLocation(),
    nav = useNavigate();
  const [open, set] = useState(false);
  const [toast, show] = useState("");
  useEffect(() => {
    let timer: number;
    const handler = (e: any) => {
      show(e.detail);
      clearTimeout(timer);
      timer = window.setTimeout(() => show(""), 4000);
    };
    window.addEventListener("notice", handler);
    return () => window.removeEventListener("notice", handler);
  }, []);
  useEffect(() => {
    set(false);
    window.scrollTo(0, 0);
  }, [loc]);
  const logged = !!session.access;
  const cart = useData("cart/items/", logged);
  const guard = (page: ReactElement) =>
    logged ? (
      page
    ) : (
      <Navigate replace to="/login" state={{ from: loc.pathname }} />
    );
  const routes: Record<string, ReactElement> = {
    "/": <Home />,
    "/shop": <Shop />,
    "/product/:id": <Detail />,
    "/account": guard(<Profile />),
    "/orders": guard(<Orders />),
    "/orders/:id": guard(<Orders />),
    "/wishlist": guard(<Cart wish />),
    "/cart": guard(<Cart />),
    "/checkout": guard(<Cart checkout />),
    "/login": <Auth />,
    "/register": <Auth register />,
    "/contact": (
      <div className="panel narrow">
        <h1>Contact us</h1>
        <Form
          fields={["email", "message"]}
          submit="Send message"
          message="Message received"
          action={(d) => api("auth/contact/", d)}
        />
      </div>
    ),
    "/dashboard": guard(<Dashboard />),
    "*": <Link to="/">Page missing · Back home</Link>,
  };
  const logo = (
    <Link className="logo" to="/">
      <img src="/buynest.svg" alt="" />
      BuyNest
    </Link>
  );
  return (
    <>
      <header>
        <div className="wrap top">
          {logo}
          <form
            className="search"
            onSubmit={(e) => {
              e.preventDefault();
              nav(
                "/shop?q=" +
                  encodeURIComponent(
                    String(new FormData(e.currentTarget).get("q")),
                  ),
              );
            }}
          >
            <input
              name="q"
              aria-label="Search products"
              placeholder="Search for products..."
            />
            <button aria-label="Search">
              <Search />
            </button>
          </form>
          <div className="actions">
            <div>
              <Link to={logged ? "/account" : "/login"}>
                <UserRound />
                {logged ? "Account" : "Login"}
              </Link>
              {!logged && (
                <>
                  {" "}
                  / <Link to="/register">Register</Link>
                </>
              )}
            </div>
            <Link to="/wishlist">
              <Heart />
              Wishlist
            </Link>
            <Link to="/cart">
              <ShoppingCart />
              Cart
              <b>
                {cart.data?.items.reduce(
                  (n: number, i: Row) => n + i.quantity,
                  0,
                ) || 0}
              </b>
            </Link>
          </div>
        </div>
        <div className="navBorder">
          <div className="wrap nav">
            <button
              className="primary"
              aria-expanded={open}
              onClick={() => set(!open)}
            >
              <Menu />
              Browse Categories
            </button>
            {open && (
              <div className="drop">
                <Categories />
              </div>
            )}
            <nav>
              {Object.entries({
                Home: "/",
                Shop: "/shop",
                Deals: "/shop?sort=deals",
                "New Arrivals": "/shop?sort=new",
                "Best Sellers": "/shop?sort=best",
                "Track Order": "/orders",
                "Contact Us": "/contact",
              }).map(([label, path]) => (
                <Link
                  className={loc.pathname + loc.search === path ? "active" : ""}
                  key={path}
                  to={path}
                >
                  {label}
                </Link>
              ))}
            </nav>
          </div>
        </div>
      </header>
      <main className="wrap">
        <Routes>
          {Object.entries(routes).map(([path, element]) => (
            <Route key={path} path={path} element={element} />
          ))}
        </Routes>
      </main>
      <footer>
        <div className="wrap">
          {logo}
          <span>Shop Smart. Live Better.</span>
          <Link to="/shop">Shop</Link>
          <Link to="/orders">Track order</Link>
          <Link to="/contact">Contact us</Link>
        </div>
      </footer>
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
