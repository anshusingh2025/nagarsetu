

from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views


urlpatterns = [
    path('', views.khoj_home, name='khoj_home'),
    path('submit/', views.submit_item, name='submit_item'),
    path('item/<int:item_id>/', views.item_details, name='item_details'),
    path('my-items/', views.my_items, name='my_items'),
    path(
    'submit-claim/<int:item_id>/',
    views.submit_claim,
    name='submit_claim'
),
    path('my-claims/', views.my_claims, name='my_claims'),
    path(
    'admin-claims/',
    views.admin_claim_dashboard,
    name='admin_claim_dashboard'
),
    path(
    'update-claim/<int:claim_id>/',
    views.update_claim_status,
    name='update_claim_status'
),
    path(
    'admin-dashboard/',
    views.khoj_admin_dashboard,
    name='khoj_admin_dashboard'
),

    path(
    'admin-items/',
    views.admin_items_dashboard,
    name='admin_items_dashboard'
),

path(
    'update-item/<int:item_id>/',
    views.update_item_status,
    name='update_item_status'
),
path(
    'admin-item-details/<int:item_id>/',
    views.admin_item_details,
    name='admin_item_details'
),

path(
    'admin-edit-item/<int:item_id>/',
    views.admin_edit_item,
    name='admin_edit_item'
),

path(
    'admin-delete-item/<int:item_id>/',
    views.admin_delete_item,
    name='admin_delete_item'
),

path(
    'admin-analytics/',
    views.khoj_analytics,
    name='khoj_analytics'
),
path(
    'export-excel/',
    views.export_khoj_excel,
    name='export_khoj_excel'
),

path(
    'export-pdf/',
    views.export_khoj_pdf,
    name='export_khoj_pdf'
),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
