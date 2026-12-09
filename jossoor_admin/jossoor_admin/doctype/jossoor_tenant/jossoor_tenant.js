const TENANT_API = "jossoor_admin.jossoor_admin.doctype.jossoor_tenant.jossoor_tenant";

frappe.ui.form.on("Jossoor Tenant", {
	refresh(frm) {
		frm.add_custom_button(__("User Guide"), () => window.open("/jossoor-guide", "_blank"), __("Help"));
		if (frm.is_new()) return;
		const status = frm.doc.status;
		const run = (method, confirmText) => {
			const go = () =>
				frappe.call(`${TENANT_API}.${method}`, { tenant: frm.doc.name }).then((r) => {
					if (r.message) frappe.show_alert({ message: __(r.message), indicator: "blue" });
					frm.reload_doc();
				});
			confirmText ? frappe.confirm(confirmText, go) : go();
		};

		if (["Pending Verification", "Failed"].includes(status)) {
			frm.add_custom_button(status === "Failed" ? __("Retry") : __("Create Site"), () => run("provision"));
		}
		if (["Trial", "Active"].includes(status)) {
			frm.add_custom_button(__("Open Site"), () => window.open(`//${frm.doc.site_name}/crm`, "_blank"));
			frm.add_custom_button(__("Resend Welcome E-mail"), () => run("resend_welcome"), __("Actions"));
			frm.add_custom_button(__("Suspend"), () => run("suspend", __("Put this site in maintenance mode?")), __("Actions"));
		}
		if (status === "Suspended") {
			frm.add_custom_button(__("Resume"), () => run("resume"));
		}
		if (["Suspended", "Failed"].includes(status)) {
			frm.add_custom_button(
				__("Archive"),
				() => run("archive", __("Take a full backup and DROP this site? This cannot be undone from here.")),
				__("Actions")
			);
		}
	},
});
