"""Public sign-up: guests can call these, so every input is checked and calls are rate-limited."""

import secrets

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_to_date, get_datetime, now_datetime, validate_email_address

from jossoor_admin import provisioning

TOKEN_HOURS = 48


def _signup_open():
	if not provisioning.settings().signup_enabled:
		frappe.throw(_("Sign-up is closed at the moment."), frappe.PermissionError)


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
@rate_limit(limit=60, seconds=60 * 60)
def check_subdomain(subdomain: str):
	"""Live check for the sign-up form. Never raises: returns ok and a message."""
	try:
		value = provisioning.validate_subdomain(subdomain)
	except frappe.ValidationError as e:
		frappe.clear_messages()
		return {"ok": False, "message": str(e)}
	return {"ok": True, "site": provisioning.site_name_for(value)}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def signup(company_name: str, subdomain: str, full_name: str, email: str, phone: str | None = None, website: str | None = None):
	"""The /signup page: records the sign-up and e-mails a confirmation link. The site is made only after the click."""
	_signup_open()
	if website:  # honeypot field, hidden from people; bots fill it in
		return {"ok": True}
	return _create_signup(company_name, subdomain, full_name, email, phone, signup_ip=frappe.local.request_ip)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=300, seconds=60 * 60)  # per IP: the website server's own
def website_signup(
	company_name: str,
	subdomain: str,
	full_name: str,
	email: str,
	phone: str | None = None,
	plan: str | None = None,
	client_ip: str | None = None,
):
	"""For the jossoor.com website's server: the same sign-up, authenticated by the X-Jossoor-Key header.

	Answers JSON either way: {"ok": true} or HTTP 400 with {"ok": false, "message": "..."}.
	"""
	_check_website_key()
	_signup_open()
	try:
		return _create_signup(
			company_name, subdomain, full_name, email, phone,
			plan=_active_plan(plan),
			signup_ip=(client_ip or "")[:45] or frappe.local.request_ip,
		)
	except frappe.ValidationError as e:
		frappe.db.rollback()
		frappe.clear_messages()
		frappe.local.response.http_status_code = 400
		return {"ok": False, "message": str(e)}


def _check_website_key():
	import hmac

	expected = provisioning.settings().get_password("website_api_key", raise_exception=False) or ""
	sent = frappe.get_request_header("X-Jossoor-Key") or ""
	if not expected or not hmac.compare_digest(expected, sent):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _active_plan(plan):
	"""A plan the website names (its pricing page), if it exists and is active; else the default plan."""
	if plan and frappe.db.get_value("Jossoor Plan", plan, "is_active"):
		return plan
	return provisioning.settings().default_plan


def _create_signup(company_name, subdomain, full_name, email, phone=None, plan=None, signup_ip=None):
	company_name = (company_name or "").strip()[:140]
	full_name = (full_name or "").strip()[:140]
	email = (email or "").strip().lower()
	if not company_name or not full_name:
		frappe.throw(_("Please fill in all the fields."))
	if not validate_email_address(email):
		frappe.throw(_("Please enter a valid e-mail address."))
	if frappe.db.exists("Jossoor Tenant", {"admin_email": email, "status": ["!=", "Archived"]}):
		frappe.throw(_("This e-mail address already has a Jossoor CRM. Please sign in, or contact support."))

	token = secrets.token_urlsafe(32)
	doc = frappe.get_doc(
		{
			"doctype": "Jossoor Tenant",
			"subdomain": subdomain,
			"company_name": company_name,
			"admin_full_name": full_name,
			"admin_email": email,
			"phone": (phone or "").strip()[:30] or None,
			"status": "Pending Verification",
			"plan": plan or provisioning.settings().default_plan,
			"signup_ip": signup_ip,
			"verification_token": token,
			"token_expires_on": add_to_date(now_datetime(), hours=TOKEN_HOURS),
		}
	)
	doc.insert(ignore_permissions=True)

	link = frappe.utils.get_url(f"/api/method/jossoor_admin.signup.verify?token={token}")
	try:
		frappe.sendmail(
			recipients=[email],
			subject=_("Confirm your e-mail to create your Jossoor CRM"),
			template="jossoor_verify",
			args={"full_name": full_name, "company_name": company_name, "link": link, "hours": TOKEN_HOURS},
		)
	except frappe.OutgoingEmailError:
		if not frappe.conf.developer_mode:
			raise
		frappe.clear_messages()
		# A laptop without an Email Account: hand the link back so sign-up can be tested.
		return {"ok": True, "dev_verify_link": link}
	return {"ok": True}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=20, seconds=60 * 60)
def verify(token: str):
	"""The link in the confirmation e-mail. Starts making the site, then shows the status page."""
	name = frappe.db.get_value(
		"Jossoor Tenant",
		{"verification_token": token or "-", "status": "Pending Verification"},
		["name", "token_expires_on"],
		as_dict=True,
	) if token else None

	if not name or get_datetime(name.token_expires_on) < now_datetime():
		_redirect("/signup?state=invalid")
		return

	doc = frappe.get_doc("Jossoor Tenant", name.name)
	doc.db_set(
		{
			"verification_token": None,
			"token_expires_on": None,
			"trial_ends_on": provisioning.new_trial_end(doc.plan),
		}
	)
	provisioning.enqueue_provision(doc.name)
	_redirect(f"/signup?state=creating&site={doc.site_name}")


def _redirect(location):
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = location


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=300, seconds=60 * 60)
def provision_status(site: str):
	"""Polled by the page shown after the confirmation link. Only the status, nothing else."""
	status = frappe.db.get_value("Jossoor Tenant", {"site_name": (site or "").strip().lower()}, "status")
	if status in ("Queued", "Provisioning"):
		return {"status": "creating"}
	if status in ("Trial", "Active"):
		return {"status": "ready", "url": f"{provisioning.site_url(site)}/crm"}
	if status == "Failed":
		return {"status": "failed"}
	return {"status": "unknown"}
