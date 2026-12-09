app_name = "jossoor_admin"
app_title = "Jossoor Admin"
app_publisher = "Jossoor"
app_description = "Jossoor CRM SaaS control panel"
app_email = "admin@jossoor.com"
app_license = "mit"

scheduler_events = {
	"daily": [
		"jossoor_admin.lifecycle.suspend_ended_trials",
		"jossoor_admin.lifecycle.purge_unverified_signups",
	],
}
