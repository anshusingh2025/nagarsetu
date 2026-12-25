from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('save-location/', views.save_location, name='save_location'),
    path('logout/', views.logout_view, name='logout'),
    path('government-services/', views.government_services, name='government_services'),
    path('healthcare/', views.healthcare, name='healthcare'),
    path('education/', views.education, name='education'),
    path('emergency/', views.emergency, name='emergency'),
    path('businesses/', views.businesses, name='businesses'),
    path('complaints/', views.complaints, name='complaints'),
    path('complaints/submit/', views.submit_complaint, name='submit_complaint'),
    path('my-complaints/', views.my_complaints, name='my_complaints'),
    path(
    'complaint-feedback/<int:complaint_id>/',
    views.submit_complaint_feedback,
    name='submit_complaint_feedback'
),
    path(
    'track-complaint/',
    views.track_complaint,
    name='track_complaint'
),
    path(
    'notification/read/<int:notification_id>/',
    views.mark_notification_read,
    name='mark_notification_read'
),

    path(
    'notifications/delete/<int:notification_id>/',
    views.delete_notification,
    name='delete_notification'
),
    path(
    'notifications/read-all/',
    views.mark_all_notifications_read,
    name='mark_all_notifications_read'
),

    path('admin-notifications/', views.admin_notifications, name='admin_notifications'),
    path(
    'admin-dashboard/',
    views.admin_dashboard,
    name='admin_dashboard'
),

    path(
    'admin-notifications/read/<int:notification_id>/',
    views.admin_mark_notification_read,
    name='admin_mark_notification_read'
),

path(
    'admin-notifications/read-all/',
    views.admin_mark_all_notifications_read,
    name='admin_mark_all_notifications_read'
),

path(
    'admin-notifications/delete/<int:notification_id>/',
    views.admin_delete_notification,
    name='admin_delete_notification'
),
path(
    'admin-notification-analytics/',
    views.admin_notification_analytics,
    name='admin_notification_analytics'
),

path(
    'admin-notifications/export-excel/',
    views.export_admin_notifications_excel,
    name='export_admin_notifications_excel'
),

path(
    'admin-notifications/export-pdf/',
    views.export_admin_notifications_pdf,
    name='export_admin_notifications_pdf'
),

path('admin-users/', views.admin_users, name='admin_users'),
path(
    'toggle-user-status/<int:user_id>/',
    views.toggle_user_status,
    name='toggle_user_status'
),

path('admin-activity-logs/', views.admin_activity_logs, name='admin_activity_logs'),
path('export-activity-logs-excel/', views.export_activity_logs_excel, name='export_activity_logs_excel'),
path('export-activity-logs-pdf/', views.export_activity_logs_pdf, name='export_activity_logs_pdf'),
path(
    'admin-user/<int:user_id>/',
    views.admin_user_profile,
    name='admin_user_profile'
),
path(
    'admin-complaints/',
    views.admin_complaint_management,
    name='admin_complaint_management'
),
path(
    'export-complaints-excel/',
    views.export_complaints_excel,
    name='export_complaints_excel'
),
path(
    'export-complaints-pdf/',
    views.export_complaints_pdf,
    name='export_complaints_pdf'
),
path('system-health/', views.system_health_dashboard, name='system_health_dashboard'),

path('admin-login-monitoring/', views.admin_login_monitoring, name='admin_login_monitoring'),
path('export-login-excel/', views.export_login_excel, name='export_login_excel'),
path('export-login-pdf/', views.export_login_pdf, name='export_login_pdf'),
path(
    'export-monthly-security-excel/',
    views.export_monthly_security_excel,
    name='export_monthly_security_excel'
),

path(
    'export-monthly-security-pdf/',
    views.export_monthly_security_pdf,
    name='export_monthly_security_pdf'
),
path(
    'admin-security-audit-logs/',
    views.admin_security_audit_logs,
    name='admin_security_audit_logs'
),
path(
    'department-dashboard/',
    views.department_dashboard,
    name='department_dashboard'
),
path(
    'staff-dashboard/',
    views.staff_dashboard,
    name='staff_dashboard'
),


path(
    'department-performance/',
    views.department_performance,
    name='department_performance'
),


path(
    'staff-update-progress/<int:complaint_id>/',
    views.staff_update_complaint_progress,
    name='staff_update_complaint_progress'
),
path(
    'staff-complaint-update/<uuid:complaint_id>/',
    views.update_department_complaint_status,
    name='update_department_complaint_status'
),
path(
    'department-complaints/<int:department_id>/',
    views.department_complaints,
    name='department_complaints'
),

path(
    'admin-staff-management/',
    views.admin_staff_management,
    name='admin_staff_management'
),

path(
    'admin-add-staff/',
    views.admin_add_staff,
    name='admin_add_staff'
),
path(
    'admin-edit-staff/<int:staff_id>/',
    views.admin_edit_staff,
    name='admin_edit_staff'
),
path(
    'admin-toggle-staff/<int:staff_id>/',
    views.admin_toggle_staff,
    name='admin_toggle_staff'
),

path(
    'admin-staff-details/<int:staff_id>/',
    views.admin_staff_details,
    name='admin_staff_details'
),

path(
    'admin-staff-performance/<int:staff_id>/',
    views.admin_staff_performance,
    name='admin_staff_performance'
),
path(
    'admin-staff-attendance/',
    views.admin_staff_attendance,
    name='admin_staff_attendance'
),

path(
    'admin-staff-attendance-history/',
    views.admin_staff_attendance_history,
    name='admin_staff_attendance_history'
),
path(
    'export-staff-attendance-excel/',
    views.export_staff_attendance_excel,
    name='export_staff_attendance_excel'
),
path(
    'export-staff-attendance-pdf/',
    views.export_staff_attendance_pdf,
    name='export_staff_attendance_pdf'
),

path(
    'admin-staff-monthly-analytics/',
    views.admin_staff_monthly_analytics,
    name='admin_staff_monthly_analytics'
),

path(
    'export-monthly-attendance-excel/',
    views.export_monthly_attendance_excel,
    name='export_monthly_attendance_excel'
),

path(
    'export-monthly-attendance-pdf/',
    views.export_monthly_attendance_pdf,
    name='export_monthly_attendance_pdf'
),

path(
    'admin-staff-attendance-calendar/',
    views.admin_staff_attendance_calendar,
    name='admin_staff_attendance_calendar'
),

path(
    'escalate-complaint/<uuid:complaint_id>/',
    views.escalate_complaint,
    name='escalate_complaint'
),

path(
    'my-escalations/',
    views.my_escalations,
    name='my_escalations'
),

path(
    'staff-escalations/',
    views.staff_escalations,
    name='staff_escalations'
),

path(
    'admin-assign-complaint/',
    views.admin_assign_complaint,
    name='admin_assign_complaint'
),


path(
    'export-department-excel/',
    views.export_department_performance_excel,
    name='export_department_performance_excel'
),

path(
    'export-department-pdf/',
    views.export_department_performance_pdf,
    name='export_department_performance_pdf'
),
path('discovery/', views.discovery, name='discovery'),
path('about/', views.about, name='about'),
path('contact/', views.contact, name='contact'),
path(
    'admin-contact-messages/',
    views.admin_contact_messages,
    name='admin_contact_messages'
),
path(
    'admin-contact-messages/read/<int:message_id>/',
    views.mark_contact_message_read,
    name='mark_contact_message_read'
),

path(
    'admin-contact-messages/delete/<int:message_id>/',
    views.delete_contact_message,
    name='delete_contact_message'
),

]
