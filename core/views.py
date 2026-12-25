from uuid import UUID
from django.http import HttpResponse
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet
from openpyxl import Workbook
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from django.db.models.functions import TruncMonth
from django.db.models import Q, Count, Max, Avg
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.contrib.auth.decorators import login_required
from .models import UserProfile, Complaint, Notification, ActivityLog, AdminNotification, ComplaintProgress
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import ComplaintFeedback
from django.core.paginator import Paginator
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db import connection
import sys
import django
from .models import LoginAttempt
from django.db.models import Count
from django.db import models
from .models import Department, DepartmentStaff,  StaffAttendance, Complaint
from django.utils.dateparse import parse_date
from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from datetime import date
from calendar import monthrange
from django.db.models import Count, Q
from .models import ComplaintEscalation
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404

# SECURITY AUDIT LOG HELPER
def create_audit_log(request, action, description):

    ActivityLog.objects.create(
        user=request.user,
        action=action,
        description=description
    )

# HOME PAGE
def home(request):
    return render(request, 'core/home.html')


# LOGIN PAGE

def login_view(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            LoginAttempt.objects.create(
                username=username,
                successful=True
            )

            auth_login(request, user)
            return redirect('dashboard')

        else:

            LoginAttempt.objects.create(
                username=username,
                successful=False
            )

            return render(request, 'core/login.html', {
                'error': 'Invalid username or password. Please try again.'
            })

    return render(request, 'core/login.html')



# REGISTER PAGE
def register_view(request):

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        email = request.POST.get('email', '').strip().lower()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        terms = request.POST.get('terms')

        if not all([full_name, mobile, email, username, password]):
            return render(request, 'core/register.html', {
                'error': 'Please fill all required fields.'
            })

        if not terms:
            return render(request, 'core/register.html', {
                'error': 'Please accept Terms and Conditions.'
            })

        if not mobile.isdigit() or len(mobile) != 10:
            return render(request, 'core/register.html', {
                'error': 'Enter a valid 10-digit mobile number.'
            })

        if password != confirm_password:
            return render(request, 'core/register.html', {
                'error': 'Passwords do not match.'
            })

        if len(password) < 8:
            return render(request, 'core/register.html', {
                'error': 'Password must contain at least 8 characters.'
            })

        if User.objects.filter(username__iexact=username).exists():
            return render(request, 'core/register.html', {
                'error': 'Username already exists. Choose another.'
            })

        if User.objects.filter(email__iexact=email).exists():
            return render(request, 'core/register.html', {
                'error': 'Email already registered.'
            })

        if UserProfile.objects.filter(mobile=mobile).exists():
            return render(request, 'core/register.html', {
                'error': 'Mobile number already registered.'
            })


        try:
            with transaction.atomic():

                first_name = full_name.split()[0]
                last_name = ' '.join(full_name.split()[1:])

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )

                UserProfile.objects.create(
                    user=user,
                    mobile=mobile
                )

                ActivityLog.objects.create(
                    user=user,
                    action="User Registration",
                    description=f"{user.username} registered successfully on NagarSetu."
                )

                # Notify all admin users
                for admin in User.objects.filter(is_staff=True):
                    AdminNotification.objects.create(
                        recipient=admin,
                        title="New User Registration",
                        message=f"New user {user.username} has registered on NagarSetu.",
                        notification_type="Registration"
                    )

            messages.success(
                request,
                'Registration successful! Please login.'
            )
            return redirect('login')

        except IntegrityError:
            return render(request, 'core/register.html', {
                'error': 'This username, email or mobile number is already registered.'
            })

    return render(request, 'core/register.html')



# DASHBOARD PAGE
@login_required
def dashboard(request):

    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            'mobile': 'None',
            'state': '',
            'district': '',
            'city': ''
        }
    )

    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    unread_count = notifications.filter(
        is_read=False
    ).count()

    return render(request, 'core/dashboard.html', {
        'profile': profile,
        'notifications': notifications,
        'unread_count': unread_count
    })


# SAVE USER LOCATION
@login_required
def save_location(request):

    if request.method == 'POST':

        state = request.POST.get('state', '').strip()
        district = request.POST.get('district', '').strip()
        city = request.POST.get('city', '').strip()

        if state and district and city:

            profile = UserProfile.objects.get(user=request.user)

            profile.state = state
            profile.district = district
            profile.city = city

            profile.save()

            messages.success(
                request,
                'Your location has been saved successfully!'
            )

        else:
            messages.error(
                request,
                'Please select State, District and City.'
            )

    return redirect('dashboard')


# LOGOUT
def logout_view(request):
    auth_logout(request)
    return redirect('login')
@login_required
def government_services(request):
    return render(request, 'core/government_services.html')
@login_required
def healthcare(request):
    return render(request, 'core/healthcare.html')
@login_required
def education(request):
    return render(request, 'core/education.html')
@login_required
def emergency(request):
    return render(request, 'core/emergency.html')
@login_required
def businesses(request):
    return render(request, 'core/businesses.html')

@login_required
def discovery(request):

    search = request.GET.get('search', '').strip().lower()

    services = [
        {
            'name': 'Government Services',
            'description': 'Explore government services and public facilities.',
            'icon': '🏛️',
            'url': 'government-services',
            'keywords': ['government', 'govt', 'sarkari', 'public', 'service']
        },
        {
            'name': 'Healthcare',
            'description': 'Find healthcare information and medical facilities.',
            'icon': '🏥',
            'url': 'healthcare',
            'keywords': ['health', 'hospital', 'doctor', 'medical', 'clinic']
        },
        {
            'name': 'Education',
            'description': 'Explore educational information and resources.',
            'icon': '🎓',
            'url': 'education',
            'keywords': ['education', 'school', 'college', 'student', 'study']
        },
        {
            'name': 'Emergency Services',
            'description': 'Access important emergency service information.',
            'icon': '🚨',
            'url': 'emergency',
            'keywords': ['emergency', 'ambulance', 'police', 'fire', 'help']
        },
        {
            'name': 'Local Businesses',
            'description': 'Explore local businesses and useful city resources.',
            'icon': '🏪',
            'url': 'businesses',
            'keywords': ['business', 'shop', 'market', 'store', 'dukaan']
        },
        {
            'name': 'Public Complaints',
            'description': 'Report civic issues and track your complaints.',
            'icon': '📝',
            'url': 'complaints',
            'keywords': ['complaint', 'problem', 'issue', 'report', 'shikayat']
        },
    ]

    if search:
        services = [
            service for service in services
            if any(keyword in search for keyword in service['keywords'])
            or search in service['name'].lower()
        ]

    return render(request, 'core/discovery.html', {
        'services': services,
        'search': search,
    })

@login_required
def submit_complaint(request):

    if request.method == 'POST':

        full_name = request.POST.get('full_name')
        mobile = request.POST.get('mobile')
        category = request.POST.get('category')
        location = request.POST.get('location')
        title = request.POST.get('title')
        description = request.POST.get('description')
        image = request.FILES.get('image')

        Complaint.objects.create(
            user=request.user,
            full_name=full_name,
            mobile=mobile,
            category=category,
            location=location,
            title=title,
            description=description,
            image=image
        )


        ActivityLog.objects.create(
            user=request.user,
            action="Complaint Submitted",
            description=f"{request.user.username} submitted a complaint: {title} ({category})."
        )

        # Notify all admin users about new complaint
        for admin in User.objects.filter(is_staff=True):
            AdminNotification.objects.create(
                recipient=admin,
                title="New Complaint Received",
                message=f"{request.user.username} submitted a new complaint: {title} ({category}).",
                notification_type="Complaint"
            )

        from django.contrib import messages
        messages.success(request, 'Your complaint has been submitted successfully!')

        return redirect('complaints')

    return redirect('complaints')


@login_required
def update_complaint_status(request, complaint_id):

    if request.method == 'POST':
        complaint = get_object_or_404(
            Complaint,
            complaint_id=complaint_id
        )

        new_status = request.POST.get('status')

        valid_statuses = ['Pending', 'In Progress', 'Resolved']

        if new_status in valid_statuses:
            if complaint.status != new_status:

                complaint.status = new_status
                complaint.save()

                create_audit_log(
                request,
                "Complaint Status Changed",
                f"{request.user.username} changed complaint '{complaint.title}' status to {new_status}."
)

                Notification.objects.create(
                    user=complaint.user,
                    complaint=complaint,
                    message=f"Your complaint '{complaint.title}' status is now {new_status}."
                )

                messages.success(
                    request,
                    'Complaint status updated successfully!'
                )

    return redirect('/admin/core/complaint/')



@login_required
def complaints(request):
    return render(request, 'core/complaints.html')
@login_required
def my_complaints(request):
    complaints = Complaint.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'core/my_complaints.html', {
        'complaints': complaints
    })


# COMPLAINT TRACKING
@login_required
def track_complaint(request):
    complaint = None
    error = None
    progress_updates = []

    complaint_id = request.GET.get('complaint_id', '').strip()

    if complaint_id:
        try:
            complaint_uuid = UUID(complaint_id)

            complaint = Complaint.objects.filter(
                complaint_id=complaint_uuid,
                user=request.user
            ).first()

            if complaint is None:
                error = "Complaint ID nahi mili. Please check your ID."
            else:
                progress_updates = complaint.progress_updates.select_related(
                    'staff'
                ).order_by('-created_at')

        except ValueError:
            error = "Please enter a valid Complaint ID."

    return render(request, 'core/track_complaint.html', {
        'complaint': complaint,
        'error': error,
        'progress_updates': progress_updates
    })


    # COMPLAINT FEEDBACK
