import { AuthForm } from "@/components/erp/auth";
export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ revocation?: string }>;
}) {
  return (
    <>
      {(await searchParams).revocation === "failed" && (
        <p role="alert" className="p-3 bg-warning-bg text-warning">
          Signed out on this device. The server could not confirm token
          revocation.
        </p>
      )}
      <AuthForm mode="login" />
    </>
  );
}
