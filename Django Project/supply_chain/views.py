from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required

from supply_chain.models import Council, Project, Package, Contractor, Bid, Contract, UserProfile
from supply_chain.forms import BidSubmissionForm, UserRegistrationForm


def homepage(request):
    """Main homepage with statistics and overview"""
    # If user is not logged in, show limited homepage
    if not request.user.is_authenticated:
        context = {
            'councils': Council.objects.all()[:3],
            'projects': Project.objects.all()[:3],
            'contractors': Contractor.objects.all()[:3],
        }
        return render(request, 'supply_chain/homepage.html', context)

    # Full homepage for logged-in users
    stats = {
        'councils': Council.objects.count(),
        'projects': Project.objects.count(),
        'packages': Package.objects.count(),
        'contractors': Contractor.objects.count(),
        'bids': Bid.objects.count(),
        'contracts': Contract.objects.count(),
    }

    recent_projects = Project.objects.all().order_by('-created_at')[:3]
    open_packages = Package.objects.filter(status='open').order_by('-created_at')[:5]
    recent_contracts = Contract.objects.all().order_by('-signed_at')[:3]

    context = {
        'stats': stats,
        'recent_projects': recent_projects,
        'open_packages': open_packages,
        'recent_contracts': recent_contracts,
    }
    return render(request, 'supply_chain/homepage.html', context)


def hello_world_index(request):
    return HttpResponse("Hello World! This is the main index of the Suppy Chain project")


def all_councils(request):
    """View all councils - Restricted for contractors"""
    # Check if user is contractor
    if request.user.is_authenticated:
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.is_contractor():
            messages.error(request, 'Contractors do not have permission to view councils.')
            return redirect('packages')

    councils = Council.objects.all()
    context = {'councils': councils}
    return render(request, 'supply_chain/all_councils_list.html', context)


@login_required
def council_detail(request, slug):
    """View council details - Requires login"""
    # Check if user is contractor
    user_profile = getattr(request.user, 'profile', None)
    if user_profile and user_profile.is_contractor():
        messages.error(request, 'Contractors do not have permission to view council details.')
        return redirect('packages')

    council = get_object_or_404(Council, slug=slug)
    projects = Project.objects.filter(council=council)
    context = {
        'council': council,
        'projects': projects,
    }
    return render(request, 'supply_chain/council_detail.html', context)


def all_projects(request):
    """View all projects"""
    projects = Project.objects.all().select_related('council')
    context = {'projects': projects}
    return render(request, 'supply_chain/all_projects_list.html', context)


@login_required
def project_detail(request, project_id):
    """View project details - Requires login"""
    project = get_object_or_404(Project, pk=project_id)
    packages = Package.objects.filter(project=project)

    # Get team members with their contracts for this project
    team_contractors = []
    if hasattr(project, 'team'):
        for contractor in project.team.get_team_members():
            contractor_contracts = contractor.contracts.filter(
                package__project=project,
                status='active'
            )
            team_contractors.append({
                'contractor': contractor,
                'contracts': contractor_contracts
            })

    context = {
        'project': project,
        'packages': packages,
        'team_contractors': team_contractors,
    }
    return render(request, 'supply_chain/project_detail.html', context)


@login_required
def all_packages(request):
    """View all packages - Requires login"""
    packages = Package.objects.all().select_related('project', 'project__council')
    context = {'packages': packages}
    return render(request, 'supply_chain/all_packages_list.html', context)


@login_required
def package_detail(request, package_id):
    """View package details - Requires login"""
    package = get_object_or_404(Package, pk=package_id)
    bids = package.bids.all().select_related('contractor')
    context = {
        'package': package,
        'bids': bids,
    }
    return render(request, 'supply_chain/package_detail.html', context)


def all_contractors(request):
    """View all contractors - Restricted for contractors"""
    # Check if user is contractor
    if request.user.is_authenticated:
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.is_contractor():
            messages.error(request, 'Contractors do not have permission to view other contractors.')
            return redirect('packages')

    contractors = Contractor.objects.all()
    context = {'contractors': contractors}
    return render(request, 'supply_chain/all_contractors_list.html', context)