@login_required
def submit_complaint_feedback(request, complaint_id):

    if request.method != 'POST':
        return redirect('my_complaints')

    complaint = get_object_or_404(
        Complaint,
        id=complaint_id,
        user=request.user
    )

    if complaint.status != 'Resolved':
        messages.error(
            request,
            'Feedback can only be submitted for resolved complaints.'
        )
        return redirect('my_complaints')

    if ComplaintFeedback.objects.filter(complaint=complaint).exists():
        messages.error(
            request,
            'You have already submitted feedback for this complaint.'
        )
        return redirect('my_complaints')

    try:
        rating = int(request.POST.get('rating', 0))
    except (ValueError, TypeError):
        rating = 0

    comment = request.POST.get('comment', '').strip()

    if rating not in [1, 2, 3, 4, 5]:
        messages.error(request, 'Please select a valid rating.')
        return redirect('my_complaints')

    ComplaintFeedback.objects.create(
        complaint=complaint,
        rating=rating,
        comment=comment
    )

    messages.success(
        request,
        'Thank you! Your feedback has been submitted successfully.'
    )

    return redirect('my_complaints')
    # MARK NOTIFICATION AS READ
@login_required
def mark_notification_read(request, notification_id):

    if request.method == 'POST':
        notification = get_object_or_404(
            Notification,
            id=notification_id,
            user=request.user
        )

        notification.is_read = True
        notification.save()

        create_audit_log(
    request,
    "Admin Notification Read",
    f"{request.user.username} marked notification '{notification.title}' as read."
)

    return redirect('dashboard')

# MARK ALL NOTIFICATIONS AS READ
@login_required
def mark_all_notifications_read(request):
    if request.method == 'POST':
        Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True)

    return redirect('dashboard')


# DELETE SINGLE NOTIFICATION
@login_required
def delete_notification(request, notification_id):
    if request.method == 'POST':
        notification = get_object_or_404(
            Notification,
            id=notification_id,
            user=request.user
        )
        notification.delete()

    return redirect('dashboard')



