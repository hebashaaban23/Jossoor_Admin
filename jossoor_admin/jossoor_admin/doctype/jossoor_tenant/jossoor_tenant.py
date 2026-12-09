import frappe
from frappe import _
from frappe.model.document import Document

from jossoor_admin import provisioning


class JossoorTenant(Document):
	def validate(self):
		if self.is_new():
			self.subdomain = provisioning.validate_subdomain(self.subdomain)
		self.site_name = provisioning.site_name_for(self.subdomain)
		self.admin_email = (self.admin_email or "").strip().lower()

	def on_update(self):
		# A plan or trial change on a live site goes to its config right away.
		live = self.status in ("Trial", "Active", "Suspended")
		if live and (self.has_value_changed("plan") or self.has_value_changed("trial_ends_on")):
			frappe.enqueue(
				"jossoor_admin.jossoor_admin.doctype.jossoor_tenant.jossoor_tenant.apply_plan_job",
				queue="long",
				tenant=self.name,
				enqueue_after_commit=True,
			)

	def on_trash(self):
		if self.status not in ("Pending Verification", "Failed", "Archived"):
			frappe.throw(_("Archive the site before deleting this record."))


def apply_plan_job(tenant):
	provisioning.apply_plan(frappe.get_doc("Jossoor Tenant", tenant))


def _action(tenant, allowed, fn):
	frappe.only_for("System Manager")
	doc = frappe.get_doc("Jossoor Tenant", tenant)
	if doc.status not in allowed:
		frappe.throw(_("Not possible while the status is {0}").format(doc.status))
	fn(doc)
	return doc.status


@frappe.whitelist()
def provision(tenant):
	"""Start (or retry) making the site."""
	frappe.only_for("System Manager")
	doc = frappe.get_doc("Jossoor Tenant", tenant)
	if doc.status not in ("Pending Verification", "Failed"):
		frappe.throw(_("Not possible while the status is {0}").format(doc.status))
	if not doc.plan:
		doc.db_set("plan", provisioning.settings().default_plan)
	if not doc.trial_ends_on:
		doc.db_set("trial_ends_on", provisioning.new_trial_end(doc.plan))
	provisioning.enqueue_provision(doc.name)
	return "Queued"


@frappe.whitelist()
def suspend(tenant):
	return _action(tenant, ("Trial", "Active"), provisioning.suspend)


@frappe.whitelist()
def resend_welcome(tenant):
	"""For a customer who lost the e-mail or whose set-password link expired."""
	sent = []
	_action(tenant, ("Trial", "Active"), lambda doc: sent.append(provisioning.resend_welcome(doc)))
	if sent and sent[0]:
		return _("Welcome e-mail sent again with a new set-password link.")
	return _("The e-mail could not be sent. The new set-password link is in the Error Log.")


@frappe.whitelist()
def resume(tenant):
	return _action(tenant, ("Suspended",), provisioning.resume)


@frappe.whitelist()
def archive(tenant):
	frappe.only_for("System Manager")
	frappe.enqueue(
		"jossoor_admin.jossoor_admin.doctype.jossoor_tenant.jossoor_tenant.archive_job",
		queue="long",
		timeout=3600,
		tenant=tenant,
	)
	return _("Archiving started: full backup, then the site is dropped.")


def archive_job(tenant):
	doc = frappe.get_doc("Jossoor Tenant", tenant)
	if doc.status in ("Suspended", "Failed"):
		provisioning.archive(doc)
		frappe.db.commit()
