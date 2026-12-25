import { useState } from "react";
import { run } from "./api";
import { Button } from "@/components/ui/button";
export { Button };
export function Form({
  fields,
  submit,
  action,
  initial = {},
  children,
  message,
}: {
  fields: string[];
  submit: string;
  action: (d: Record<string, string>) => Promise<unknown>;
  initial?: any;
  children?: React.ReactNode;
  message?: string;
}) {
  const [busy, set] = useState(false);
  return (
    <form
      className="stack"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        set(true);
        await run(async () => {
          await action(
            Object.fromEntries(new FormData(form)) as Record<string, string>,
          );
          if (!initial.id) form.reset();
        }, message);
        set(false);
      }}
    >
      {fields.map((f) => (
        <label key={f}>
          {(
            {
              name: "Full name",
              confirm: "Confirm password",
              current: "Current password",
              pin: "PIN code",
              body: "Your review",
            } as Record<string, string>
          )[f] || f}
          {["message", "body"].includes(f) ? (
            <textarea name={f} required />
          ) : (
            <input
              required
              name={f}
              defaultValue={initial[f]}
              type={
                ["current", "password", "confirm"].includes(f)
                  ? "password"
                  : f === "email"
                    ? "email"
                    : f === "phone"
                      ? "tel"
                      : "text"
              }
            />
          )}
        </label>
      ))}
      {children}
      <Button disabled={busy}>{busy ? "Please wait…" : submit}</Button>
    </form>
  );
}
export function State({
  query,
  empty = false,
  message = "Nothing here yet.",
}: {
  query: any;
  empty?: boolean;
  message?: string;
}) {
  return query.isLoading ? (
    <div className="skeleton animate-pulse" />
  ) : query.error ? (
    <div role="alert">
      {query.error.message}{" "}
      <button onClick={() => query.refetch()}>Try again</button>
    </div>
  ) : empty ? (
    <p className="empty">{message}</p>
  ) : null;
}
export function Artwork({
  index,
  label,
  url,
}: {
  index: number;
  label: string;
  url?: string;
}) {
  if (url) return <img className="art" alt={label} src={url} />;
  const rect = [
    [273, 573, 60, 63],
    [426, 569, 63, 73],
    [577, 569, 62, 70],
    [725, 571, 70, 68],
    [870, 570, 71, 68],
    [282, 440, 44, 53],
    [374, 440, 49, 53],
    [461, 440, 69, 53],
    [559, 440, 62, 53],
    [649, 440, 73, 53],
    [751, 440, 57, 53],
    [850, 440, 54, 53],
    [945, 440, 54, 53],
    [426, 569, 63, 73],
    [639, 151, 110, 161],
  ][index];
  if (!rect)
    return (
      <span className="art grid place-items-center bg-blue-50 text-blue-600">
        {label.slice(0, 2)}
      </span>
    );
  return (
    <svg
      className="art"
      role="img"
      aria-label={label}
      viewBox={rect.join(" ")}
      overflow="hidden"
      preserveAspectRatio="xMidYMid meet"
    >
      <svg
        x={rect[0]}
        y={rect[1]}
        width={rect[2]}
        height={rect[3]}
        viewBox={rect.join(" ")}
      >
        <image href="/catalog.png" width="1137" height="716" />
      </svg>
    </svg>
  );
}
export function Heading({
  title,
  children,
}: {
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="heading">
      <h2>{title}</h2>
      {children}
    </div>
  );
}