# ADMIN ANALYTICS DASHBOARD
@staff_member_required
def admin_dashboard(request):

    total_users = User.objects.count()
    total_complaints = Complaint.objects.count()

    pending_complaints = Complaint.objects.filter(
        status='Pending'
    ).count()

    progress_complaints = Complaint.objects.filter(
        status='In Progress'
    ).count()

    resolved_complaints = Complaint.objects.filter(
        status='Resolved'
    ).count()


    recent_complaints = Complaint.objects.select_related(
        'user'
    ).order_by('-created_at')[:5]

    total_complaints = Complaint.objects.count()

     # COMPLAINT RESOLUTION RATE

    if total_complaints > 0:
        resolved_percentage = round((resolved_complaints / total_complaints) * 100, 1)
        pending_percentage = round((pending_complaints / total_complaints) * 100, 1)
        progress_percentage = round((progress_complaints / total_complaints) * 100, 1)
    else:
        resolved_percentage = 0
        pending_percentage = 0
        progress_percentage = 0


     # MONTHLY COMPLAINT ANALYTICS
    monthly_complaints = (
        Complaint.objects
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    # MONTHLY USER REGISTRATION ANALYTICS
    monthly_users = (
        User.objects
        .annotate(month=TruncMonth('date_joined'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    # TOP CATEGORY PERFORMANCE INSIGHTS
    category_complaints = (
        Complaint.objects
        .values('category')
        .annotate(
            total=Count('id'),
            resolved=Count('id', filter=Q(status='Resolved')),
            pending=Count('id', filter=Q(status='Pending')),
            in_progress=Count('id', filter=Q(status='In Progress'))
        )
        .order_by('-total')
    )
    # FEEDBACK ANALYTICS

    total_feedback = ComplaintFeedback.objects.count()

    average_rating = ComplaintFeedback.objects.aggregate(
    avg_rating=Avg('rating')
    )['avg_rating'] or 0

    rating_5 = ComplaintFeedback.objects.filter(rating=5).count()
    rating_4 = ComplaintFeedback.objects.filter(rating=4).count()
    rating_3 = ComplaintFeedback.objects.filter(rating=3).count()
    rating_2 = ComplaintFeedback.objects.filter(rating=2).count()
    rating_1 = ComplaintFeedback.objects.filter(rating=1).count()

    rating_counts = [
    (5, rating_5),
    (4, rating_4),
    (3, rating_3),
    (2, rating_2),
    (1, rating_1),
]


    # FEEDBACK SEARCH AND FILTER

    feedback_search = request.GET.get('feedback_search', '').strip()
    feedback_rating = request.GET.get('feedback_rating', '').strip()
    feedback_from = request.GET.get('feedback_from', '').strip()
    feedback_to = request.GET.get('feedback_to', '').strip()

    feedback_queryset = ComplaintFeedback.objects.select_related(
    'complaint',
    'complaint__user'
    )

    if feedback_search:
     feedback_queryset = feedback_queryset.filter(
        Q(complaint__user__username__icontains=feedback_search) |
        Q(complaint__title__icontains=feedback_search) |
        Q(comment__icontains=feedback_search)
    )

    if feedback_rating in ['1', '2', '3', '4', '5']:
     feedback_queryset = feedback_queryset.filter(
        rating=int(feedback_rating)
    )

    if feedback_from:
     feedback_queryset = feedback_queryset.filter(
        created_at__date__gte=feedback_from
    )

    if feedback_to:
     feedback_queryset = feedback_queryset.filter(
        created_at__date__lte=feedback_to
    )

    recent_feedback = feedback_queryset.order_by('-created_at')[:10]


    # USER SEARCH
    user_search = request.GET.get('user_search', '').strip()

    recent_users = User.objects.annotate(
    total_complaints=Count('complaint', distinct=True),
    last_complaint=Max('complaint__created_at')
)

    if user_search:
        recent_users = recent_users.filter(
            Q(username__icontains=user_search) |
            Q(email__icontains=user_search)
        )

    recent_users = recent_users.order_by('-date_joined')[:10]

    complaint_chart = {
        'pending': pending_complaints,
        'progress': progress_complaints,
        'resolved': resolved_complaints,

    }

    print("CATEGORY DATA:", list(category_complaints))


    context = {
        'total_users': total_users,
        'total_complaints': total_complaints,
        'pending_complaints': pending_complaints,
        'progress_complaints': progress_complaints,
        'resolved_complaints': resolved_complaints,
        'resolved_percentage': resolved_percentage,
        'pending_percentage': pending_percentage,
        'progress_percentage': progress_percentage,
        'recent_complaints': recent_complaints,
        'complaint_chart': complaint_chart,
        'monthly_complaints': list(monthly_complaints),
        'monthly_users': list(monthly_users),
        'category_complaints': list(category_complaints),
        'recent_users': recent_users,
        'user_search': user_search,
        'total_feedback': total_feedback,
        'average_rating': round(average_rating, 1),
        'rating_5': rating_5,
        'rating_4': rating_4,
        'rating_3': rating_3,
        'rating_2': rating_2,
        'rating_1': rating_1,
        'recent_feedback': recent_feedback,
        'rating_counts': rating_counts,
        'feedback_search': feedback_search,
        'feedback_rating': feedback_rating,
        'feedback_from': feedback_from,
        'feedback_to': feedback_to,
        'complaint_chart': complaint_chart,
        'monthly_complaints': list(monthly_complaints),
        'monthly_users': list(monthly_users),
        'recent_users': recent_users,
    }

    return render(
        request,
        'core/admin_dashboard.html',
        context
    )




# ADMIN CUSTOM USER PROFILE WITH COMPLAINT HISTORY
@staff_member_required
def admin_user_profile(request, user_id):

    selected_user = get_object_or_404(
        User,
        id=user_id
    )

    profile = UserProfile.objects.filter(
        user=selected_user
    ).first()

    # USER COMPLAINT HISTORY
    user_complaints = Complaint.objects.filter(
        user=selected_user
    ).order_by('-created_at')

    total_user_complaints = user_complaints.count()

    pending_user_complaints = user_complaints.filter(
        status='Pending'
    ).count()

    progress_user_complaints = user_complaints.filter(
        status='In Progress'
    ).count()

    resolved_user_complaints = user_complaints.filter(
        status='Resolved'
    ).count()


    # ADMIN USER STATUS UPDATE
@staff_member_required
def toggle_user_status(request, user_id):

    if request.method == 'POST':

        target_user = get_object_or_404(User, id=user_id)

        if target_user.is_superuser:
            messages.error(request, 'Superuser status cannot be changed.')
            return redirect('admin_users')

        target_user.is_active = not target_user.is_active
        target_user.save()

        status_text = 'Activated' if target_user.is_active else 'Deactivated'

        create_audit_log(
            request,
            f"User {status_text}",
            f"{request.user.username} {status_text.lower()} user {target_user.username}."
        )

        messages.success(
            request,
            f"User {target_user.username} {status_text.lower()} successfully."
        )

    return redirect('admin_users')
    # ADMIN ACTIVITY LOGS
@staff_member_required
def admin_activity_logs(request):

    search = request.GET.get('q', '').strip()
    action = request.GET.get('action', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    logs = ActivityLog.objects.select_related('user').all()

    if search:
        logs = logs.filter(
            Q(user__username__icontains=search) |
            Q(action__icontains=search) |
            Q(description__icontains=search)
        )

    if action:
        logs = logs.filter(action=action)

    if start_date:
        logs = logs.filter(created_at__date__gte=start_date)

    if end_date:
        logs = logs.filter(created_at__date__lte=end_date)

    paginator = Paginator(logs, 15)
    page_number = request.GET.get('page')
    logs = paginator.get_page(page_number)
    context = {
        'logs': logs,
        'is_paginated': logs.has_other_pages(),
        'total_logs': ActivityLog.objects.count(),
        'registration_count': ActivityLog.objects.filter(
            action='User Registration'
        ).count(),
        'complaint_count': ActivityLog.objects.filter(
            action='Complaint Submitted'
        ).count(),
        'status_change_count': ActivityLog.objects.filter(
            action='Complaint Status Changed'
        ).count(),
        'search': search,
        'selected_action': action,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(request, 'core/admin_activity_logs.html', context)


    # SECURITY AUDIT LOG DASHBOARD
@staff_member_required
def admin_security_audit_logs(request):

    logs = ActivityLog.objects.select_related('user').all()

    search = request.GET.get('q', '').strip()
    action = request.GET.get('action', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    if search:
        logs = logs.filter(
            Q(user__username__icontains=search) |
            Q(action__icontains=search) |
            Q(description__icontains=search)
        )

    if action:
        logs = logs.filter(action=action)

    if start_date:
        logs = logs.filter(created_at__date__gte=start_date)

    if end_date:
        logs = logs.filter(created_at__date__lte=end_date)

    paginator = Paginator(logs, 15)
    page_number = request.GET.get('page')
    logs = paginator.get_page(page_number)

    audit_chart_data = (
    ActivityLog.objects
    .values('action')
    .annotate(total=Count('id'))
    .order_by('-total')
)

    context = {
        'logs': logs,
        'total_logs': ActivityLog.objects.count(),
        'search': search,
        'selected_action': action,
        'start_date': start_date,
        'end_date': end_date,
        'action_types': ActivityLog.objects.values_list(
            'action', flat=True
        ).distinct(),
        'total_admin_actions': ActivityLog.objects.filter(
        user__is_staff=True
        ).count(),

       'user_status_changes': ActivityLog.objects.filter(
        action__in=['User Activated', 'User Deactivated']
        ).count(),

        'complaint_status_changes': ActivityLog.objects.filter(
        action='Complaint Status Changed'
        ).count(),
        'audit_chart_data': list(audit_chart_data),

    }

    return render(
        request,
        'core/admin_security_audit_logs.html',
        context
    )




# ADVANCED ADMIN COMPLAINT MANAGEMENT
@staff_member_required
def admin_complaint_management(request):

    # ALL COMPLAINTS
    complaints = Complaint.objects.select_related(
        'user'
    ).order_by('-created_at')





    # SMART MULTI-WORD SEARCH
    search = request.GET.get('search', '').strip()

    if search:
        search_words = search.split()

        for word in search_words:
            complaints = complaints.filter(
                Q(title__icontains=word) |
                Q(full_name__icontains=word) |
                Q(mobile__icontains=word) |
                Q(location__icontains=word) |
                Q(category__icontains=word)
            )

    # STATUS FILTER
    selected_status = request.GET.get('status', '')

    valid_statuses = [
        'Pending',
        'In Progress',
        'Resolved'
    ]

    if selected_status in valid_statuses:
        complaints = complaints.filter(
            status=selected_status
        )
        categories = Complaint.objects.values_list(
        'category', flat=True
    ).distinct()
    # CATEGORY LIST
    categories = Complaint.objects.values_list(
    'category',
    flat=True
    ).distinct().order_by('category')


    # STATUS FILTER
    selected_status = request.GET.get('status', '')

    valid_statuses = ['Pending', 'In Progress', 'Resolved']

    if selected_status in valid_statuses:
     complaints = complaints.filter(status=selected_status)

    # CATEGORY LIST
    categories = Complaint.objects.values_list(
        'category', flat=True
    ).distinct().order_by('category')

    # CATEGORY FILTER
    selected_category = request.GET.get('category', '')

    if selected_category:
        complaints = complaints.filter(category=selected_category)

    if selected_status in valid_statuses:
        complaints = complaints.filter(
            status=selected_status
        )

    # CATEGORY LIST
    categories = Complaint.objects.values_list(
        'category',
        flat=True
    ).distinct().order_by('category')

    # CATEGORY FILTER
    selected_category = request.GET.get('category', '')

    if selected_category:
        complaints = complaints.filter(
            category=selected_category
        )
    # COMPLAINT STATISTICS
    total_complaints = Complaint.objects.count()

    pending_complaints = Complaint.objects.filter(
        status='Pending'
    ).count()

    progress_complaints = Complaint.objects.filter(
        status='In Progress'
    ).count()

    resolved_complaints = Complaint.objects.filter(
        status='Resolved'
    ).count()


    # COMPLAINT RESOLUTION RATE ANALYTICS

    if total_complaints > 0:
        resolved_percentage = round(
            (resolved_complaints / total_complaints) * 100, 1
        )

        pending_percentage = round(
            (pending_complaints / total_complaints) * 100, 1
        )

        progress_percentage = round(
            (progress_complaints / total_complaints) * 100, 1
        )
    else:
        resolved_percentage = 0
        pending_percentage = 0
        progress_percentage = 0

    # MONTHLY COMPLAINT ANALYTICS
    monthly_complaints = (
        Complaint.objects
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )

    monthly_labels = [
        item['month'].strftime('%b %Y')
        for item in monthly_complaints
    ]

    monthly_data = [
        item['total']
        for item in monthly_complaints
    ]

    # COMPLAINT CATEGORY ANALYTICS
    category_complaints = (
        Complaint.objects
        .values('category')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # CATEGORY WISE COMPLAINT ANALYTICS
    category_complaints = (
        Complaint.objects
        .values('category')
        .annotate(total=Count('id'))
        .order_by('category')
    )

    category_labels = [
        item['category']
        for item in category_complaints
    ]

    category_data = [
        item['total']
        for item in category_complaints
    ]

    # RESOLUTION RATE
    total_complaints = Complaint.objects.count()

    resolved_complaints = Complaint.objects.filter(
        status='Resolved'
    ).count()

    resolution_rate = (
        round((resolved_complaints / total_complaints) * 100, 2)
        if total_complaints > 0 else 0
    )

    # PENDING VS RESOLVED ANALYSIS
    status_labels = [
        'Pending',
        'In Progress',
        'Resolved'
    ]

    status_data = [
        Complaint.objects.filter(status='Pending').count(),
        Complaint.objects.filter(status='In Progress').count(),
        Complaint.objects.filter(status='Resolved').count()
    ]
    # PAGE DATA
    context = {
        'complaints': complaints,
        'categories': categories,
        'selected_status': selected_status,
        'selected_category': selected_category,
        'search': search,
        'total_complaints': total_complaints,
        'pending_complaints': pending_complaints,
        'progress_complaints': progress_complaints,
        'resolved_complaints': resolved_complaints,
        'resolved_percentage': resolved_percentage,
        'pending_percentage': pending_percentage,
        'progress_percentage': progress_percentage,
        'resolution_rate': resolution_rate,
        'monthly_labels': monthly_labels,
        'monthly_data': monthly_data,
        'category_labels': category_labels,
        'category_data': category_data,
        'status_labels': status_labels,
        'status_data': status_data,

        }

    return render(
    request,
    'core/admin_complaint_management.html',
        context
    )

# EXPORT COMPLAINTS TO EXCEL
@staff_member_required
def export_complaints_excel(request):

    complaints = Complaint.objects.all().order_by('-created_at')

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Complaints Report"

    headers = [
        'Complaint ID',
        'Name',
        'Mobile',
        'Category',
        'Location',
        'Title',
        'Status',
        'Created At'
    ]

    sheet.append(headers)

    for complaint in complaints:
        sheet.append([
            str(complaint.complaint_id),
            complaint.full_name,
            complaint.mobile,
            complaint.category,
            complaint.location,
            complaint.title,
            complaint.status,
            complaint.created_at.strftime('%d-%m-%Y %H:%M')
        ])

    for column in sheet.columns:
        max_length = max(
            len(str(cell.value or ''))
            for cell in column
        )
        sheet.column_dimensions[
            column[0].column_letter
        ].width = min(max_length + 3, 40)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Complaints.xlsx"'
    )

    workbook.save(response)

    return response

# EXPORT ACTIVITY LOGS TO EXCEL
@staff_member_required
def export_activity_logs_excel(request):

    logs = ActivityLog.objects.select_related('user').all().order_by('-created_at')

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Activity Logs"

    headers = [
        'ID',
        'Username',
        'Activity',
        'Description',
        'Date & Time'
    ]

    sheet.append(headers)

    for log in logs:
        sheet.append([
            log.id,
            log.user.username if log.user else 'Deleted User',
            log.action,
            log.description,
            log.created_at.strftime('%d-%m-%Y %H:%M')
        ])

    for column in sheet.columns:
        max_length = max(
            len(str(cell.value or ''))
            for cell in column
        )
        sheet.column_dimensions[
            column[0].column_letter
        ].width = min(max_length + 3, 45)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Activity_Logs.xlsx"'
    )

    workbook.save(response)

    return response

# EXPORT ACTIVITY LOGS TO PDF
@staff_member_required
def export_activity_logs_pdf(request):

    logs = ActivityLog.objects.select_related('user').all().order_by('-created_at')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Activity_Logs.pdf"'
    )

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("NagarSetu - Admin Activity Logs", styles['Title'])
    )
    elements.append(Spacer(1, 20))

    data = [[
        'ID',
        'Username',
        'Activity',
        'Description',
        'Date & Time'
    ]]

    for log in logs:
        data.append([
            str(log.id),
            log.user.username if log.user else 'Deleted User',
            Paragraph(escape(log.action), styles['BodyText']),
            Paragraph(escape(log.description), styles['BodyText']),
            log.created_at.strftime('%d-%m-%Y %H:%M')
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[35, 90, 115, 350, 100]
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#5b3b91')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#f0ebf8')]),
    ]))

    elements.append(table)
    doc.build(elements)

    return response

# EXPORT COMPLAINTS TO PDF
@staff_member_required
def export_complaints_pdf(request):

    complaints = Complaint.objects.all().order_by('-created_at')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Complaints.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()

    data = [[
        'Complaint ID',
        'Name',
        'Mobile',
        'Category',
        'Location',
        'Title',
        'Status',
        'Date'
    ]]

    for complaint in complaints:
        data.append([
            Paragraph(escape(str(complaint.complaint_id)), styles['BodyText']),
            Paragraph(escape(complaint.full_name), styles['BodyText']),
            Paragraph(escape(complaint.mobile), styles['BodyText']),
            Paragraph(escape(complaint.category), styles['BodyText']),
            Paragraph(escape(complaint.location), styles['BodyText']),
            Paragraph(escape(complaint.title), styles['BodyText']),
            Paragraph(escape(complaint.status), styles['BodyText']),
            Paragraph(
                complaint.created_at.strftime('%d-%m-%Y'),
                styles['BodyText']
            )
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[100, 65, 65, 75, 90, 100, 65, 65]
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#047857')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#ecfdf5')
        ])
    ]))

    document.build([table])

    return response

