
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import LostFoundItem, ItemClaim
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from core.models import Notification
from django.contrib import messages
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from io import BytesIO
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import landscape
from difflib import SequenceMatcher




@login_required
def khoj_home(request):
    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '').strip()
    location = request.GET.get('location', '').strip()

    lost_items = LostFoundItem.objects.filter(
        item_type='Lost',
        status='Approved'
    )

    found_items = LostFoundItem.objects.filter(
        item_type='Found',
        status='Approved'
    )

    if search:
        def spelling_match(item):
            title = (item.title or '').lower()
            description = (item.description or '').lower()

            search_words = search.lower().split()
            item_words = (title + ' ' + description).split()

            return (
                search.lower() in title
                or search.lower() in description
                or all(
                    any(
                        SequenceMatcher(None, word, item_word).ratio() >= 0.70
                        for item_word in item_words
                    )
                    for word in search_words
                )
            )

        lost_ids = [
            item.id for item in lost_items
            if spelling_match(item)
        ]

        found_ids = [
            item.id for item in found_items
            if spelling_match(item)
        ]

        lost_items = lost_items.filter(id__in=lost_ids)
        found_items = found_items.filter(id__in=found_ids)

    if category:
        lost_items = lost_items.filter(category__icontains=category)
        found_items = found_items.filter(category__icontains=category)

    if location:
        lost_items = lost_items.filter(location__icontains=location)
        found_items = found_items.filter(location__icontains=location)



    return render(request, 'khoj/home.html', {
        'lost_items': lost_items.order_by('-created_at'),
        'found_items': found_items.order_by('-created_at'),
        'search': search,
        'selected_category': category,
        'selected_location': location,

    })

@login_required
def submit_item(request):

    if request.method == 'POST':

        item = LostFoundItem.objects.create(
            user=request.user,
            item_type=request.POST.get('item_type'),
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            category=request.POST.get('category'),
            location=request.POST.get('location'),
            date_lost_found=request.POST.get('date_lost_found'),
            image=request.FILES.get('image'),
            contact_mobile=request.POST.get('contact_mobile'),
            status='Pending'
        )

        messages.success(
            request,
            'Your item report submitted successfully!'
        )

        return redirect('khoj_home')

    return render(request, 'khoj/submit_item.html')

@login_required
def item_details(request, item_id):

    item = LostFoundItem.objects.filter(
        id=item_id,
        status='Approved'
    ).first()

    if not item:
        messages.error(request, 'Item not found!')
        return redirect('khoj_home')

    return render(request, 'khoj/item_details.html', {
        'item': item
    })

@login_required
def my_items(request):
    items = LostFoundItem.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'khoj/my_items.html', {
        'items': items
    })



@login_required
def submit_claim(request, item_id):

    item = get_object_or_404(
        LostFoundItem,
        id=item_id,
        status='Approved'
    )

    if item.user == request.user and not request.user.is_staff:
        messages.error(request, "You cannot claim your own item.")
        return redirect('item_details', item_id=item.id)

    if request.method == 'POST':

        message = request.POST.get('message', '').strip()

        if not message:
            messages.error(request, "Please enter your claim message.")

        elif ItemClaim.objects.filter(
            item=item,
            claimant=request.user
        ).exists():
            messages.warning(request, "You have already submitted a claim.")

        else:
            ItemClaim.objects.create(
                item=item,
                claimant=request.user,
                message=message
            )

            messages.success(
                request,
                "Claim request submitted successfully!"
            )

            return redirect('item_details', item_id=item.id)

    return render(request, 'khoj/submit_claim.html', {
        'item': item
    })


@login_required
def my_claims(request):

    claims = ItemClaim.objects.filter(
        claimant=request.user
    ).select_related('item').order_by('-created_at')

    return render(request, 'khoj/my_claims.html', {
        'claims': claims
    })

@staff_member_required
def admin_claim_dashboard(request):

    claims = ItemClaim.objects.select_related(
        'item', 'claimant'
    ).order_by('-created_at')

    status = request.GET.get('status', '')

    if status in ['Pending', 'Approved', 'Rejected']:
        claims = claims.filter(status=status)

    total_claims = ItemClaim.objects.count()
    pending_claims = ItemClaim.objects.filter(status='Pending').count()
    approved_claims = ItemClaim.objects.filter(status='Approved').count()
    rejected_claims = ItemClaim.objects.filter(status='Rejected').count()

    context = {
        'claims': claims,
        'total_claims': total_claims,
        'pending_claims': pending_claims,
        'approved_claims': approved_claims,
        'rejected_claims': rejected_claims,
        'selected_status': status,
    }

    return render(
        request,
        'khoj/admin_claim_dashboard.html',
        context
    )

@staff_member_required
@require_POST
def update_claim_status(request, claim_id):

    claim = get_object_or_404(ItemClaim, id=claim_id)

    new_status = request.POST.get('status')

    if claim.status != 'Pending':
        messages.warning(request, "This claim has already been processed.")

    elif new_status in ['Approved', 'Rejected']:

        claim.status = new_status
        claim.save()

        Notification.objects.create(
            user=claim.claimant,
            complaint=None,
            message=f"Your claim for '{claim.item.title}' has been {new_status.lower()}."
        )

        messages.success(
            request,
            f"Claim #{claim.id} has been {new_status.lower()} successfully."
        )

    else:
        messages.error(request, "Invalid claim status.")

    return redirect('admin_claim_dashboard')



