import Image from "next/image";
import { cn } from "@/lib/utils";

const artwork = {
  horizontal: "logo",
  tagline: "logo-full",
  monogram: "monogram",
} as const;

export type BrandLogoProps = {
  variant?: keyof typeof artwork;
  background?: "auto" | "light" | "dark";
  className?: string;
  alt?: string;
};

export function BrandLogo({
  variant = "horizontal",
  background = "auto",
  className,
  alt = variant === "tagline"
    ? "PrintingWorld — Engineering Beyond Dimensions"
    : "PrintingWorld",
}: BrandLogoProps) {
  const mark = variant === "monogram";
  return (
    <span
      role={alt ? "img" : undefined}
      aria-label={alt || undefined}
      aria-hidden={!alt || undefined}
      className={cn("block max-w-full", mark ? "w-8" : "w-44", className)}
    >
      {/* The next-themes root class selects the artwork before hydration. */}
      {(["light", "dark"] as const).map((surface) =>
        background === "auto" || background === surface ? (
          <Image
            key={surface}
            src={`/brand/${artwork[variant]}-${surface}.svg`}
            alt=""
            unoptimized
            loading="eager"
            width={mark ? 435 : 1447}
            height={320}
            className={cn(
              "h-auto w-full",
              background === "auto" &&
                (surface === "light" ? "dark:hidden" : "hidden dark:block"),
            )}
          />
        ) : null,
      )}
    </span>
  );
}