# ADMIN USER MANAGEMENT PAGE
@staff_member_required
def admin_users(request):

    search = request.GET.get('q', '').strip()
    state = request.GET.get('state', '').strip()
    district = request.GET.get('district', '').strip()
    status = request.GET.get('status', '').strip()

    users = User.objects.all().order_by('-date_joined')

    if search:
        profile_ids = UserProfile.objects.filter(
            Q(mobile__icontains=search) |
            Q(state__icontains=search) |
            Q(district__icontains=search) |
            Q(city__icontains=search)
        ).values_list('user_id', flat=True)

        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(id__in=profile_ids)
        )

    if state:
        profile_ids = UserProfile.objects.filter(
            state__iexact=state
        ).values_list('user_id', flat=True)
        users = users.filter(id__in=profile_ids)

    if district:
        profile_ids = UserProfile.objects.filter(
            district__iexact=district
        ).values_list('user_id', flat=True)
        users = users.filter(id__in=profile_ids)

    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)

    user_rows = []

    for user in users:
        profile = UserProfile.objects.filter(user=user).first()

        user_rows.append({
            'user': user,
            'profile': profile,
        })

    all_profiles = UserProfile.objects.all()

    states = all_profiles.exclude(
        state=''
    ).values_list('state', flat=True).distinct().order_by('state')

    districts = all_profiles.exclude(
        district=''
    ).values_list('district', flat=True).distinct().order_by('district')

    context = {
        'user_rows': user_rows,
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(is_active=True).count(),
        'inactive_users': User.objects.filter(is_active=False).count(),
        'states': states,
        'districts': districts,
        'search': search,
        'selected_state': state,
        'selected_district': district,
        'selected_status': status,
    }

    return render(request, 'core/admin_users.html', context)

# ADMIN NOTIFICATION CENTER WITH SEARCH AND FILTERS
@staff_member_required
def admin_notifications(request):

    all_notifications = AdminNotification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')

    create_audit_log(
    request,
    "All Admin Notifications Read",
    f"{request.user.username} marked all notifications as read."
)

    notifications = all_notifications

    # SEARCH
    search_query = request.GET.get('q', '').strip()

    if search_query:
        notifications = notifications.filter(
            Q(title__icontains=search_query) |
            Q(message__icontains=search_query)
        )

    # NOTIFICATION TYPE FILTER
    notification_type = request.GET.get('type', '')

    if notification_type:
        notifications = notifications.filter(
            notification_type=notification_type
        )

    # READ / UNREAD FILTER
    read_status = request.GET.get('status', '')

    if read_status == 'read':
        notifications = notifications.filter(is_read=True)

    elif read_status == 'unread':
        notifications = notifications.filter(is_read=False)

    # DATE FILTER
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        notifications = notifications.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        notifications = notifications.filter(
            created_at__date__lte=end_date
        )

    context = {
        'notifications': notifications,
        'total_notifications': all_notifications.count(),
        'unread_count': all_notifications.filter(is_read=False).count(),
        'read_count': all_notifications.filter(is_read=True).count(),
        'search_query': search_query,
        'notification_type': notification_type,
        'read_status': read_status,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(
        request,
        'core/admin_notifications.html',
        context
    )


# ADMIN MARK SINGLE NOTIFICATION AS READ
@staff_member_required
def admin_mark_notification_read(request, notification_id):

    if request.method == 'POST':
        notification = get_object_or_404(
            AdminNotification,
            id=notification_id,
            recipient=request.user
        )

        notification.is_read = True
        notification.save()

    return redirect('admin_notifications')


# ADMIN MARK ALL NOTIFICATIONS AS READ
@staff_member_required
def admin_mark_all_notifications_read(request):

    if request.method == 'POST':
        AdminNotification.objects.filter(
            recipient=request.user,
            is_read=False
        ).update(is_read=True)

    return redirect('admin_notifications')


# ADMIN DELETE SINGLE NOTIFICATION
@staff_member_required
def admin_delete_notification(request, notification_id):

    if request.method == 'POST':
        notification = get_object_or_404(
            AdminNotification,
            id=notification_id,
            recipient=request.user
        )

        notification_title = notification.title
        notification.delete()

        create_audit_log(
    request,
    "Admin Notification Deleted",
    f"{request.user.username} deleted notification '{notification_title}'."
)

    return redirect('admin_notifications')
# ADMIN NOTIFICATION ANALYTICS DASHBOARD
@staff_member_required
def admin_notification_analytics(request):

    notifications = AdminNotification.objects.filter(
        recipient=request.user
    )

    total_notifications = notifications.count()
    read_notifications = notifications.filter(is_read=True).count()
    unread_notifications = notifications.filter(is_read=False).count()

    complaint_notifications = notifications.filter(
        notification_type='Complaint'
    ).count()

    registration_notifications = notifications.filter(
        notification_type='Registration'
    ).count()

    general_notifications = notifications.filter(
        notification_type='General'
    ).count()

    complaint_percentage = (
    round((complaint_notifications / total_notifications) * 100)
    if total_notifications else 0
    )

    registration_percentage = (
    round((registration_notifications / total_notifications) * 100)
    if total_notifications else 0
    )

    general_percentage = (
    round((general_notifications / total_notifications) * 100)
    if total_notifications else 0
    )

    read_percentage = (
        round((read_notifications / total_notifications) * 100)
        if total_notifications else 0
    )

    unread_percentage = (
        round((unread_notifications / total_notifications) * 100)
        if total_notifications else 0
    )

    month_names = [
    'January', 'February', 'March',
    'April', 'May', 'June',
    'July', 'August', 'September',
    'October', 'November', 'December'
]

    monthly_notifications = []

    for month in range(1, 13):

     count = notifications.filter(
        created_at__year=timezone.now().year,
        created_at__month=month
    ).count()

    monthly_notifications.append({
        'month': month_names[month - 1],
        'count': count
    })

    max_month_count = max(
    [item['count'] for item in monthly_notifications],
    default=0
)

    for item in monthly_notifications:
     item['percentage'] = (
        (item['count'] / max_month_count) * 100
        if max_month_count else 0
    )

    context = {
        'total_notifications': total_notifications,
        'read_notifications': read_notifications,
        'unread_notifications': unread_notifications,
        'complaint_notifications': complaint_notifications,
        'registration_notifications': registration_notifications,
        'general_notifications': general_notifications,
        'read_percentage': read_percentage,
        'unread_percentage': unread_percentage,
        'monthly_notifications': monthly_notifications,
        'complaint_percentage': complaint_percentage,
        'registration_percentage': registration_percentage,
        'general_percentage': general_percentage,
    }

    return render(
        request,
        'core/admin_notification_analytics.html',
        context
    )


# EXPORT ADMIN NOTIFICATIONS TO EXCEL
@staff_member_required
def export_admin_notifications_excel(request):

    from django.http import HttpResponse
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    notifications = AdminNotification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Notifications"

    headers = [
        "ID", "Title", "Message",
        "Type", "Status", "Date"
    ]

    sheet.append(headers)

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="475569",
            end_color="475569",
            fill_type="solid"
        )

    for notification in notifications:
        sheet.append([
            notification.id,
            notification.title,
            notification.message,
            notification.notification_type,
            "Read" if notification.is_read else "Unread",
            notification.created_at.strftime("%d-%m-%Y %H:%M")
        ])

    for column in sheet.columns:
        column_letter = column[0].column_letter
        sheet.column_dimensions[column_letter].width = 25

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    response["Content-Disposition"] = (
        'attachment; filename="NagarSetu_Notifications.xlsx"'
    )

    workbook.save(response)

    return response


