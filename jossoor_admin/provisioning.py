"""Make and manage customer sites by running bench in the bench folder.

Every command runs without a shell, with arguments as a list, so values never
reach a shell. Sub-domains are validated before they get here.
"""

import glob
import json
import os
import re
import secrets
import shutil
import subprocess

import frappe
from frappe import _
from frappe.utils import add_days, get_bench_path, now_datetime, nowdate

SUBDOMAIN_RE = re.compile(r"^[a-z][a-z0-9-]{1,28}[a-z0-9]$")
COMMAND_TIMEOUT = 15 * 60


class BenchError(Exception):
	pass


# ---------- helpers ----------


def settings():
	return frappe.get_single("Jossoor Settings")


def site_name_for(subdomain: str) -> str:
	return f"{subdomain}.{settings().domain.strip().lower()}"


def site_url(site: str) -> str:
	"""https in production; http with the dev port on a laptop (*.localhost, or *.<ip>.nip.io for phones)."""
	if site.endswith(("localhost", ".nip.io", ".sslip.io")):  # laptop, or a phone on the same Wi-Fi
		port = frappe.conf.get("webserver_port")
		return f"http://{site}:{port}" if port else f"http://{site}"
	return f"https://{site}"


def validate_subdomain(subdomain: str, exclude: str | None = None) -> str:
	"""Lower-cased sub-domain, or an error the customer can read."""
	subdomain = (subdomain or "").strip().lower()
	if not SUBDOMAIN_RE.match(subdomain) or "--" in subdomain:
		frappe.throw(
			_("Use 3 to 30 characters: lower-case English letters, digits and hyphens, starting with a letter.")
		)
	reserved = {r.strip().lower() for r in re.split(r"[,\s]+", settings().reserved_subdomains or "") if r.strip()}
	if subdomain in reserved:
		frappe.throw(_("This name is reserved. Please choose another one."))
	filters = {"subdomain": subdomain}
	if exclude:
		filters["name"] = ["!=", exclude]
	if frappe.db.exists("Jossoor Tenant", filters) or os.path.exists(_site_path(site_name_for(subdomain))):
		frappe.throw(_("This name is already taken. Please choose another one."))
	return subdomain


def _site_path(site: str) -> str:
	return os.path.join(get_bench_path(), "sites", site)


def _bench_command() -> str:
	cmd = (settings().bench_command or "bench").strip()
	found = shutil.which(cmd) or (cmd if os.path.isfile(cmd) else None)
	if not found:
		raise BenchError(f"bench command not found: {cmd}. Set Bench Command in Jossoor Settings.")
	return found


def run_bench(*args: str, secret: str | None = None) -> str:
	"""Run `bench <args>` in the bench folder and return its output. `secret` is masked in errors."""
	cmd = [_bench_command(), *args]
	result = subprocess.run(
		cmd,
		cwd=get_bench_path(),
		capture_output=True,
		text=True,
		timeout=COMMAND_TIMEOUT,
	)
	if result.returncode != 0:
		shown = " ".join(cmd)
		output = (result.stdout or "")[-3000:] + "\n" + (result.stderr or "")[-3000:]
		if secret:
			shown = shown.replace(secret, "***")
			output = output.replace(secret, "***")
		raise BenchError(f"$ {shown}\n(exit {result.returncode})\n{output}")
	return result.stdout or ""


def _common_config_path() -> str:
	return os.path.join(get_bench_path(), "sites", "common_site_config.json")


def _default_site():
	with open(_common_config_path()) as f:
		return json.load(f).get("default_site")


def _restore_default_site(value):
	"""A new site must never become the bench's default site: the dev server would then serve it for every host."""
	if _default_site() != value:
		from frappe.installer import update_site_config

		update_site_config("default_site", value or "", validate=False, site_config_path=_common_config_path())


def _db_root_password() -> str:
	password = settings().get_password("db_root_password", raise_exception=False)
	password = password or frappe.conf.get("root_password")
	if not password:
		raise BenchError("No MariaDB root password. Set DB Root Password in Jossoor Settings.")
	return password


# ---------- template ----------


@frappe.whitelist()
def refresh_template_backup():
	frappe.only_for("System Manager")
	if not settings().template_site:
		frappe.throw(_("Set the Template Site first."))
	frappe.enqueue("jossoor_admin.provisioning.take_template_backup", queue="long", timeout=COMMAND_TIMEOUT)
	return _("Backup started. The Template Backup field is filled in when it is done.")


def take_template_backup():
	site = (settings().template_site or "").strip()
	if not site:
		frappe.throw(_("Set Template Site in Jossoor Settings first."))
	run_bench("--site", site, "backup")
	backups = sorted(
		glob.glob(os.path.join(_site_path(site), "private", "backups", "*-database.sql.gz")),
		key=os.path.getmtime,
	)
	if not backups:
		raise BenchError(f"No database backup found for {site}")
	frappe.db.set_single_value("Jossoor Settings", {"template_sql": backups[-1], "template_backup_on": now_datetime()})
	frappe.db.commit()


# ---------- provisioning ----------


def enqueue_provision(tenant: str):
	frappe.db.set_value("Jossoor Tenant", tenant, {"status": "Queued", "last_error": None})
	frappe.db.commit()
	frappe.enqueue(
		"jossoor_admin.provisioning.provision",
		queue="long",
		timeout=COMMAND_TIMEOUT * 2,
		job_id=f"jossoor-provision-{tenant}",
		deduplicate=True,
		tenant=tenant,
	)


