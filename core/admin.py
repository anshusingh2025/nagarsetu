
from django.contrib import admin
from .models import Complaint, Notification, Department, DepartmentStaff
from .models import StaffAttendance, ComplaintEscalation



@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'mobile',
        'category',
        'title',
        'status',
        'created_at'
    )

    list_filter = ('category', 'status', 'created_at')
    search_fields = ('full_name', 'mobile', 'title', 'location')
    readonly_fields = ('complaint_id', 'created_at')

    def save_model(self, request, obj, form, change):
        old_status = None

        if change:
            old_status = Complaint.objects.get(pk=obj.pk).status

        super().save_model(request, obj, form, change)

        if change and old_status != obj.status:
            Notification.objects.create(
                user=obj.user,
                complaint=obj,
                message=f"Your complaint '{obj.title}' status is now {obj.status}."
            )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = ('user', 'message', 'is_read', 'created_at')

    list_filter = ('is_read', 'created_at')

    search_fields = ('user__username', 'message')



# DEPARTMENT ADMIN
@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):

    list_display = ('name', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name',)


# DEPARTMENT STAFF ADMIN
@admin.register(DepartmentStaff)
class DepartmentStaffAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'department',
        'designation',
        'created_at'
    )

    list_filter = ('department', 'created_at')

    search_fields = (
        'user__username',
        'user__email',
        'designation'
    )

@admin.register(StaffAttendance)
class StaffAttendanceAdmin(admin.ModelAdmin):

    list_display = ('staff', 'date', 'status')
    list_filter = ('status', 'date')
    search_fields = ('staff__user__username',)
    ordering = ('-date',)

@admin.register(ComplaintEscalation)
class ComplaintEscalationAdmin(admin.ModelAdmin):

    list_display = (
        'complaint',
        'escalated_by',
        'escalated_to',
        'status',
        'created_at',
    )

    list_filter = ('status', 'created_at')

    search_fields = (
        'complaint__title',
        'escalated_by__username',
        'reason',
    )