@login_required
def contractor_detail(request, slug):
    """View contractor details - Requires login"""
    # Check if user is contractor
    user_profile = getattr(request.user, 'profile', None)
    if user_profile and user_profile.is_contractor():
        messages.error(request, 'Contractors do not have permission to view other contractors.')
        return redirect('packages')

    contractor = get_object_or_404(Contractor, slug=slug)
    bids = Bid.objects.filter(contractor=contractor).select_related('package', 'package__project')
    contracts = Contract.objects.filter(contractor=contractor).select_related('package', 'package__project')
    context = {
        'contractor': contractor,
        'bids': bids,
        'contracts': contracts,
    }
    return render(request, 'supply_chain/contractor_detail.html', context)


@login_required
def all_contracts(request):
    """View all contracts - Requires login, Restricted for contractors"""
    # Check if user is contractor
    user_profile = getattr(request.user, 'profile', None)
    if user_profile and user_profile.is_contractor():
        messages.error(request, 'Contractors do not have permission to view contracts.')
        return redirect('packages')

    contracts = Contract.objects.all().select_related('contractor', 'package', 'package__project',
                                                      'package__project__council')
    context = {'contracts': contracts}
    return render(request, 'supply_chain/all_contracts_list.html', context)


@login_required
def contract_detail(request, contract_id):
    """View contract details - Requires login, Restricted for contractors"""
    # Check if user is contractor
    user_profile = getattr(request.user, 'profile', None)
    if user_profile and user_profile.is_contractor():
        messages.error(request, 'Contractors do not have permission to view contracts.')
        return redirect('packages')

    contract = get_object_or_404(Contract, pk=contract_id)
    context = {'contract': contract}
    return render(request, 'supply_chain/contract_detail.html', context)


@login_required
def submit_bid(request, package_id):
    """Form for contractors to submit bids on a package - Requires login, Restricted for council staff"""
    package = get_object_or_404(Package, pk=package_id)

    # Check if user is council staff - they cannot bid
    user_profile = getattr(request.user, 'profile', None)
    if user_profile and user_profile.is_council_staff():
        messages.error(request, 'Council staff cannot submit bids. Only contractors can submit bids.')
        return redirect('package_detail', package_id=package.id)

    # Check if package is open for bidding
    if package.status != 'open':
        messages.error(request, 'This package is not open for bidding.')
        return redirect('package_detail', package_id=package.id)

    if request.method == 'POST':
        form = BidSubmissionForm(request.POST, package=package)
        if form.is_valid():
            bid = form.save(commit=False)
            bid.package = package
            bid.save()
            messages.success(request, f'Your bid has been submitted successfully for {package.title}!')
            return redirect('package_detail', package_id=package.id)
    else:
        form = BidSubmissionForm(package=package)

    context = {
        'form': form,
        'package': package,
    }
    return render(request, 'supply_chain/submit_bid.html', context)


@login_required
def manage_bids(request, package_id):
    """Interface for councils to manage (accept/reject) bids on their packages"""
    package = get_object_or_404(Package, pk=package_id)

    # Check if user has permission to manage bids
    user_profile = getattr(request.user, 'profile', None)
    can_manage = False

    if request.user.is_superuser or request.user.is_staff:
        can_manage = True
    elif user_profile and user_profile.can_manage_bids():
        can_manage = True

    bids = package.bids.all().select_related('contractor').order_by('-submitted_at')

    # Calculate bid comparison statistics
    pending_bids = bids.filter(status='pending')

    bid_stats = None
    if pending_bids.exists():
        from django.db.models import Avg, Min, Max

        stats_query = pending_bids.aggregate(
            lowest=Min('bid_amount'),
            highest=Max('bid_amount'),
            average=Avg('bid_amount')
        )

        bid_stats = {
            'lowest': stats_query['lowest'],
            'highest': stats_query['highest'],
            'average': stats_query['average'],
            'count': pending_bids.count(),
            'lowest_bid': pending_bids.order_by('bid_amount').first(),
            'highest_bid': pending_bids.order_by('-bid_amount').first(),
        }

        # Calculate savings if lowest bid is accepted
        if stats_query['lowest'] and package.budget:
            bid_stats['potential_savings'] = package.budget - stats_query['lowest']

    context = {
        'package': package,
        'bids': bids,
        'can_manage': can_manage,
        'bid_stats': bid_stats,
    }
    return render(request, 'supply_chain/manage_bids.html', context)