def provision(tenant: str):
	doc = frappe.get_doc("Jossoor Tenant", tenant)
	if doc.status not in ("Queued", "Failed"):
		return
	doc.db_set("status", "Provisioning")
	frappe.db.commit()
	try:
		_provision(doc)
	except Exception as e:
		frappe.db.rollback()
		doc.reload()
		doc.db_set({"status": "Failed", "last_error": str(e)[-10000:]})
		frappe.db.commit()
		frappe.log_error(title=f"Provisioning failed: {doc.site_name}")
		return
	frappe.db.commit()


def _provision(doc):
	s = settings()
	if not s.template_sql or not os.path.exists(s.template_sql):
		raise BenchError("No template backup. Press Refresh Template Backup in Jossoor Settings.")
	site = doc.site_name
	if not os.path.exists(_site_path(site)):
		root_password = _db_root_password()
		admin_password = secrets.token_urlsafe(24)
		default_before = _default_site()
		run_bench(
			"new-site", site,
			"--source-sql", s.template_sql,
			"--db-root-password", root_password,
			"--admin-password", admin_password,
			secret=root_password,
		)
		_restore_default_site(default_before)
	apply_plan(doc)
	result = _setup_tenant(doc)
	set_maintenance(site, False)
	run_bench("--site", site, "clear-cache")  # nothing cached from before the restore may survive

	doc.db_set({"status": "Trial" if doc.trial_ends_on else "Active", "provisioned_on": now_datetime()})
	frappe.db.commit()
	_send_welcome(doc, result.get("password_link"))


def resend_welcome(doc):
	"""New set-password link (the old one may have expired) and the welcome e-mail again."""
	out = run_bench(
		"--site", doc.site_name, "execute", "crm.saas.tenant_setup.password_link",
		"--kwargs", json.dumps({"admin_email": doc.admin_email}),
	)
	return _send_welcome(doc, _last_json(out).get("password_link"))


def _last_json(out: str) -> dict:
	# bench execute prints the return value as JSON on the last line.
	for line in reversed(out.strip().splitlines()):
		line = line.strip()
		if line.startswith("{"):
			return json.loads(line)
	raise BenchError(f"bench execute returned nothing:\n{out[-2000:]}")


def _setup_tenant(doc) -> dict:
	kwargs = {
		"admin_email": doc.admin_email,
		"admin_full_name": doc.admin_full_name,
		"company_name": doc.company_name,
		"phone": doc.phone,
	}
	out = run_bench("--site", doc.site_name, "execute", "crm.saas.tenant_setup.setup_tenant", "--kwargs", json.dumps(kwargs))
	return _last_json(out)


def apply_plan(doc):
	"""Write the plan limits into the customer site's config."""
	values = {"host_name": site_url(doc.site_name), "jossoor_tenant": doc.name}
	if doc.plan:
		plan = frappe.get_cached_doc("Jossoor Plan", doc.plan)
		values["jossoor_plan"] = plan.name
		values["jossoor_max_users"] = plan.max_users or 0
		values["jossoor_features"] = plan_features(plan)
	values["jossoor_trial_ends_on"] = str(doc.trial_ends_on) if doc.trial_ends_on else None
	for key, value in values.items():
		run_bench("--site", doc.site_name, "set-config", "--parse", key, json.dumps(value))


FEATURE_FIELDS = ("whatsapp_official", "facebook_leads", "advanced_reports", "mobile_app")


def plan_features(plan) -> list[str]:
	"""Feature keys the CRM checks (crm/saas/limits.py): ticked boxes plus the free-text list."""
	keys = [f for f in FEATURE_FIELDS if plan.get(f)]
	keys += [f.strip() for f in (plan.features or "").splitlines() if f.strip()]
	return sorted(set(keys))


def set_maintenance(site: str, on: bool):
	run_bench("--site", site, "set-maintenance-mode", "on" if on else "off")


def new_trial_end(plan: str | None):
	days = frappe.db.get_value("Jossoor Plan", plan, "trial_days") if plan else 0
	return add_days(nowdate(), days) if days else None


# ---------- lifecycle actions ----------


def suspend(doc):
	set_maintenance(doc.site_name, True)
	doc.db_set("status", "Suspended")


def resume(doc):
	set_maintenance(doc.site_name, False)
	doc.db_set("status", "Trial" if doc.trial_ends_on and str(doc.trial_ends_on) >= nowdate() else "Active")


def archive(doc):
	"""Full backup (database and files), then drop the site. The backup stays in the bench's archived folder."""
	site = doc.site_name
	if os.path.exists(_site_path(site)):
		run_bench("--site", site, "backup", "--with-files")
		root_password = _db_root_password()
		run_bench("drop-site", site, "--db-root-password", root_password, "--no-backup", secret=root_password)
	doc.db_set("status", "Archived")


def _send_welcome(doc, password_link: str | None):
	"""The site is ready either way; a mail problem is logged (with the link) instead of failing it."""
	try:
		_send_welcome_mail(doc, password_link)
		return True
	except Exception:
		frappe.log_error(
			title=f"Welcome e-mail not sent: {doc.site_name}",
			message=f"Set-password link for {doc.admin_email}: {password_link}\n\n{frappe.get_traceback()}",
		)
		frappe.clear_messages()
		return False


def _send_welcome_mail(doc, password_link: str | None):
	url = f"{site_url(doc.site_name)}/crm"
	frappe.sendmail(
		recipients=[doc.admin_email],
		subject=_("Your Jossoor CRM is ready"),
		template="jossoor_welcome",
		args={
			"full_name": doc.admin_full_name,
			"company_name": doc.company_name,
			"site_url": url,
			"password_link": password_link or f"{site_url(doc.site_name)}/login#forgot",
			"trial_ends_on": doc.trial_ends_on,
			"support_email": settings().support_email,
		},
		# queued: a missing or slow mail server never breaks sign-up or provisioning
	)
