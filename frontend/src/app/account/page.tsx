import { redirect } from "next/navigation";
import { currentUser } from "@/lib/auth/server";
import { Entry, LogoutButton, SessionProblem } from "@/components/erp/auth";
export default async function Account({
  searchParams,
}: {
  searchParams: Promise<{ renewed?: string }>;
}) {
  const user = await currentUser();
  if (typeof user === "string") {
    if (user === "renew" && (await searchParams).renewed) redirect("/login");
    return <SessionProblem state={user} />;
  }
  if ((await searchParams).renewed) redirect("/account");
  if (
    user.user_type !== "customer" &&
    !user.effective_permissions.includes("portal.orders.view")
  )
    redirect("/403");
  return (
    <Entry title="Customer account">
      <p>{user.full_name || user.email}</p>
      <p>Order tracking is planned for a future milestone.</p>
      <LogoutButton />
    </Entry>
  );
}