@login_required
def accept_bid(request, bid_id):
    """Accept a bid and create a contract"""
    # Check permission first
    user_profile = getattr(request.user, 'profile', None)

    if not (request.user.is_superuser or request.user.is_staff or (user_profile and user_profile.can_manage_bids())):
        messages.error(request, 'You do not have permission to accept bids. Only Council staff can accept bids.')
        return redirect('packages')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('packages')

    bid = get_object_or_404(Bid, pk=bid_id)
    package = bid.package
    project = package.project

    # Check if bid is pending
    if bid.status != 'pending':
        messages.error(request, 'This bid has already been reviewed.')
        return redirect('manage_bids', package_id=package.id)

    # Check if package already has an accepted bid
    if package.bids.filter(status='accepted').exists():
        messages.error(request, 'This package already has an accepted bid.')
        return redirect('manage_bids', package_id=package.id)

    # Accept the bid
    bid.status = 'accepted'
    bid.reviewed_at = timezone.now()
    bid.save()

    # Create contract
    contract = Contract.objects.create(
        bid=bid,
        package=package,
        contractor=bid.contractor,
        contract_amount=bid.bid_amount
    )

    # Update package status
    package.status = 'awarded'
    package.save()

    # Check if all packages in the project are now awarded
    project_started = project.check_and_update_status()

    if project_started:
        messages.success(request,
                         f'Bid accepted! Contract #{contract.id} has been created with {bid.contractor.name}. 🎉 All packages for project "{project.title}" have been awarded - the project has now started!')
    else:
        messages.success(request, f'Bid accepted! Contract #{contract.id} has been created with {bid.contractor.name}.')

    return redirect('manage_bids', package_id=package.id)


@login_required
def reject_bid(request, bid_id):
    """Reject a bid"""
    # Check permission first
    user_profile = getattr(request.user, 'profile', None)

    if not (request.user.is_superuser or request.user.is_staff or (user_profile and user_profile.can_manage_bids())):
        messages.error(request, 'You do not have permission to reject bids. Only Council staff can reject bids.')
        return redirect('packages')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('packages')

    bid = get_object_or_404(Bid, pk=bid_id)
    package = bid.package

    # Check if bid is pending
    if bid.status != 'pending':
        messages.error(request, 'This bid has already been reviewed.')
        return redirect('manage_bids', package_id=package.id)

    # Reject the bid
    bid.status = 'rejected'
    bid.reviewed_at = timezone.now()
    bid.save()

    messages.success(request, f'Bid from {bid.contractor.name} has been rejected.')
    return redirect('manage_bids', package_id=package.id)


def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('homepage')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember_me')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Check if user account is active (approved by admin)
            if not user.is_active:
                messages.error(request,
                               'Your account is pending approval by an administrator. Please wait for approval before logging in.')
                return render(request, 'supply_chain/login.html')

            login(request, user)

            # Set session expiry based on remember me
            if not remember_me:
                request.session.set_expiry(0)  # Session expires when browser closes
            else:
                request.session.set_expiry(1209600)  # 2 weeks

            messages.success(request, f'Welcome back, {user.username}!')

            # Redirect to next parameter or homepage
            next_url = request.GET.get('next', 'homepage')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'supply_chain/login.html')


def register_view(request):
    """User registration view - Creates inactive accounts pending admin approval"""
    if request.user.is_authenticated:
        return redirect('homepage')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            # Set user as inactive until admin approves
            user.is_active = False
            user.save()

            # Create UserProfile with role
            UserProfile.objects.create(
                user=user,
                role=form.cleaned_data.get('role'),
                phone=form.cleaned_data.get('phone'),
                organization=form.cleaned_data.get('organization')
            )

            username = form.cleaned_data.get('username')
            role = form.cleaned_data.get('role')
            messages.success(request,
                             f'Account created successfully for {username} as {role}! Your account is pending approval by an administrator. You will be able to log in once approved.')
            return redirect('login')
    else:
        form = UserRegistrationForm()

    return render(request, 'supply_chain/register.html', {'form': form})


def logout_view(request):
    """User logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('homepage')


@login_required
def dashboard(request):
    """User dashboard showing relevant information"""
    user = request.user

    # Get user-specific data
    if user.is_superuser or user.is_staff:
        # Admin dashboard
        recent_bids = Bid.objects.all().order_by('-submitted_at')[:10]
        pending_bids = Bid.objects.filter(status='pending').count()
        context = {
            'user_type': 'admin',
            'recent_bids': recent_bids,
            'pending_bids': pending_bids,
        }
    else:
        # Regular user dashboard
        context = {
            'user_type': 'user',
        }

    return render(request, 'supply_chain/dashboard.html', context)