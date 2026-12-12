import Link from "next/link";
import { Entry } from "@/components/erp/auth";
export default function Home() {
  return (
    <Entry title="Storefront">
      <p>Our storefront is in development.</p>
      <Link className="text-accent-foreground" href="/login">
        Sign in
      </Link>
    </Entry>
  );
}
