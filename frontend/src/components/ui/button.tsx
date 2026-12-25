import React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";

const variants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition disabled:opacity-50",
  { variants: { variant: { default: "primary", outline: "outlineBtn" } } },
);
export function Button({
  asChild = false,
  variant = "default",
  className,
  ...props
}: React.ComponentProps<"button"> & {
  asChild?: boolean;
  variant?: "default" | "outline";
}) {
  const Component = asChild ? Slot : "button";
  return <Component className={variants({ variant, className })} {...props} />;
}
