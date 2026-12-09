# Jossoor Admin

The full user guide (Arabic) is in [docs/user_guide.md](docs/user_guide.md), and on the admin site at `/jossoor-guide` (System Manager only).

The control panel for Jossoor CRM as a SaaS. It runs on its own site in the same
bench as the customer sites (for example `admin.jossoor.com`).

## What it does

1. A customer signs up at `/signup` (company, sub-domain, name, e-mail).
2. The customer confirms the e-mail address from a link.
3. A background job makes the customer site `<subdomain>.<domain>` from the
   template site's latest backup, sets the plan limits in its site config and
   makes the customer's administrator user.
4. The customer gets an e-mail with a link to set the password.
5. Every day, trials that ended are suspended (maintenance mode on the site).

## Install

```bash
bench pip install -e apps/jossoor_admin
echo jossoor_admin >> sites/apps.txt
bench new-site admin.localhost --install-app jossoor_admin
```

Then open **Jossoor Settings** on the admin site and fill in:

- **Domain**: `jossoor.com` (or `localhost` on a laptop: sites become `acme.localhost`).
- **Template Site**: a site with Jossoor CRM installed and set up the way every
  new customer should start. Press **Refresh Template Backup** after each change.
- **Default Plan**: the plan new sign-ups get (with its trial days).
- **DB Root Password**: MariaDB root password, used by `bench new-site`.

The background worker must run as the user that owns the bench, with `bench`
on its `PATH` (or set **Bench Command** to the full path).

## Commands it runs

All commands run in the bench folder, without a shell:

| Action | Command |
|---|---|
| Template backup | `bench --site <template> backup` |
| New customer site | `bench new-site <site> --source-sql <backup> --db-root-password ... --admin-password <random>` |
| Customer setup | `bench --site <site> execute crm.saas.tenant_setup.setup_tenant --kwargs ...` |
| Plan limits | `bench --site <site> set-config <key> <value>` |
| Suspend / resume | `bench --site <site> set-maintenance-mode on/off` |
| Archive | `bench --site <site> backup --with-files` then `bench drop-site <site> --no-backup` |
# Jossoor_Admin
