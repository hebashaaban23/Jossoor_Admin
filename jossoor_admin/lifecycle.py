"""Daily jobs on the admin site."""

import frappe
from frappe.utils import add_days, nowdate

from jossoor_admin import provisioning


def suspend_ended_trials():
	"""Trials whose end date has passed: put the site in maintenance mode."""
	for name in frappe.get_all(
		"Jossoor Tenant", filters={"status": "Trial", "trial_ends_on": ["<", nowdate()]}, pluck="name"
	):
		doc = frappe.get_doc("Jossoor Tenant", name)
		try:
			provisioning.suspend(doc)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Could not suspend {doc.site_name}")


def purge_unverified_signups():
	"""Sign-ups that never confirmed their e-mail in 7 days free their sub-domain."""
	for name in frappe.get_all(
		"Jossoor Tenant",
		filters={"status": "Pending Verification", "creation": ["<", add_days(nowdate(), -7)]},
		pluck="name",
	):
		frappe.delete_doc("Jossoor Tenant", name, ignore_permissions=True)
	frappe.db.commit()