# EXPORT ADMIN NOTIFICATIONS TO PDF
@staff_member_required
def export_admin_notifications_pdf(request):

    from django.http import HttpResponse
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    )
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib.styles import getSampleStyleSheet
    from xml.sax.saxutils import escape

    notifications = AdminNotification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')

    response = HttpResponse(content_type="application/pdf")

    response["Content-Disposition"] = (
        'attachment; filename="NagarSetu_Notifications.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("NagarSetu - Admin Notification Report", styles["Title"])
    )
    elements.append(Spacer(1, 20))

    data = [[
        "ID", "Title", "Message",
        "Type", "Status", "Date"
    ]]

    for notification in notifications:
        data.append([
            str(notification.id),
            Paragraph(escape(notification.title), styles["BodyText"]),
            Paragraph(escape(notification.message), styles["BodyText"]),
            notification.notification_type,
            "Read" if notification.is_read else "Unread",
            notification.created_at.strftime("%d-%m-%Y %H:%M")
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[35, 105, 220, 75, 55, 100]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#475569")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white, colors.HexColor("#E2E8F0")
        ]),
    ]))

    elements.append(table)
    document.build(elements)

    return response

# SYSTEM HEALTH MONITORING DASHBOARD
@staff_member_required
def system_health_dashboard(request):

    database_status = "Online"

    try:
        connection.ensure_connection()
    except Exception:
        database_status = "Offline"

    total_users = User.objects.count()
    total_complaints = Complaint.objects.count()

    pending_complaints = Complaint.objects.filter(
        status='Pending'
    ).count()

    resolved_complaints = Complaint.objects.filter(
        status='Resolved'
    ).count()

    context = {
        'database_status': database_status,
        'total_users': total_users,
        'total_complaints': total_complaints,
        'pending_complaints': pending_complaints,
        'resolved_complaints': resolved_complaints,
        'django_version': django.get_version(),
        'python_version': sys.version.split()[0],
        'debug_mode': 'Enabled' if __import__(
            'django.conf', fromlist=['settings']
        ).settings.DEBUG else 'Disabled',
    }

    return render(
        request,
        'core/system_health_dashboard.html',
        context
    )

    # ADMIN LOGIN SECURITY MONITORING
@staff_member_required
def admin_login_monitoring(request):

    attempts = LoginAttempt.objects.all()

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if start_date:
        parsed_start = parse_date(start_date)
        if parsed_start:
            attempts = attempts.filter(
                attempted_at__date__gte=parsed_start
            )

    if end_date:
        parsed_end = parse_date(end_date)
        if parsed_end:
            attempts = attempts.filter(
                attempted_at__date__lte=parsed_end
            )

    total_attempts = attempts.count()
    successful_logins = attempts.filter(successful=True).count()
    failed_logins = attempts.filter(successful=False).count()


    # ADVANCED SECURITY INSIGHTS

    if total_attempts > 0:
        login_success_rate = round(
            (successful_logins / total_attempts) * 100, 2
        )

        login_failure_rate = round(
            (failed_logins / total_attempts) * 100, 2
        )

    else:
        login_success_rate = 0
        login_failure_rate = 0

    recent_failed_logins = attempts.filter(
        successful=False
    )[:10]

    failed_login_alerts = attempts.filter(
        successful=False
    ).count()



    from django.db.models import Count

    suspicious_logins = (
        attempts.filter(successful=False)
        .values('username')
        .annotate(failed_count=Count('id'))
        .filter(failed_count__gte=3)
        .order_by('-failed_count')
    )


    # DAILY LOGIN TRENDS
    daily_login_data = {}

    for attempt in attempts.order_by('attempted_at'):

     login_date = timezone.localtime(
        attempt.attempted_at
    ).date()

    if login_date not in daily_login_data:
        daily_login_data[login_date] = {
            'login_date': login_date,
            'successful': 0,
            'failed': 0,
        }

    if attempt.successful:
        daily_login_data[login_date]['successful'] += 1
    else:
        daily_login_data[login_date]['failed'] += 1

    daily_login_trends = list(daily_login_data.values())

    # MONTHLY SECURITY REPORT

    monthly_security_data = {}

    for attempt in attempts.order_by('attempted_at'):

        login_date = timezone.localtime(
            attempt.attempted_at
        ).date()

        month_key = login_date.replace(day=1)

        if month_key not in monthly_security_data:
            monthly_security_data[month_key] = {
                'month': month_key,
                'successful': 0,
                'failed': 0,
                'total': 0,
            }

        monthly_security_data[month_key]['total'] += 1

        if attempt.successful:
            monthly_security_data[month_key]['successful'] += 1
        else:
            monthly_security_data[month_key]['failed'] += 1

    monthly_security_report = list(
        monthly_security_data.values()
    )


    login_analytics = [
    {
        'label': 'Successful Logins',
        'count': successful_logins,
    },
    {
        'label': 'Failed Logins',
        'count': failed_logins,
    },
]


    context = {
        'attempts': attempts[:50],
        'total_attempts': total_attempts,
        'monthly_security_report': monthly_security_report,
        'successful_logins': successful_logins,
        'failed_logins': failed_logins,
        'daily_login_trends': daily_login_trends,
        'recent_failed_logins': recent_failed_logins,
        'login_success_rate': login_success_rate,
        'login_failure_rate': login_failure_rate,
        'failed_login_alerts': failed_login_alerts,

        'login_analytics': login_analytics,
        'suspicious_logins': suspicious_logins,
        'start_date': start_date,
        'end_date': end_date,

    }

    return render(
        request,
        'core/admin_login_monitoring.html',
        context

    )



# EXPORT LOGIN REPORT TO EXCEL
@staff_member_required
def export_login_excel(request):

    attempts = LoginAttempt.objects.all()

    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if start_date:
        attempts = attempts.filter(attempted_at__date__gte=start_date)

    if end_date:
        attempts = attempts.filter(attempted_at__date__lte=end_date)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Login Reports"

    sheet.append(["Username", "Login Status", "Attempt Time"])

    for attempt in attempts:
        sheet.append([
            attempt.username,
            "Successful" if attempt.successful else "Failed",
            attempt.attempted_at.strftime("%d-%m-%Y %I:%M %p")
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="NagarSetu_Login_Report.xlsx"'

    workbook.save(response)
    return response

# EXPORT MONTHLY SECURITY REPORT TO EXCEL

@staff_member_required
def export_monthly_security_excel(request):

    attempts = LoginAttempt.objects.all()

    monthly_data = {}

    for attempt in attempts.order_by('attempted_at'):

        login_date = timezone.localtime(
            attempt.attempted_at
        ).date()

        month_key = login_date.replace(day=1)

        if month_key not in monthly_data:
            monthly_data[month_key] = {
                'successful': 0,
                'failed': 0,
                'total': 0,
            }

        monthly_data[month_key]['total'] += 1

        if attempt.successful:
            monthly_data[month_key]['successful'] += 1
        else:
            monthly_data[month_key]['failed'] += 1

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Monthly Security"

    sheet.append([
        "Month",
        "Successful Logins",
        "Failed Logins",
        "Total Attempts"
    ])

    for month, data in sorted(monthly_data.items()):
        sheet.append([
            month.strftime("%B %Y"),
            data['successful'],
            data['failed'],
            data['total']
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    response["Content-Disposition"] = (
        'attachment; filename="NagarSetu_Monthly_Security.xlsx"'
    )

    workbook.save(response)
    return response


# EXPORT MONTHLY SECURITY REPORT TO PDF

@staff_member_required
def export_monthly_security_pdf(request):

    attempts = LoginAttempt.objects.all()

    monthly_data = {}

    for attempt in attempts.order_by('attempted_at'):

        login_date = timezone.localtime(
            attempt.attempted_at
        ).date()

        month_key = login_date.replace(day=1)

        if month_key not in monthly_data:
            monthly_data[month_key] = {
                'successful': 0,
                'failed': 0,
                'total': 0,
            }

        monthly_data[month_key]['total'] += 1

        if attempt.successful:
            monthly_data[month_key]['successful'] += 1
        else:
            monthly_data[month_key]['failed'] += 1

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        'attachment; filename="NagarSetu_Monthly_Security.pdf"'
    )

    document = SimpleDocTemplate(response, pagesize=landscape(A4))
    styles = getSampleStyleSheet()

    data = [[
        "Month",
        "Successful Logins",
        "Failed Logins",
        "Total Attempts"
    ]]

    for month, item in sorted(monthly_data.items()):
        data.append([
            month.strftime("%B %Y"),
            item['successful'],
            item['failed'],
            item['total']
        ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123b45")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#e8f5f3")]),
    ]))

    elements = [
        Paragraph("NagarSetu - Monthly Security Report", styles["Title"]),
        Spacer(1, 20),
        table
    ]

    document.build(elements)
    return response