@staff_member_required
def admin_items_dashboard(request):

    items = LostFoundItem.objects.select_related(
        'user'
    ).order_by('-created_at')

    # Get filter values
    status = request.GET.get('status', '').strip()
    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '').strip()
    location = request.GET.get('location', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    # Status filter
    if status in ['Pending', 'Approved', 'Claimed', 'Closed']:
        items = items.filter(status=status)

    # Category filter
    if category:
        items = items.filter(category=category)

    # Location filter
    if location:
        items = items.filter(location__icontains=location)

    # Date filters
    if date_from:
        items = items.filter(date_lost_found__gte=date_from)

    if date_to:
        items = items.filter(date_lost_found__lte=date_to)

           # Smart spelling-tolerant search
    if search:
        matched_ids = []
        search_words = search.lower().split()

        for item in items:
            title = (item.title or '').lower()
            description = (item.description or '').lower()

            title_words = title.split()
            description_words = description.split()

            title_similarity = SequenceMatcher(
                None, search.lower(), title
            ).ratio()

            description_similarity = SequenceMatcher(
                None, search.lower(), description
            ).ratio()

            title_word_match = all(
                any(
                    SequenceMatcher(None, word, title_word).ratio() >= 0.70
                    for title_word in title_words
                )
                for word in search_words
            )

            description_word_match = all(
                any(
                    SequenceMatcher(None, word, desc_word).ratio() >= 0.70
                    for desc_word in description_words
                )
                for word in search_words
            )

            if (
                search.lower() in title
                or search.lower() in description
                or title_similarity >= 0.70
                or description_similarity >= 0.70
                or title_word_match
                or description_word_match
            ):
                matched_ids.append(item.id)

        items = items.filter(id__in=matched_ids)
    context = {
        'items': items,

        'total_items': LostFoundItem.objects.count(),
        'lost_items': LostFoundItem.objects.filter(item_type='Lost').count(),
        'found_items': LostFoundItem.objects.filter(item_type='Found').count(),
        'pending_items': LostFoundItem.objects.filter(status='Pending').count(),
        'approved_items': LostFoundItem.objects.filter(status='Approved').count(),

        'selected_status': status,
        'search': search,
        'selected_category': category,
        'selected_location': location,
        'date_from': date_from,
        'date_to': date_to,

        'categories': LostFoundItem.objects.values_list(
            'category', flat=True
        ).distinct(),

        'locations': LostFoundItem.objects.values_list(
            'location', flat=True
        ).distinct(),
    }

    return render(
        request,
        'khoj/admin_items.html',
        context
    )


@staff_member_required
def khoj_admin_dashboard(request):

    total_items = LostFoundItem.objects.count()

    lost_items = LostFoundItem.objects.filter(
        item_type='Lost'
    ).count()

    found_items = LostFoundItem.objects.filter(
        item_type='Found'
    ).count()

    pending_items = LostFoundItem.objects.filter(
        status='Pending'
    ).count()

    approved_items = LostFoundItem.objects.filter(
        status='Approved'
    ).count()

    recent_items = LostFoundItem.objects.select_related(
        'user'
    ).order_by('-created_at')[:5]

    context = {
        'total_items': total_items,
        'lost_items': lost_items,
        'found_items': found_items,
        'pending_items': pending_items,
        'approved_items': approved_items,
        'recent_items': recent_items,
    }

    return render(
        request,
        'khoj/admin_dashboard.html',
        context
    )

@staff_member_required
def khoj_admin_dashboard(request):

    total_items = LostFoundItem.objects.count()

    total_lost = LostFoundItem.objects.filter(
        item_type='Lost'
    ).count()

    total_found = LostFoundItem.objects.filter(
        item_type='Found'
    ).count()

    pending_items = LostFoundItem.objects.filter(
        status='Pending'
    ).count()

    approved_items = LostFoundItem.objects.filter(
        status='Approved'
    ).count()

    total_claims = ItemClaim.objects.count()

    pending_claims = ItemClaim.objects.filter(
        status='Pending'
    ).count()

    recent_items = LostFoundItem.objects.select_related(
        'user'
    ).order_by('-created_at')[:5]

    context = {
        'total_items': total_items,
        'total_lost': total_lost,
        'total_found': total_found,
        'pending_items': pending_items,
        'approved_items': approved_items,
        'total_claims': total_claims,
        'pending_claims': pending_claims,
        'recent_items': recent_items,
    }

    return render(
        request,
        'khoj/admin_dashboard.html',
        context
    )




@staff_member_required
@require_POST
def update_item_status(request, item_id):

    item = get_object_or_404(LostFoundItem, id=item_id)

    new_status = request.POST.get('status')

    if item.status != 'Pending':
        messages.warning(request, "This item has already been processed.")

    elif new_status in ['Approved', 'Closed']:

        item.status = new_status
        item.save()

        message = (
            f"Your item '{item.title}' has been approved."
            if new_status == 'Approved'
            else f"Your item '{item.title}' has been rejected."
        )

        Notification.objects.create(
            user=item.user,
            complaint=None,
            message=message
        )

        messages.success(
            request,
            f"Item has been {new_status.lower()} successfully."
        )

    else:
        messages.error(request, "Invalid item status.")

    return redirect('admin_items_dashboard')
@staff_member_required
def admin_item_details(request, item_id):
    item = get_object_or_404(
        LostFoundItem.objects.select_related('user'),
        id=item_id
    )

    return render(
        request,
        'khoj/admin_item_details.html',
        {'item': item}
    )


@staff_member_required
def admin_edit_item(request, item_id):
    item = get_object_or_404(LostFoundItem, id=item_id)

    if request.method == 'POST':
        item.title = request.POST.get('title', '').strip()
        item.item_type = request.POST.get('item_type', '')
        item.category = request.POST.get('category', '').strip()
        item.location = request.POST.get('location', '').strip()
        item.date_lost_found = request.POST.get('date_lost_found', '')
        item.contact_mobile = request.POST.get('contact_mobile', '').strip()
        item.description = request.POST.get('description', '').strip()

        if item.item_type not in ['Lost', 'Found']:
            messages.error(request, "Invalid item type.")
        elif not all([
            item.title,
            item.category,
            item.location,
            item.date_lost_found,
            item.contact_mobile
        ]):
            messages.error(request, "Please fill all required fields.")
        else:
            item.save()
            messages.success(request, "Item updated successfully!")
            return redirect('admin_item_details', item_id=item.id)

    return render(
        request,
        'khoj/admin_edit_item.html',
        {'item': item}
    )


@staff_member_required
@require_POST
def admin_delete_item(request, item_id):
    item = get_object_or_404(LostFoundItem, id=item_id)
    item.delete()

    messages.success(request, "Item deleted successfully!")
    return redirect('admin_items_dashboard')


@staff_member_required
def khoj_analytics(request):

    total_items = LostFoundItem.objects.count()
    total_lost = LostFoundItem.objects.filter(item_type='Lost').count()
    total_found = LostFoundItem.objects.filter(item_type='Found').count()

    pending = LostFoundItem.objects.filter(status='Pending').count()
    approved = LostFoundItem.objects.filter(status='Approved').count()
    claimed = LostFoundItem.objects.filter(status='Claimed').count()
    closed = LostFoundItem.objects.filter(status='Closed').count()

    total_claims = ItemClaim.objects.count()
    pending_claims = ItemClaim.objects.filter(status='Pending').count()
    approved_claims = ItemClaim.objects.filter(status='Approved').count()
    rejected_claims = ItemClaim.objects.filter(status='Rejected').count()

    category_stats = list(
        LostFoundItem.objects.values('category')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    monthly_stats = list(
        LostFoundItem.objects
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    context = {
        'total_items': total_items,
        'total_lost': total_lost,
        'total_found': total_found,
        'pending': pending,
        'approved': approved,
        'claimed': claimed,
        'closed': closed,
        'total_claims': total_claims,
        'pending_claims': pending_claims,
        'approved_claims': approved_claims,
        'rejected_claims': rejected_claims,
        'category_stats': category_stats,
        'monthly_stats': monthly_stats,
    }

    return render(request, 'khoj/admin_analytics.html', context)

@staff_member_required
def export_khoj_excel(request):
    items = LostFoundItem.objects.select_related('user').order_by('-created_at')

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "KHOJ Items Report"

    headers = [
        'ID', 'Title', 'Type', 'Category',
        'Location', 'Date', 'Reported By', 'Status'
    ]
    sheet.append(headers)

    for item in items:
        sheet.append([
            item.id,
            item.title,
            item.item_type,
            item.category,
            item.location,
            str(item.date_lost_found),
            item.user.username,
            item.status
        ])

    # Header styling
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="6C5B7B",
            end_color="6C5B7B",
            fill_type="solid"
        )

    # Column widths
    widths = [10, 25, 15, 20, 22, 18, 20, 15]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="KHOJ_Items_Report.xlsx"'

    workbook.save(response)
    return response


@staff_member_required
def export_khoj_pdf(request):
    items = LostFoundItem.objects.select_related('user').order_by('-created_at')

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(
        "KHOJ - Lost &amp; Found Items Report",
        styles['Title']
    ))
    elements.append(Spacer(1, 15))

    data = [[
        'ID', 'Title', 'Type', 'Category',
        'Location', 'Date', 'Reported By', 'Status'
    ]]

    for item in items:
        data.append([
            str(item.id),
            str(item.title),
            str(item.item_type),
            str(item.category),
            str(item.location),
            str(item.date_lost_found),
            str(item.user.username),
            str(item.status)
        ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6C5B7B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    elements.append(table)
    document.build(elements)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="KHOJ_Items_Report.pdf"'

    return response
