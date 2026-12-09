import os

import frappe
from frappe.utils import md_to_html

no_cache = 1


def get_context(context):
	# The guide describes internals (keys, commands): the team only.
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/jossoor-guide"
		raise frappe.Redirect
	frappe.only_for("System Manager")

	path = os.path.join(frappe.get_app_path("jossoor_admin"), "..", "docs", "user_guide.md")
	with open(path, encoding="utf-8") as f:
		context.guide_html = md_to_html(f.read())
	context.no_header = 1
	context.no_breadcrumbs = 1
	return context