# EXPORT LOGIN REPORT TO PDF
@staff_member_required
def export_login_pdf(request):

    attempts = LoginAttempt.objects.all()

    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if start_date:
        attempts = attempts.filter(attempted_at__date__gte=start_date)

    if end_date:
        attempts = attempts.filter(attempted_at__date__lte=end_date)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="NagarSetu_Login_Report.pdf"'

    document = SimpleDocTemplate(response, pagesize=landscape(A4))
    styles = getSampleStyleSheet()

    data = [
        ["Username", "Login Status", "Attempt Time"]
    ]

    for attempt in attempts:
        data.append([
            attempt.username,
            "Successful" if attempt.successful else "Failed",
            attempt.attempted_at.strftime("%d-%m-%Y %I:%M %p")
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123b45")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#e8f5f3")]),
    ]))

    elements = [
        Paragraph("NagarSetu - Login Security Report", styles["Title"]),
        Spacer(1, 20),
        table
    ]

    document.build(elements)
    return response



# DEPARTMENT DASHBOARD
@login_required
def department_dashboard(request):

    departments = Department.objects.all()

    department_data = []

    for department in departments:

        complaints = Complaint.objects.filter(
            department=department
        )

        department_data.append({
            'department': department,
            'total': complaints.count(),
            'pending': complaints.filter(status='Pending').count(),
            'in_progress': complaints.filter(status='In Progress').count(),
            'resolved': complaints.filter(status='Resolved').count(),
        })

    # SUMMARY COUNTS
    total_complaints = sum(item['total'] for item in department_data)
    total_pending = sum(item['pending'] for item in department_data)
    total_resolved = sum(item['resolved'] for item in department_data)

    return render(request, 'core/department_dashboard.html', {
        'department_data': department_data,
        'total_complaints': total_complaints,
        'total_pending': total_pending,
        'total_resolved': total_resolved,
    })

    # DEPARTMENT-WISE COMPLAINTS
