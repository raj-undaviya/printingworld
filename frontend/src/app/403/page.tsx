import Link from "next/link";
import { Entry, LogoutButton } from "@/components/erp/auth";
export default function Denied() {
  return (
    <Entry title="Access denied">
      <p>Your account does not have access to this page.</p>
      <div className="flex items-center justify-between">
        <Link href="/" className="text-accent-foreground">
          Home
        </Link>
        <LogoutButton />
      </div>
    </Entry>
  );
}
