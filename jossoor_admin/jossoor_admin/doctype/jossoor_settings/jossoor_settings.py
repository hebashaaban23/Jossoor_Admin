import re

import frappe
from frappe import _
from frappe.model.document import Document


class JossoorSettings(Document):
	def validate(self):
		self.domain = (self.domain or "").strip().lower().strip(".")
		if not re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)*$", self.domain):
			frappe.throw(_("Domain must look like jossoor.com"))
		if self.template_site:
			self.template_site = self.template_site.strip()