@login_required
def department_complaints(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    complaints = Complaint.objects.filter(
        department=department
    ).order_by('-created_at')

    return render(
        request,
        'core/department_complaints.html',
        {
            'department': department,
            'complaints': complaints,
        }
    )

    # STAFF DASHBOARD
@login_required
def staff_dashboard(request):

    staff = get_object_or_404(
        DepartmentStaff,
        user=request.user
    )

    department = staff.department

    complaints = Complaint.objects.filter(
        department=department
    ).order_by('-created_at')

    return render(
        request,
        'core/staff_dashboard.html',
        {
            'staff': staff,
            'department': department,
            'complaints': complaints,
            'total_complaints': complaints.count(),
            'pending': complaints.filter(status='Pending').count(),
            'in_progress': complaints.filter(status='In Progress').count(),
            'resolved': complaints.filter(status='Resolved').count(),
        }
    )


# DEPARTMENT-WISE COMPLAINT PERFORMANCE
@staff_member_required
def department_performance(request):

    departments = Department.objects.all()

    department_data = []

    for department in departments:

        complaints = Complaint.objects.filter(
            department=department
        )

        total = complaints.count()

        pending = complaints.filter(
            status='Pending'
        ).count()

        in_progress = complaints.filter(
            status='In Progress'
        ).count()

        resolved = complaints.filter(
            status='Resolved'
        ).count()

        resolution_rate = (
            round((resolved / total) * 100, 2)
            if total > 0 else 0
        )

        department_data.append({
            'department': department,
            'total': total,
            'pending': pending,
            'in_progress': in_progress,
            'resolved': resolved,
            'resolution_rate': resolution_rate,
        })


    total_departments = departments.count()

    total_complaints = sum(
        item['total'] for item in department_data
    )

    departments_with_complaints = sum(
        1 for item in department_data if item['total'] > 0
    )


    return render(
        request,
        'core/department_performance.html',
        {
            'department_data': department_data,
            'total_departments': total_departments,
            'total_complaints': total_complaints,
            'departments_with_complaints': departments_with_complaints,
        }
    )


# DEPARTMENT PERFORMANCE EXCEL EXPORT
@staff_member_required
def export_department_performance_excel(request):

    departments = Department.objects.all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Department Performance"

    ws.append([
        "Department",
        "Total Complaints",
        "Pending",
        "In Progress",
        "Resolved",
        "Resolution Rate (%)"
    ])

    for department in departments:

        complaints = Complaint.objects.filter(
            department=department
        )

        total = complaints.count()
        pending = complaints.filter(status="Pending").count()
        in_progress = complaints.filter(status="In Progress").count()
        resolved = complaints.filter(status="Resolved").count()

        rate = round((resolved / total) * 100, 2) if total else 0

        ws.append([
            department.name,
            total,
            pending,
            in_progress,
            resolved,
            rate
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    response["Content-Disposition"] = (
        'attachment; filename="department_performance.xlsx"'
    )

    wb.save(response)

    return response



# DEPARTMENT PERFORMANCE PDF EXPORT
@staff_member_required
def export_department_performance_pdf(request):

    response = HttpResponse(content_type="application/pdf")

    response["Content-Disposition"] = (
        'attachment; filename="department_performance.pdf"'
    )

    doc = SimpleDocTemplate(response)

    elements = []

    elements.append(
        Paragraph(
            "NagarSetu - Department Performance Report",
            getSampleStyleSheet()["Title"]
        )
    )

    elements.append(Spacer(1, 20))

    data = [[
        "Department",
        "Total",
        "Pending",
        "In Progress",
        "Resolved",
        "Rate"
    ]]

    for department in Department.objects.all():

        complaints = Complaint.objects.filter(
            department=department
        )

        total = complaints.count()
        pending = complaints.filter(status="Pending").count()
        in_progress = complaints.filter(status="In Progress").count()
        resolved = complaints.filter(status="Resolved").count()

        rate = round((resolved / total) * 100, 2) if total else 0

        data.append([
            department.name,
            total,
            pending,
            in_progress,
            resolved,
            f"{rate}%"
        ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#555577")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    elements.append(table)

    doc.build(elements)

    return response





@login_required
def staff_update_complaint_progress(request, complaint_id):
    if request.method != 'POST':
        return redirect('staff_dashboard')

    complaint = get_object_or_404(
        Complaint,
        id=complaint_id,
        assigned_to=request.user
    )

    status = request.POST.get('status')
    remarks = request.POST.get('remarks', '').strip()

    if status not in ['In Progress', 'Resolved'] or not remarks:
        messages.error(request, 'Please select a valid status and enter remarks.')
        return redirect('staff_dashboard')

    ComplaintProgress.objects.create(
        complaint=complaint,
        staff=request.user,
        status=status,
        remarks=remarks
    )

    complaint.status = status
    complaint.save(update_fields=['status'])

    for admin in User.objects.filter(is_staff=True, is_active=True):
        AdminNotification.objects.create(
            recipient=admin,
            title='Complaint Progress Updated',
            message=f'{request.user.username} updated complaint "{complaint.title}" to {status}.',
            notification_type='Complaint'
        )

    messages.success(request, 'Complaint progress updated successfully!')
    return redirect('staff_dashboard')



# STAFF COMPLAINT STATUS UPDATE
@login_required
def update_department_complaint_status(request, complaint_id):

    if request.method != 'POST':
        return redirect('staff_dashboard')

    staff = get_object_or_404(
        DepartmentStaff,
        user=request.user
    )

    complaint = get_object_or_404(
        Complaint,
        complaint_id=complaint_id,
        department=staff.department
    )

    new_status = request.POST.get('status')

    valid_statuses = [
        'Pending',
        'In Progress',
        'Resolved'
    ]

    if new_status not in valid_statuses:
        messages.error(request, 'Invalid complaint status.')
        return redirect('staff_dashboard')

    if complaint.status != new_status:

        complaint.status = new_status
        complaint.save()

        Notification.objects.create(
            user=complaint.user,
            complaint=complaint,
            message=f"Your complaint '{complaint.title}' status has been updated to {new_status}."
        )

        messages.success(
            request,
            'Complaint status updated successfully!'
        )

    return redirect('staff_dashboard')


# ADMIN DEPARTMENT STAFF MANAGEMENT
@staff_member_required
def admin_staff_management(request):

    staff_members = DepartmentStaff.objects.select_related(
        'user',
        'department'
    ).order_by('-created_at')

    search_query = request.GET.get('q', '').strip()

    if search_query:
        staff_members = staff_members.filter(
            user__username__icontains=search_query
        ) | staff_members.filter(
            department__name__icontains=search_query
        )

    departments = Department.objects.all().order_by('name')

    return render(
        request,
        'core/admin_staff_management.html',
        {
            'staff_members': staff_members,
            'departments': departments,
            'search_query': search_query,
            'total_staff': staff_members.count(),
        }
    )


# ADMIN ADD DEPARTMENT STAFF
@staff_member_required
def admin_add_staff(request):

    departments = Department.objects.all().order_by('name')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        department_id = request.POST.get('department')
        designation = request.POST.get('designation', '').strip()

        if not all([username, email, password, department_id, designation]):
            messages.error(request, 'Please fill all fields.')
            return redirect('admin_staff_management')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('admin_staff_management')

        department = get_object_or_404(Department, id=department_id)

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                DepartmentStaff.objects.create(
                    user=user,
                    department=department,
                    designation=designation
                )

            messages.success(request, 'New department staff added successfully!')

        except Exception:
            messages.error(request, 'Unable to create staff account.')

        return redirect('admin_staff_management')

    return render(
        request,
        'core/admin_add_staff.html',
        {'departments': departments}
    )


# ADMIN EDIT DEPARTMENT STAFF
@staff_member_required
def admin_edit_staff(request, staff_id):

    staff = get_object_or_404(
        DepartmentStaff,
        id=staff_id
    )

    departments = Department.objects.all().order_by('name')

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        department_id = request.POST.get('department')
        designation = request.POST.get('designation', '').strip()

        if not all([username, department_id, designation]):
            messages.error(request, 'Please fill all required fields.')
            return redirect('admin_staff_management')

        if User.objects.filter(username=username).exclude(
            id=staff.user.id
        ).exists():
            messages.error(request, 'Username already exists.')
            return redirect('admin_staff_management')

        department = get_object_or_404(
            Department,
            id=department_id
        )

        staff.user.username = username
        staff.user.email = email
        staff.user.save()

        staff.department = department
        staff.designation = designation
        staff.save()

        messages.success(request, 'Staff details updated successfully!')

        return redirect('admin_staff_management')

    return render(
        request,
        'core/admin_edit_staff.html',
        {
            'staff': staff,
            'departments': departments
        }
    )

    # ADMIN ACTIVATE / DEACTIVATE STAFF
@staff_member_required
def admin_toggle_staff(request, staff_id):

    if request.method == 'POST':

        staff = get_object_or_404(
            DepartmentStaff,
            id=staff_id
        )

        user = staff.user
        user.is_active = not user.is_active
        user.save()

        if user.is_active:
            messages.success(request, 'Staff account activated successfully!')
        else:
            messages.success(request, 'Staff account deactivated successfully!')

    return redirect('admin_staff_management')

# ADMIN STAFF PROFILE DETAILS
@staff_member_required
def admin_staff_details(request, staff_id):

    staff = get_object_or_404(
        DepartmentStaff.objects.select_related(
            'user',
            'department'
        ),
        id=staff_id
    )

    return render(
        request,
        'core/admin_staff_details.html',
        {
            'staff': staff
        }
    )

@staff_member_required
def admin_staff_performance(request, staff_id):
    staff = get_object_or_404(
        DepartmentStaff.objects.select_related('user', 'department'),
        id=staff_id
    )

    complaints = Complaint.objects.filter(
        department=staff.department
    )

    total = complaints.count()
    pending = complaints.filter(status='Pending').count()
    in_progress = complaints.filter(status='In Progress').count()
    resolved = complaints.filter(status='Resolved').count()

    resolution_rate = round((resolved / total) * 100, 2) if total else 0

    return render(request, 'core/admin_staff_performance.html', {
        'staff': staff,
        'total': total,
        'pending': pending,
        'in_progress': in_progress,
        'resolved': resolved,
        'resolution_rate': resolution_rate,
    })


@staff_member_required
def admin_staff_attendance(request):

    today = timezone.localdate()

    staff_members = DepartmentStaff.objects.select_related(
        'user', 'department'
    ).order_by('user__username')

    if request.method == 'POST':
        staff_id = request.POST.get('staff_id')
        status = request.POST.get('status')
        remarks = request.POST.get('remarks', '').strip()

        staff = get_object_or_404(DepartmentStaff, id=staff_id)

        valid_statuses = ['Present', 'Absent', 'Leave']

        if status not in valid_statuses:
            messages.error(request, 'Invalid attendance status.')
            return redirect('admin_staff_attendance')

        attendance, created = StaffAttendance.objects.get_or_create(
            staff=staff,
            date=today,
            defaults={
                'status': status,
                'remarks': remarks
            }
        )

        if not created:
            attendance.status = status
            attendance.remarks = remarks
            attendance.save()

        messages.success(request, 'Attendance saved successfully!')
        return redirect('admin_staff_attendance')

    today_records = StaffAttendance.objects.filter(
        date=today
        ).select_related('staff__user', 'staff__department')

    context = {
        'staff_members': staff_members,
        'today_records': today_records,
        'total_staff': staff_members.count(),
        'present': today_records.filter(status='Present').count(),
        'absent': today_records.filter(status='Absent').count(),
        'on_leave': today_records.filter(status='Leave').count(),
        'today': today,
    }

    return render(
        request,
        'core/admin_staff_attendance.html',
        context
    )


@staff_member_required
def admin_staff_attendance_history(request):

    attendance_records = StaffAttendance.objects.select_related(
        'staff__user',
        'staff__department'
    ).all()

    staff_members = DepartmentStaff.objects.select_related(
        'user',
        'department'
    ).order_by('user__username')

    staff_id = request.GET.get('staff')
    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if staff_id:
        attendance_records = attendance_records.filter(
            staff_id=staff_id
        )

    if start_date:
        attendance_records = attendance_records.filter(
            date__gte=start_date
        )

    if end_date:
        attendance_records = attendance_records.filter(
            date__lte=end_date
        )

    context = {
        'attendance_records': attendance_records,
        'staff_members': staff_members,
        'selected_staff': staff_id,
        'start_date': start_date,
        'end_date': end_date,
        'total_records': attendance_records.count(),
        'present': attendance_records.filter(status='Present').count(),
        'absent': attendance_records.filter(status='Absent').count(),
        'on_leave': attendance_records.filter(status='Leave').count(),
    }

    return render(
        request,
        'core/admin_staff_attendance_history.html',
        context
    )

@staff_member_required
def export_staff_attendance_excel(request):

    attendance_records = StaffAttendance.objects.select_related(
        'staff__user',
        'staff__department'
    ).all()

    staff_id = request.GET.get('staff')
    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if staff_id:
        attendance_records = attendance_records.filter(
            staff_id=staff_id
        )

    if start_date:
        attendance_records = attendance_records.filter(
            date__gte=start_date
        )

    if end_date:
        attendance_records = attendance_records.filter(
            date__lte=end_date
        )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Staff Attendance"

    headers = [
        'Staff Name',
        'Department',
        'Date',
        'Status',
        'Remarks'
    ]

    sheet.append(headers)

    for record in attendance_records:
        sheet.append([
            record.staff.user.username,
            record.staff.department.name,
            record.date.strftime('%d-%m-%Y'),
            record.status,
            record.remarks or '-'
        ])

    for column in sheet.columns:
        max_length = max(
            len(str(cell.value or ''))
            for cell in column
        )
        sheet.column_dimensions[
            column[0].column_letter
        ].width = max_length + 4

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Attendance_Report.xlsx"'
    )

    workbook.save(response)

    return response


@staff_member_required
def export_staff_attendance_pdf(request):

    attendance_records = StaffAttendance.objects.select_related(
        'staff__user',
        'staff__department'
    ).all()

    staff_id = request.GET.get('staff')
    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    if staff_id:
        attendance_records = attendance_records.filter(
            staff_id=staff_id
        )

    if start_date:
        attendance_records = attendance_records.filter(
            date__gte=start_date
        )

    if end_date:
        attendance_records = attendance_records.filter(
            date__lte=end_date
        )

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        'attachment; filename="NagarSetu_Attendance_Report.pdf"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("<b>NagarSetu - Staff Attendance Report</b>",
                  styles['Title'])
    )

    elements.append(Spacer(1, 20))

    data = [[
        'Staff Name',
        'Department',
        'Date',
        'Status',
        'Remarks'
    ]]

    for record in attendance_records:
        data.append([
            record.staff.user.username,
            record.staff.department.name,
            record.date.strftime('%d-%m-%Y'),
            record.status,
            record.remarks or '-'
        ])

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7652A8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    elements.append(table)
    document.build(elements)

    return response


@staff_member_required
def admin_staff_monthly_analytics(request):

    today = timezone.localdate()

    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))

        if year < 2000 or year > 2100 or month < 1 or month > 12:
            raise ValueError

    except (ValueError, TypeError):
        year = today.year
        month = today.month

    start_date = date(year, month, 1)
    last_day = monthrange(year, month)[1]
    end_date = date(year, month, last_day)

    staff_analytics = DepartmentStaff.objects.select_related(
        'user', 'department'
    ).annotate(
        present_count=Count(
            'attendance_records',
            filter=Q(
                attendance_records__date__range=(start_date, end_date),
                attendance_records__status='Present'
            )
        ),
        absent_count=Count(
            'attendance_records',
            filter=Q(
                attendance_records__date__range=(start_date, end_date),
                attendance_records__status='Absent'
            )
        ),
        leave_count=Count(
            'attendance_records',
            filter=Q(
                attendance_records__date__range=(start_date, end_date),
                attendance_records__status='Leave'
            )
        ),
        total_count=Count(
            'attendance_records',
            filter=Q(
                attendance_records__date__range=(start_date, end_date)
            )
        )
    ).order_by('user__username')

    for staff in staff_analytics:
        staff.attendance_percentage = (
            round(staff.present_count / staff.total_count * 100, 2)
            if staff.total_count else 0
        )

        chart_data = [
    {
        'name': staff.user.username,
        'present': staff.present_count,
        'absent': staff.absent_count,
        'leave': staff.leave_count,
    }
    for staff in staff_analytics
]

    context = {
        'staff_analytics': staff_analytics,
        'selected_year': year,
        'selected_month': month,
        'total_present': sum(s.present_count for s in staff_analytics),
        'total_absent': sum(s.absent_count for s in staff_analytics),
        'total_leave': sum(s.leave_count for s in staff_analytics),
        'total_records': sum(s.total_count for s in staff_analytics),
        'chart_data': chart_data,
    }

    return render(
        request,
        'core/admin_staff_monthly_analytics.html',
        context
    )

