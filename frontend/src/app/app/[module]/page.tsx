import { notFound, redirect } from "next/navigation";
import { currentUser } from "@/lib/auth/server";
import { navigation, visibleGroups } from "@/lib/navigation";
import { SessionProblem } from "@/components/erp/auth";
import { Shell } from "@/components/erp/shell";

export default async function Module({
  params,
  searchParams,
}: {
  params: Promise<{ module: string }>;
  searchParams: Promise<{ renewed?: string }>;
}) {
  const user = await currentUser();
  if (typeof user === "string") {
    if (user === "renew" && (await searchParams).renewed) redirect("/login");
    return <SessionProblem state={user} />;
  }
  if (user.user_type !== "staff") redirect("/403");
  const slug = (await params).module;
  const route = "/app/" + slug;
  if (
    slug !== "profile" &&
    !navigation.some((g) => g.children.some((c) => c.route === route))
  )
    notFound();
  const groups = visibleGroups(user);
  const section = groups.find((g) =>
    g.children.some((c) => c.route === route && c.availability !== "disabled"),
  );
  if (!section && slug !== "profile") redirect("/403");
  if ((await searchParams).renewed) redirect(route);
  return <Shell key={user.id} user={user} groups={groups} route={route} />;
}
