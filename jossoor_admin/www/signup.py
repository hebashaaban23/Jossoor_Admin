import re

import frappe

no_cache = 1


def get_context(context):
	settings = frappe.get_cached_doc("Jossoor Settings")
	context.no_header = 1
	context.no_breadcrumbs = 1
	context.domain = settings.domain
	context.signup_enabled = settings.signup_enabled
	context.support_email = settings.support_email
	# Both come from the URL and are printed in the page: allow known values only.
	state = frappe.form_dict.get("state") or ""
	site = (frappe.form_dict.get("site") or "").lower()
	context.state = state if state in ("creating", "invalid") else ""
	context.site = site if re.fullmatch(r"[a-z0-9.-]{1,120}", site) else ""
	return context