@staff_member_required
def export_monthly_attendance_excel(request):
    from datetime import date
    from calendar import monthrange
    from openpyxl import Workbook

    today = timezone.localdate()

    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))

        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            raise ValueError

    except (ValueError, TypeError):
        year, month = today.year, today.month

    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])

    records = StaffAttendance.objects.filter(
        date__range=(start_date, end_date)
    ).select_related('staff__user', 'staff__department')

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Monthly Attendance"

    sheet.append([
        "Staff Name", "Department", "Date", "Status", "Remarks"
    ])

    for record in records:
        sheet.append([
            record.staff.user.username,
            record.staff.department.name,
            record.date.strftime('%d-%m-%Y'),
            record.status,
            record.remarks or ''
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = (
        f'attachment; filename="Monthly_Attendance_{year}_{month}.xlsx"'
    )

    workbook.save(response)
    return response


@staff_member_required
def export_monthly_attendance_pdf(request):
    from datetime import date
    from calendar import monthrange

    today = timezone.localdate()

    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))

        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            raise ValueError

    except (ValueError, TypeError):
        year, month = today.year, today.month

    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])

    records = StaffAttendance.objects.filter(
        date__range=(start_date, end_date)
    ).select_related('staff__user', 'staff__department')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="Monthly_Attendance_{year}_{month}.pdf"'
    )

    pdf = SimpleDocTemplate(response, pagesize=landscape(A4))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph(
        f"Monthly Attendance Report - {month}/{year}",
        styles['Title']
    ))
    elements.append(Spacer(1, 15))

    data = [[
        "Staff Name", "Department", "Date", "Status", "Remarks"
    ]]

    for record in records:
        data.append([
            record.staff.user.username,
            record.staff.department.name,
            record.date.strftime('%d-%m-%Y'),
            record.status,
            record.remarks or ''
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#55516f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(table)
    pdf.build(elements)

    return response

@staff_member_required
def admin_staff_attendance_calendar(request):
    import calendar
    from datetime import date

    today = timezone.localdate()

    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))

        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            raise ValueError

    except (ValueError, TypeError):
        year, month = today.year, today.month

    staff_members = DepartmentStaff.objects.select_related(
        'user', 'department'
    ).order_by('user__username')

    staff_id = request.GET.get('staff')
    selected_staff = staff_members.filter(id=staff_id).first() if staff_id else staff_members.first()

    attendance_map = {}

    if selected_staff:
        records = StaffAttendance.objects.filter(
            staff=selected_staff,
            date__year=year,
            date__month=month
        )

        attendance_map = {
            record.date.day: record.status
            for record in records
        }

    weeks = []

    for week in calendar.monthcalendar(year, month):
        week_data = []

        for day in week:
            week_data.append({
                'day': day,
                'status': attendance_map.get(day, '') if day else ''
            })

        weeks.append(week_data)

    context = {
        'staff_members': staff_members,
        'selected_staff': selected_staff,
        'selected_month': month,
        'selected_year': year,
        'month_name': calendar.month_name[month],
        'weeks': weeks,
    }

    return render(
        request,
        'core/admin_staff_attendance_calendar.html',
        context
    )

@login_required
def escalate_complaint(request, complaint_id):

    complaint = get_object_or_404(
        Complaint,
        complaint_id=complaint_id,
        user=request.user
    )

    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()

        if not reason:
            messages.error(request, 'Please enter escalation reason.')

        else:
            ComplaintEscalation.objects.create(
                complaint=complaint,
                escalated_by=request.user,
                reason=reason
            )

            messages.success(
                request,
                'Complaint escalated successfully!'
            )

            return redirect('my_escalations')

    return render(
        request,
        'core/escalate_complaint.html',
        {'complaint': complaint}
    )


@login_required
def my_escalations(request):

    escalations = ComplaintEscalation.objects.filter(
        escalated_by=request.user
        ).select_related(
        'complaint',
        'escalated_to'
        ).order_by('-created_at')

    return render(
        request,
        'core/my_escalations.html',
        {'escalations': escalations}
    )


@staff_member_required
def admin_complaint_escalations(request):

    escalations = ComplaintEscalation.objects.select_related(
        'complaint',
        'escalated_by',
        'escalated_to'
    ).order_by('-created_at')

    if request.method == 'POST':

        escalation_id = request.POST.get('escalation_id')
        new_status = request.POST.get('status')
        assigned_to = request.POST.get('assigned_to')

        escalation = get_object_or_404(
            ComplaintEscalation,
            id=escalation_id
        )

        if new_status not in ['Open', 'In Review', 'Resolved']:
            messages.error(request, 'Invalid escalation status.')
            return redirect('admin_complaint_escalations')

        escalation.status = new_status

        if assigned_to:
            escalation.escalated_to = get_object_or_404(
                User,
                id=assigned_to,
                is_staff=True
            )
        else:
            escalation.escalated_to = None

        escalation.save()

        messages.success(
            request,
            'Escalation updated successfully!'
        )

        return redirect('admin_complaint_escalations')

    staff_users = User.objects.filter(is_staff=True, is_active=True)

    return render(
        request,
        'core/admin_complaint_escalations.html',
        {
            'escalations': escalations,
            'staff_users': staff_users,
        }
    )



@staff_member_required
def staff_escalations(request):

    escalations = ComplaintEscalation.objects.filter(
        escalated_to=request.user
    ).select_related(
        'complaint',
        'escalated_by'
    ).order_by('-created_at')

    if request.method == 'POST':

        escalation_id = request.POST.get('escalation_id')
        new_status = request.POST.get('status')

        escalation = get_object_or_404(
            ComplaintEscalation,
            id=escalation_id,
            escalated_to=request.user
        )

        if new_status not in ['In Review', 'Resolved']:
            messages.error(request, 'Invalid escalation status.')
            return redirect('staff_escalations')

        escalation.status = new_status
        escalation.save()

        messages.success(
            request,
            'Escalation status updated successfully!'
        )

        return redirect('staff_escalations')

    return render(
        request,
        'core/staff_escalations.html',
        {'escalations': escalations}
    )

@staff_member_required
def admin_assign_complaint(request):
    complaints = Complaint.objects.all().order_by('-created_at')
    departments = Department.objects.all()

    staff_profiles = DepartmentStaff.objects.select_related(
    'user', 'department'
    ).filter(user__is_active=True)

    if request.method == 'POST':
        complaint_id = request.POST.get('complaint_id')
        department_id = request.POST.get('department_id')
        staff_id = request.POST.get('staff_id')

        complaint = get_object_or_404(Complaint, id=complaint_id)
        department = get_object_or_404(Department, id=department_id)

        staff_profile = get_object_or_404(
            DepartmentStaff,
            id=staff_id,
            department=department
        )

        # Assign complaint to selected department staff
        complaint.department = department
        complaint.assigned_to = staff_profile.user
        complaint.save()

        messages.success(request, 'Complaint assigned successfully!')
        return redirect('admin_assign_complaint')

    return render(request, 'core/admin_assign_complaint.html', {
    'complaints': complaints,
    'departments': departments,
    'staff_profiles': staff_profiles,
})

def about(request):
    return render(request, 'core/about.html')


def contact(request):
    if request.method == 'POST':
        from .models import ContactMessage

        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')

        if name and email and subject and message:
            ContactMessage.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message
            )

            return render(request, 'core/contact.html', {
                'success': 'Your message has been sent successfully!'
            })

        return render(request, 'core/contact.html', {
            'error': 'Please fill all fields.'
        })

    return render(request, 'core/contact.html')
from django.contrib.admin.views.decorators import staff_member_required
from .models import ContactMessage


@staff_member_required
def admin_contact_messages(request):
    messages = ContactMessage.objects.all().order_by('-created_at')

    return render(request, 'core/admin_contact_messages.html', {
        'messages': messages,
        'total_messages': messages.count(),
        'unread_messages': messages.filter(is_read=False).count(),
    })
@staff_member_required
def mark_contact_message_read(request, message_id):
    if request.method == 'POST':
        msg = get_object_or_404(ContactMessage, id=message_id)
        msg.is_read = True
        msg.save(update_fields=['is_read'])

    return redirect('admin_contact_messages')

@staff_member_required
def delete_contact_message(request, message_id):
    if request.method == 'POST':
        msg = get_object_or_404(ContactMessage, id=message_id)
        msg.delete()

    return redirect('admin_contact_messages')
