"""Granular permission definitions and default RBAC role mappings."""

from __future__ import annotations

PERMISSION_DEFINITIONS: list[dict[str, str]] = [
    # Identity & Access Control
    {
        "code": "users.view",
        "name": "View Users",
        "module": "identity",
        "description": "View user accounts and branch assignments.",
    },
    {
        "code": "users.create",
        "name": "Create Users",
        "module": "identity",
        "description": "Create new staff or customer user accounts.",
    },
    {
        "code": "users.update",
        "name": "Update Users",
        "module": "identity",
        "description": "Modify user profiles, active status, and role assignments.",
    },
    {
        "code": "roles.view",
        "name": "View Roles",
        "module": "identity",
        "description": "Inspect RBAC roles and permission definitions.",
    },
    {
        "code": "roles.manage",
        "name": "Manage Roles",
        "module": "identity",
        "description": "Create, update, and assign RBAC roles and permissions.",
    },
    # Organizations & Branches
    {
        "code": "organizations.view",
        "name": "View Organization",
        "module": "organizations",
        "description": "View organization profile and legal/tax configuration.",
    },
    {
        "code": "organizations.manage",
        "name": "Manage Organization",
        "module": "organizations",
        "description": "Create or update organization profile settings.",
    },
    {
        "code": "branches.view",
        "name": "View Branches",
        "module": "organizations",
        "description": "View company branches and facility capabilities.",
    },
    {
        "code": "branches.manage",
        "name": "Manage Branches",
        "module": "organizations",
        "description": "Create, update, and activate/deactivate branches.",
    },
    # CRM / Customers
    {
        "code": "customers.view",
        "name": "View Customers",
        "module": "crm",
        "description": "View customer accounts and contact records.",
    },
    {
        "code": "customers.create",
        "name": "Create Customers",
        "module": "crm",
        "description": "Create new B2B and retail customer records.",
    },
    {
        "code": "customers.update",
        "name": "Update Customers",
        "module": "crm",
        "description": "Update customer records and credit terms.",
    },
    # Sales / Orders
    {
        "code": "orders.view",
        "name": "View Orders",
        "module": "sales",
        "description": "View online, wholesale, retail, and custom print orders.",
    },
    {
        "code": "orders.create",
        "name": "Create Orders",
        "module": "sales",
        "description": "Create quotes and sales orders.",
    },
    {
        "code": "orders.approve",
        "name": "Approve Orders",
        "module": "sales",
        "description": "Approve orders for production and fulfillment.",
    },
    # Inventory / Warehouses
    {
        "code": "inventory.view",
        "name": "View Inventory",
        "module": "inventory",
        "description": "View filament, resin, spare parts, and stock balances.",
    },
    {
        "code": "inventory.adjust",
        "name": "Adjust Inventory",
        "module": "inventory",
        "description": "Record stock movements, adjustments, and transfers.",
    },
    # Manufacturing / Print Operations
    {
        "code": "production.view",
        "name": "View Production",
        "module": "manufacturing",
        "description": "View print jobs, printer queues, and QC status.",
    },
    {
        "code": "production.manage",
        "name": "Manage Production",
        "module": "manufacturing",
        "description": "Schedule print runs, assign printers, and record QC.",
    },
    # Accounting / Finance
    {
        "code": "accounting.view",
        "name": "View Accounting",
        "module": "accounting",
        "description": "View ledgers, invoices, GST summaries, and payments.",
    },
    {
        "code": "accounting.manage",
        "name": "Manage Accounting",
        "module": "accounting",
        "description": "Post journal entries, reconcile payments, and manage GST.",
    },
    # Customer Portal Self-Service
    {
        "code": "portal.orders.view",
        "name": "View Own Orders",
        "module": "portal",
        "description": "Customer portal access to track own orders.",
    },
    {
        "code": "portal.orders.create",
        "name": "Place Portal Orders",
        "module": "portal",
        "description": "Customer portal access to submit orders and quote requests.",
    },
    {
        "code": "portal.invoices.view",
        "name": "View Own Invoices",
        "module": "portal",
        "description": "Customer portal access to download own invoices.",
    },
]

ALL_PERMISSION_CODES = [item["code"] for item in PERMISSION_DEFINITIONS]

DEFAULT_ROLES: list[dict[str, object]] = [
    {
        "code": "admin",
        "name": "Admin",
        "description": "Full platform administrator with access to all ERP modules and RBAC management.",
        "permission_codes": ALL_PERMISSION_CODES,
    },
    {
        "code": "sales",
        "name": "Sales",
        "description": "Manages customers, quotes, online/wholesale/custom orders, and order approvals.",
        "permission_codes": [
            "organizations.view",
            "branches.view",
            "customers.view",
            "customers.create",
            "customers.update",
            "orders.view",
            "orders.create",
            "orders.approve",
            "inventory.view",
        ],
    },
    {
        "code": "factory_operations",
        "name": "Factory Operations",
        "description": "Operates 3D printers, print farms, manufacturing jobs, and quality control.",
        "permission_codes": [
            "organizations.view",
            "branches.view",
            "orders.view",
            "inventory.view",
            "production.view",
            "production.manage",
        ],
    },
    {
        "code": "warehouse_management",
        "name": "Warehouse Management",
        "description": "Manages material stock, branch warehouses, stock movements, and dispatch.",
        "permission_codes": [
            "organizations.view",
            "branches.view",
            "orders.view",
            "inventory.view",
            "inventory.adjust",
            "production.view",
        ],
    },
    {
        "code": "accounts",
        "name": "Accounts",
        "description": "Manages invoicing, double-entry accounting, payments, and GST compliance.",
        "permission_codes": [
            "organizations.view",
            "branches.view",
            "customers.view",
            "orders.view",
            "accounting.view",
            "accounting.manage",
        ],
    },
    {
        "code": "customer",
        "name": "Customer",
        "description": "Customer portal access for tracking orders, quotes, and invoices.",
        "permission_codes": [
            "portal.orders.view",
            "portal.orders.create",
            "portal.invoices.view",
        ],
    },
]
