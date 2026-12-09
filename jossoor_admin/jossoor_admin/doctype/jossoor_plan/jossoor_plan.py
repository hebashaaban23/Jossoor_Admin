import frappe
from frappe import _
from frappe.model.document import Document


class JossoorPlan(Document):
	def validate(self):
		if (self.max_users or 0) < 1:
			frappe.throw(_("Max Users must be at least 1"))
		if (self.trial_days or 0) < 0:
			frappe.throw(_("Trial Days cannot be negative"))

	def on_update(self):
		# Limits and features of live sites on this plan follow the plan.
		for tenant in frappe.get_all(
			"Jossoor Tenant", filters={"plan": self.name, "status": ["in", ["Trial", "Active", "Suspended"]]}, pluck="name"
		):
			frappe.enqueue(
				"jossoor_admin.jossoor_admin.doctype.jossoor_tenant.jossoor_tenant.apply_plan_job",
				queue="long",
				tenant=tenant,
				enqueue_after_commit=True,
			)
