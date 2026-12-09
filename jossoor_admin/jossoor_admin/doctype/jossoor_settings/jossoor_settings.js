frappe.ui.form.on("Jossoor Settings", {
	refresh(frm) {
		frm.add_custom_button(__("User Guide"), () => window.open("/jossoor-guide", "_blank"));
		frm.add_custom_button(__("Refresh Template Backup"), () => {
			frappe.call("jossoor_admin.provisioning.refresh_template_backup").then((r) => {
				frappe.show_alert({ message: r.message, indicator: "blue" });
			});
		});
	},
});
