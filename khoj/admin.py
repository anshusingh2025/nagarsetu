
from django.contrib import admin
from .models import LostFoundItem, ItemClaim
from core.models import Notification


@admin.register(LostFoundItem)
class LostFoundItemAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'item_type',
        'category',
        'location',
        'user',
        'status',
        'created_at',
    )

    list_filter = ('item_type', 'category', 'status')

    search_fields = (
        'title',
        'description',
        'location',
        'contact_mobile',
    )

    list_per_page = 20

    actions = ['approve_items', 'reject_items']

    @admin.action(description='Approve selected items')
    def approve_items(self, request, queryset):
        queryset.update(status='Approved')

    @admin.action(description='Reject selected items')
    def reject_items(self, request, queryset):
        queryset.update(status='Closed')


@admin.register(ItemClaim)
class ItemClaimAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'item',
        'claimant',
        'status',
        'created_at',
    )

    list_filter = ('status', 'created_at')

    search_fields = (
        'item__title',
        'claimant__username',
        'message',
    )

    list_per_page = 20

    actions = ['approve_claims', 'reject_claims']

    @admin.action(description='Approve selected claims')
    def approve_claims(self, request, queryset):
        for claim in queryset:
            if claim.status != 'Approved':
                claim.status = 'Approved'
                claim.save()

                Notification.objects.create(
                    user=claim.claimant,
                    complaint=None,
                    message=f"Your claim for '{claim.item.title}' has been approved."
                )

    @admin.action(description='Reject selected claims')
    def reject_claims(self, request, queryset):
        for claim in queryset:
            if claim.status != 'Rejected':
                claim.status = 'Rejected'
                claim.save()

                Notification.objects.create(
                    user=claim.claimant,
                    complaint=None,
                    message=f"Your claim for '{claim.item.title}' has been rejected."
                )
