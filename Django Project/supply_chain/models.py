from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('council', 'Council Staff'),
        ('contractor', 'Contractor'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='contractor')
    phone = models.CharField(max_length=20, blank=True, null=True)
    organization = models.CharField(max_length=200, blank=True, null=True, help_text="Council or Company name")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    def is_council_staff(self):
        return self.role == 'council' or self.user.is_staff or self.user.is_superuser

    def is_contractor(self):
        return self.role == 'contractor'

    def can_manage_bids(self):
        """Check if user can accept/reject bids"""
        return self.role in ['admin', 'council'] or self.user.is_staff or self.user.is_superuser


class Council(models.Model):
    name = models.CharField(max_length=100)

    contact = models.CharField(max_length=100)
    contact_email = models.EmailField()

    slug = models.SlugField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.name} Council'


class Project(models.Model):
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    title = models.CharField(max_length=100)
    description = models.TextField()
    budget = models.IntegerField()

    council = models.ForeignKey(Council, on_delete=models.CASCADE)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    started_at = models.DateTimeField(null=True, blank=True,
                                      help_text="Date when all packages were awarded and project started")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.title}'

    def check_and_update_status(self):
        """Check if all packages are awarded and update project status"""
        packages = self.packages.all()

        if not packages.exists():
            # No packages yet, keep in planning
            return False

        all_awarded = all(package.status == 'awarded' for package in packages)

        if all_awarded and self.status == 'planning':
            # All packages awarded, start the project
            self.status = 'in_progress'
            # Set start date to the latest contract signed date
            latest_contract = Contract.objects.filter(
                package__project=self
            ).order_by('-signed_at').first()

            if latest_contract:
                self.started_at = latest_contract.signed_at
            else:
                self.started_at = timezone.now()

            self.save()

            # Create project team
            self.create_project_team()

            return True

        return False

    def create_project_team(self):
        """Create a project team when all packages are awarded"""
        from supply_chain.models import ProjectTeam

        # Check if team already exists
        if not hasattr(self, 'team'):
            ProjectTeam.objects.create(project=self)
            return True
        return False


class Package(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open for Bidding'),
        ('closed', 'Closed'),
        ('awarded', 'Contract Awarded'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    budget = models.IntegerField(help_text="Allocated budget for this package")

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='packages')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.title} - {self.project.title}'

    class Meta:
        ordering = ['-created_at']


class Contractor(models.Model):
    name = models.CharField(max_length=100, help_text="Company name")
    contact = models.CharField(max_length=100, help_text="Contact person name")
    contact_email = models.EmailField()
    phone = models.CharField(max_length=20)

    specialization = models.CharField(
        max_length=200,
        help_text="Area of expertise (e.g., Road Surfacing, Excavation, Traffic Management)"
    )

    slug = models.SlugField(max_length=100, unique=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.name}'

    def has_active_contracts(self):
        """Check if contractor has any active contracts"""
        return self.contracts.filter(status='active').exists()

    def active_contracts_count(self):
        """Get number of active contracts"""
        return self.contracts.filter(status='active').count()

    class Meta:
        ordering = ['name']


class Bid(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='bids')
    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name='bids')

    bid_amount = models.IntegerField(help_text="Bid amount in GBP")
    proposal = models.TextField(help_text="Contractor's proposal/pitch for this package")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.contractor.name} - {self.package.title} (£{self.bid_amount})'

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['package', 'contractor']  # One bid per contractor per package


class Contract(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('terminated', 'Terminated'),
    ]

    bid = models.OneToOneField(Bid, on_delete=models.CASCADE, related_name='contract')
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='contracts')
    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name='contracts')

    contract_amount = models.IntegerField(help_text="Final agreed contract amount in GBP")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    signed_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Contract: {self.contractor.name} - {self.package.title}'

    class Meta:
        ordering = ['-signed_at']


class ProjectTeam(models.Model):
    """Represents the team of contractors working on a project"""
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='team')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Team for {self.project.title}'

    def get_team_members(self):
        """Get all contractors working on this project"""
        return Contractor.objects.filter(
            contracts__package__project=self.project,
            contracts__status='active'
        ).distinct()

    def get_total_contracts_value(self):
        """Get total value of all contracts in this project"""
        return Contract.objects.filter(
            package__project=self.project
        ).aggregate(total=models.Sum('contract_amount'))['total'] or 0

    def team_size(self):
        """Count of contractors in the team"""
        return self.get_team_members().count()