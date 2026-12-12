import type { AuthUser } from "@/types/auth";
type Access =
  | "staff"
  | "admin"
  | "customers.view"
  | "orders.view"
  | "orders.create"
  | "inventory.view"
  | "production.view"
  | "accounting.view"
  | "users.view"
  | "branches.view"
  | "portal.orders.view";
function item(
  id: string,
  label: string,
  permission: Access,
  route = "/app/" + id,
  availability: "ready" | "planned" | "disabled" = "planned",
) {
  return { id, label, permission, route, availability };
}
function group(
  id: string,
  label: string,
  icon: string,
  children: ReturnType<typeof item>[],
) {
  return { id, label, icon, children };
}
export const navigation = [
  group("overview", "Overview", "dashboard", [
    item("dashboard", "Dashboard", "staff", "/app/dashboard", "ready"),
  ]),
  group("sales", "Sales and CRM", "users", [
    item("customers", "Customers", "customers.view"),
    item("leads", "Leads", "customers.view"),
    item("activities", "Activities", "customers.view"),
    item("quotations", "Quotations", "orders.view"),
    item("orders", "Orders", "orders.view"),
    item("pos", "POS", "orders.create"),
  ]),
  group("products", "Product Management", "box", [
    item("catalogue", "Product Catalogue", "admin"),
    item("categories", "Categories", "admin"),
    item("variants", "Product Variants", "admin"),
    item("pricing", "Pricing", "admin"),
  ]),
  group("manufacturing", "Manufacturing", "factory", [
    item("factory", "Factory Operations", "production.view"),
    item("jobs", "Production Jobs", "production.view"),
    item("printers", "Printers", "production.view"),
    item("costing", "Cost Calculator", "production.view"),
    item("quality", "Quality Control", "production.view"),
  ]),
  group("warehouse", "Warehouse and Procurement", "warehouse", [
    item("inventory", "Inventory", "inventory.view"),
    item("filament-lots", "Filament Lots", "inventory.view"),
    item("stock-movements", "Stock Movements", "inventory.view"),
    item("suppliers", "Suppliers", "admin"),
    item("private-label", "Private-Label Management", "admin"),
    item("purchase-orders", "Purchase Orders", "admin"),
  ]),
  group("finance", "Finance", "finance", [
    item("accounts", "Accounts", "accounting.view"),
    item("invoices", "Invoices", "accounting.view"),
    item("payments", "Payments", "accounting.view"),
    item("expenses", "Expenses", "accounting.view"),
    item("gst", "GST", "accounting.view"),
    item("financial-reports", "Financial Reports", "accounting.view"),
  ]),
  group("admin", "Administration", "settings", [
    item("reports", "Reports and Analytics", "admin"),
    item("users", "Users and Roles", "users.view"),
    item("branches", "Branches and Warehouses", "branches.view"),
    item("settings", "Settings", "admin"),
  ]),
  group("external", "External Experiences", "external", [
    item("store", "Storefront", "staff", "/"),
    item("portal", "Customer Portal", "portal.orders.view", "/account"),
  ]),
];
export type Group = (typeof navigation)[number];
export function visibleGroups(user: AuthUser) {
  if (!user.is_active || user.user_type !== "staff") return [];
  return navigation
    .map((group) => ({
      ...group,
      children: group.children.filter(
        ({ permission }) =>
          permission === "staff" ||
          (permission === "admin"
            ? user.role_codes.includes("admin")
            : user.effective_permissions.includes(permission)),
      ),
    }))
    .filter((group) => group.children.length);
}
